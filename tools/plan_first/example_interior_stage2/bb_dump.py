import bpy, json
from pathlib import Path
T = Path(__file__).resolve().parent; o = {}
for c in bpy.data.collections:
    p = [v.co for q in c.objects if q.type == 'MESH' for v in q.data.vertices]
    if p: o[c.name] = [round(f(v[k] for v in p), 4) for f in (min, max) for k in range(3)]
json.dump(o, open(T / 'props_bb.json', 'w'), indent=0); print('BB_DUMP', len(o))
