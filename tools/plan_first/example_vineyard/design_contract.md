# vineyard_compound: design and build contract (approved by Antonio 2026-11-29 "Good to go")
Client estate on Marlowe Vineyards (Tongva hills), Compound concept C, built INTO the land (no flat plate, no skirt wall). Resource name
`vineyard_compound`, all our game names start `vc_`. Client files never mention Claude or AI. No patchwork: redo = delete and rebuild.
## Fixed by approval
- Single source of the layout: `tools/site_design.py` (world metres, z game height): PIECES (house, barn, shop, gate), POOL, SPA, PAD, HOOP, FIRE,
  PAVE, COURT, VISITOR, LAWN2, WALL, RETAIN, GATE. Look: `concepts/out/site_*_day.png`. Ground intent: `survey/graded.npz` (0.5 m).
- Rooms: `concepts/data.py` C (house 13 rooms, barn 3, workshop 3 + hidden basement 5: lab, packing, stash + count, armory, stair).
- White render, steep slate gables, black frames, full glass gables with a timber band, vineyard stone walls with brass screens, concrete helipad.
## Facts
- Live copies on the server: `hei_` (hei_ch1_09b*, hei_ch1_05*, hei_ch1_roadsd). Base and lr_/apa_ off. Edit base + hei_ both. Build 3258.
- Block = ch1_09b; one model `ch1_09b_vnyrdblg` (+ _dec, _emi, vnld01_dec, water_vin) draws the winery. map_area cityhills_01.
- Water: added water map cells load but do NOT float a ped at the pool (2026-11-29, ped was downed; sea control ok): pool = drawn water, wade depth 1.1 m, steps.
- Site box -2040..-1760 x 1920..2180. Natural ground about 140; hill to the W / SW, drop N, 1:6 slope E.
- Lot pieces: house c (-1872, 2065) h -20 floor 140.15; barn c (-1912.5, 2070.5) h 45 MIRRORED floor 139.9; shop c (-1931, 2032) h -95 floor 140.0 (dug into the hill).
## Contract between the parts (file ownership)
- buildings (main session): tools/plan_*.py, kit_*.py, build_*.py, furnish_*.py, bld_meta.py -> site/bld/, recreates resource/vineyard_compound/stream with the
  building files, writes site/xml/mlo_interiors.json ([{name, deps, bounds}]) like Block Boyz meta.py.
- ground (fork "site-ground"): tools/site_plan.py, vanilla_models.py, ground_scan.py, grade.py, site_clear.py, site_col.py, ground_col.py, terrain.py, ground.py, lod_*.py,
  grass / occl / lodlights, orphan_ground.py, site_meta.py, assemble.py, ground_gate.py, *_all.sh, build.sh. Inputs ../vanilla, outputs ../site/<step>.
- structures (fork "site-structures"): tools/struct_*.py -> site/struct/*.ydr/.ybn + struct_info.json {name: {pos, heading, bb, lod, collision}} and struct_props.json
  (vanilla props: model, x, y, z, heading, lod). site_meta.py reads both (site-ground wires them in).
- Building footprints (site_design.poly_of house / barn / shop / gate): ground + collision leave them out (the building's own floor is there), terrain is lowered under.
- Drawn ground and collision come from ONE grade (grade.grade_z). Nobody else invents heights.
