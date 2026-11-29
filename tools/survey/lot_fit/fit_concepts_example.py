"""Second fit: pool side facing the vineyards (north / north-east), gate toward the road; B's garden half sits 3.6 m lower."""
import sys, json, math, numpy as np
sys.path.insert(0,'concepts'); import data
from scipy import ndimage as nd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
z=np.load('survey/heightmap_1m.npz'); low,src,files=z['low'],z['src'],[str(f) for f in z['files']]
x0,x1,y0,y1,c=z['box']; shelf=np.load('survey/shelf.npy')
road=np.isin(src,[i for i,f in enumerate(files) if 'roadsd' in f or 'roadsb_4' in f]); rd=nd.distance_transform_edt(~road)
L=np.where(np.isnan(low),140,low); g=nd.gaussian_filter(np.where(shelf,np.where((L>138)&(L<143.5),L,140.3),L),1)
BASE=140.3; out={}
for con in data.ALL:
    W,D=con['lot']; best=None
    u,v=np.meshgrid(np.arange(.5,W,1.),np.arange(.5,D,1.)); u=u.ravel(); v=v.ravel()
    tgt=np.where(v>38,BASE-3.6,BASE) if con['key']=='B' else np.full(u.shape,BASE)
    for h in range(-75,26,5):
        a=math.radians(h); ca,sa=math.cos(a),math.sin(a); U,V=u-W/2,v-D/2; dx,dy=ca*U-sa*V,sa*U+ca*V
        for cx in range(-1940,-1850,2):
            for cy in range(2005,2110,2):
                i=(cx+dx-x0).astype(int); j=(cy+dy-y0).astype(int)
                if rd[j,i].min()<2: continue
                e=g[j,i]-tgt; sc=np.clip(np.abs(e)-1,0,None).mean()
                if best is None or sc<best['sc']: best=dict(sc=float(sc),h=h,cx=cx,cy=cy,cut=float(e.max()),fill=float(-e.min()),pct2=round(100*float((np.abs(e)>2).mean()),1),cut_m3=int(np.clip(e,0,None).sum()),fill_m3=int(np.clip(-e,0,None).sum()))
    out[con['key']]=best; print(con['key'],best)
json.dump(out,open('survey/fit2.json','w'),indent=1)
fig,axs=plt.subplots(1,3,figsize=(24,10))
X=x0+.5+np.arange(g.shape[1]); Y=y0+.5+np.arange(g.shape[0]); gy,gx=np.gradient(g)
for ax,con in zip(axs,data.ALL):
    b=out[con['key']]; W,D=con['lot']; a=math.radians(b['h'])
    def P(u,v): u-=W/2; v-=D/2; return b['cx']+math.cos(a)*u-math.sin(a)*v, b['cy']+math.sin(a)*u+math.cos(a)*v
    R=lambda x,xx,y,yy,**k: ax.add_patch(Polygon([P(x,y),P(xx,y),P(xx,yy),P(x,yy)],**k))
    ax.imshow(np.clip(.78-(gx-gy)*.4,0,1),extent=(x0,x1,y0,y1),origin='lower',cmap='gray',vmin=0,vmax=1.15)
    ax.contour(X,Y,g,levels=np.arange(100,200,2),colors='saddlebrown',linewidths=.5)
    ax.imshow(np.where(road,1,np.nan),extent=(x0,x1,y0,y1),origin='lower',cmap='gray',alpha=.8,vmin=0,vmax=3)
    ax.imshow(np.where(z['top']-low>2,1,np.nan),extent=(x0,x1,y0,y1),origin='lower',cmap='autumn',alpha=.35)
    R(0,W,0,D,fc='#7fbf5f',ec='white',lw=4,alpha=.75)
    for r in con['court']: R(*r,fc='#666')
    for r in con['paving']: R(*r,fc='#c9c2b5')
    for r in con['pool']+[con['spa']]: R(*r,fc='#2fb4d8')
    R(*con['pad'],fc='#2b5c9e',ec='yellow',lw=2)
    for bl in con['blocks']: R(*bl[1:5],fc='#f5f5f5' if bl[0]!='lower' else '#ddd',ec='k',lw=1.5)
    R(con['gate'][0],con['gate'][1],-2,1.5,fc='orange',ec='k')
    ax.set_xlim(-1985,-1815); ax.set_ylim(1975,2135); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{con['key']}  {con['title']}   {W} x {D} m\ndig {max(b['cut'],0):.1f} m, fill {max(b['fill'],0):.1f} m, {b['pct2']:g}% of the lot 2 m+ off level",fontsize=13)
fig.suptitle('Marlowe Vineyards: concepts on the measured ground (north up). Red = buildings there now, orange = gate, brown lines every 2 m of height',fontsize=19)
fig.tight_layout(rect=(0,0,1,.95)); fig.savefig('survey/fit_on_site.png',dpi=75)
