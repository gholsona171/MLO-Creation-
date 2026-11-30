"""Fit each concept lot (rectangle W x D, gate on the south side) on the vineyard shelf: every heading (5 deg), 2 m steps.
Score = area outside the flat shelf + a penalty for ground far off the pad level; a lot never touches the road (+2 m)."""
import sys, json, numpy as np, math
from scipy import ndimage as nd
sys.path.insert(0,'concepts'); import data
z=np.load('survey/heightmap_1m.npz'); low,src,files=z['low'],z['src'],[str(f) for f in z['files']]
x0,x1,y0,y1,c=z['box']; top=z['top']
L=np.where(np.isnan(low),999,low)
# under the buildings the collision has no floor: those cells are shelf (the plateau closes over them)
shelf=nd.binary_fill_holes((L>138.6)&(L<143.2)); lab,n=nd.label(nd.binary_opening(shelf,iterations=2)); k=lab[int(2040-y0),int(-1910-x0)]; shelf=nd.binary_fill_holes(lab==k)
road=np.isin(src,[i for i,f in enumerate(files) if 'roadsd' in f or 'roadsb_4' in f]); rd=nd.distance_transform_edt(~road)
g=nd.gaussian_filter(np.where(shelf,np.where((L>138)&(L<143.5),L,140.6),L),1)
print('shelf m2',int(shelf.sum()),'z median',round(float(np.median(g[shelf])),2),'5-95%',np.percentile(g[shelf],[5,95]).round(2))
out={}
def run(W,D):
    u,v=np.meshgrid(np.arange(.5,W,1.),np.arange(.5,D,1.)); u=u.ravel()-W/2; v=v.ravel()-D/2; best=None
    for h in range(0,360,5):
        a=math.radians(h); ca,sa=math.cos(a),math.sin(a); dx,dy=ca*u-sa*v,sa*u+ca*v
        for cx in range(-1935,-1855,2):
            for cy in range(2010,2090,2):
                i=(cx+dx-x0).astype(int); j=(cy+dy-y0).astype(int)
                if rd[j,i].min()<2: continue
                G=g[j,i]; off=(~shelf[j,i]).mean(); lv=140.6; e=np.abs(G-lv)
                sc=off+.02*np.clip(e-1.5,0,None).mean()
                if best is None or sc<best['score']-1e-6 : best=dict(score=float(sc),off=float(off),h=h,cx=cx,cy=cy,lo=float(G.min()-lv),hi=float(G.max()-lv),over3=float((e>3).mean()))
    return best
for con in data.ALL:
    W,D=con['lot']; out[con['key']]=run(W,D); print(con['key'],W,D,out[con['key']])
json.dump(out,open('survey/fit.json','w'),indent=1); np.save('survey/shelf.npy',shelf)
