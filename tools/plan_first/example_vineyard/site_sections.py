import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, site_design as S
from shapely.geometry import LineString
T=S.T; d=np.load(T/'survey/graded.npz'); G,N,xs,ys=d['G'],d['N'],d['xs'],d['ys']
at=lambda A,x,y: A[np.clip(((y-ys[0])/.5).astype(int),0,len(ys)-1),np.clip(((x-xs[0])/.5).astype(int),0,len(xs)-1)]
CUT=[('Rock side to the vines: workshop dug in, court, house, terrace, vine garden',(-1962,2022),(-1826,2078)),('Barn, pool and house stepping to the sunken garden',(-1938,2056),(-1842,2094))]
fig,axs=plt.subplots(2,1,figsize=(16,9.5))
H={'house':(7.0,5.6,'MAIN HOUSE'),'barn':(5.2,5.4,'PARTY BARN'),'shop':(4.8,3.8,'WORKSHOP')}
for ax,(t,a,b) in zip(axs,CUT):
    L=LineString([a,b]); s=np.arange(0,L.length,.25); x=a[0]+(b[0]-a[0])*s/L.length; y=a[1]+(b[1]-a[1])*s/L.length; n,g=at(N,x,y),at(G,x,y)
    ax.fill_between(s,g,120,color='#b59a6a'); ax.plot(s,g,color='#4a3a1c',lw=2); ax.plot(s,n,'--',color='crimson',lw=1.6)
    for k,(e,r,nm) in H.items():
        q=S.poly_of(S.PIECES[k]).intersection(L)
        if q.is_empty: continue
        s0,s1=sorted(L.project(q.interpolate(v,normalized=True)) for v in (0,1)); z=S.PIECES[k]['z']; m=(s0+s1)/2
        ax.fill([s0,s1,s1,m,s0],[z,z,z+e,z+e+r,z+e],fc='white',ec='k',lw=2,zorder=3); ax.text(m,z+e*.5,nm,ha='center',fontsize=11,weight='bold',zorder=4)
        if k=='shop': ax.fill([s0+.6,s1-.6,s1-.6,s0+.6],[z-.4,z-.4,z-4,z-4],fc='#d5e8d6',ec='k',zorder=3); ax.text(m,z-2.5,'LAB',ha='center',fontsize=11,weight='bold',zorder=4)
    q=S.poly_of(S.POOL).intersection(L)
    if not q.is_empty: s0,s1=sorted(L.project(q.interpolate(v,normalized=True)) for v in (0,1)); ax.fill([s0,s1,s1,s0],[139.5,139.5,137.6,137.6],fc='#2fb4d8',zorder=3); ax.text((s0+s1)/2,138.2,'POOL',ha='center',fontsize=9,zorder=4)
    q=LineString(S.WALL).intersection(L)
    for p in (getattr(q,'geoms',[q]) if not q.is_empty else []): sp=L.project(p); zz=float(at(G,np.array([p.x]),np.array([p.y]))[0]); ax.fill([sp-.3,sp+.3,sp+.3,sp-.3],[zz-2,zz-2,zz+2.6,zz+2.6],fc='#8a7c66',zorder=3)
    ax.set_xlim(0,L.length); ax.set_ylim(126,156); ax.set_aspect('equal'); ax.set_title(t,fontsize=15,weight='bold'); ax.set_ylabel('height, m'); ax.set_xlabel('metres along the cut')
axs[0].plot([],[],'--',color='crimson',label='ground today'); axs[0].plot([],[],color='#4a3a1c',lw=2,label='ground after'); axs[0].legend(loc='upper right',fontsize=12)
fig.tight_layout(); fig.savefig(T/'concepts/out/site_sections.jpg',dpi=85)
