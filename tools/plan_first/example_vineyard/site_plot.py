import numpy as np, csv, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
z=np.load('survey/heightmap_1m.npz'); low,top,src,files=z['low'],z['top'],z['src'],[str(f) for f in z['files']]
x0,x1,y0,y1,c=z['box']; X=x0+.5+np.arange(low.shape[1]); Y=y0+.5+np.arange(low.shape[0])
fig,ax=plt.subplots(figsize=(13,12)); L=np.nan_to_num(low,nan=np.nanmedian(low))
gy,gx=np.gradient(L); sh=np.clip(.75-(gx*.5+gy*-.5),0,1)
ax.imshow(sh,extent=(x0,x1,y0,y1),origin='lower',cmap='gray',vmin=0,vmax=1.2)
cs=ax.contour(X,Y,L,levels=np.arange(100,200,1),colors='saddlebrown',linewidths=.4); cs=ax.contour(X,Y,L,levels=np.arange(100,200,5),colors='saddlebrown',linewidths=1.2); ax.clabel(cs,fmt='%d')
b=np.where((top-low)>2,1,np.nan); ax.imshow(b,extent=(x0,x1,y0,y1),origin='lower',cmap='autumn',alpha=.55)
rd=np.isin(src,[i for i,f in enumerate(files) if 'roads' in f]); ax.imshow(np.where(rd,1,np.nan),extent=(x0,x1,y0,y1),origin='lower',cmap='winter',alpha=.6)
for r in csv.DictReader(open('survey/near_entities.tsv'),delimiter='\t'):
    if r['lodLevel'] not in('LODTYPES_DEPTH_HD','LODTYPES_DEPTH_ORPHANHD'): continue
    x,y,n=float(r['x']),float(r['y']),r['archetype']
    if 'tree' in n: ax.plot(x,y,'g^',ms=5)
    elif 'telegraph' in n: ax.plot(x,y,'mx',ms=8)
    elif 'vines_' in n: ax.plot(x,y,'.',color='olive',ms=4)
    elif 'water_vin' in n: ax.plot(x,y,'bs',ms=8)
ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.grid(alpha=.3); ax.set_xticks(range(int(x0),int(x1)+1,20)); ax.tick_params(axis='x',rotation=90); fig.tight_layout(); fig.savefig('survey/ground.png',dpi=85)
print(files)
