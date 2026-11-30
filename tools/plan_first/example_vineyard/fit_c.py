"""Compound on the vineyard shelf: the approved arrangement moved as one piece (heading, position, mirrored or not). Only what must be
level is scored (buildings + 1 m, pool, spa, pad, drive); the wall will follow the shelf's own outline."""
import sys, json, math, numpy as np
sys.path.insert(0,'concepts'); import data
from scipy import ndimage as nd
C=data.C; W,D=C['lot']; z=np.load('survey/heightmap_1m.npz'); low,src,files=z['low'],z['src'],[str(f) for f in z['files']]
x0,x1,y0,y1,c=z['box']; shelf=np.load('survey/shelf.npy')
road=np.isin(src,[i for i,f in enumerate(files) if 'roadsd' in f or 'roadsb_4' in f]); rd=nd.distance_transform_edt(~road)
L=np.where(np.isnan(low),140,low); g=nd.gaussian_filter(np.where(shelf,np.where((L>138)&(L<143.5),L,140.3),L),1)
B=140.3; pts=[]; kind=[]
def add(r,m,k,st=1.0):
    u,v=np.meshgrid(np.arange(r[0]-m+.5,r[1]+m,st),np.arange(r[2]-m+.5,r[3]+m,st)); pts.append(np.c_[u.ravel(),v.ravel()]); kind.extend([k]*u.size)
for b in C['blocks']: add(b[1:5],1.5,0)
for r in C['pool']+[C['spa'],C['pad']]: add(r,1,1)
for r in C['court']: add(r,0,2)
P=np.vstack(pts)-[W/2,D/2]; kind=np.array(kind); wt=np.where(kind==0,1.0,np.where(kind==1,.8,.5))
gate=np.array([40-W/2,-D/2]); poolv=np.array([0,1.]); res=[]
for mir in (1,-1):
    for h in range(-180,180,5):
        a=math.radians(h); R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]); Q=(P*[mir,1])@R.T; G=R@(gate*[mir,1])
        for cx in range(-1940,-1855,2):
            for cy in range(2010,2100,2):
                i=(cx+Q[:,0]-x0).astype(int); j=(cy+Q[:,1]-y0).astype(int)
                if rd[j,i].min()<4: continue
                e=g[j,i]-B; s=(wt*np.clip(np.abs(e)-.8,0,None)).mean(); gp=(cx+G[0],cy+G[1]); gd=math.hypot(gp[0]+1886,gp[1]-2018)
                gi,gj=int(gp[0]-x0),int(gp[1]-y0)
                ge=max(0,abs(g[gj,gi]-B)-1.5)
                res.append((s+.0012*max(0,gd-15)+.05*ge,s,mir,h,cx,cy,round(float(e.max()),2),round(float(-e.min()),2),round(gd),round(100*float((np.abs(e)>1.5).mean()),1)))
res.sort(key=lambda r:r[0]); seen=[]
for r in res:
    if any(r[2]==q[2] and abs(r[3]-q[3])<20 for q in seen): continue
    seen.append(r); print(r)
    if len(seen)==7: break
json.dump(seen,open('survey/fit_c.json','w'))
