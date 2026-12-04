# Tools

All PowerShell tools load CodeWalker.Core.dll and read the game archives directly (read-only). Paths at the top of each script:
GTA V install and the CodeWalker folder — change them for another PC.

| Tool | What it does | Example |
|---|---|---|
| `shipping/make_conflict_check.py` | **Required for every shipped MLO.** Writes `<res>/tools/check_conflicts.ps1` from the build's own stream files (+ area family regex, IPL refs); our folders skipped. Run in the assemble step; prove on a planted conflict (docs/10) | `py -3 shipping/make_conflict_check.py --stream res/stream --res my_mlo --name "My MLO" --area "Strawberry Ave, x 100 y -1500"` |
| `estate_kit/` | Vineyard estate (docs/09): plan-as-data building engine, furniture by bounding box, rig shots + walk test; `site/` = outline, grade, ground mesh, ground gate with planted defects. Examples: copy and adapt the paths. |
| `plan_first/` | **Start of every new build (docs/15).** Client question lists (MLO, script), design contract and helper brief templates, and the vineyard estate's planning scripts: concepts as data, renders, floor plans, land fit, built-into-the-land design, sections | see `plan_first/README.md` |
| `prop_catalogue.ps1` | Catalogues every furniture / clutter / cash / fixture archetype in the game with exact bounds and ytyp → `prop_catalogue.json` | `powershell -File prop_catalogue.ps1` |
| `find_arch_ytyp.ps1` | The ytyp + bounds of named props, merged into `arch_ytyp.json` (the MLO's dependency list comes from it) | `powershell -Command "& '.\find_arch_ytyp.ps1' -Names @('v_res_mbsink','prop_beach_fire')"` |
| `ydr_xml.ps1` | Game drawable → CodeWalker XML + textures (read Rockstar's shaders); XML → ydr (import our own) | `-Mode export -Name prop_tv_flat_01 -Out tv` / `-Mode import -In x.ydr.xml -Out x.ydr` |
| `ybn_xml.ps1` | Collision file ↔ XML | `-Mode export -In a.ybn -Out a.xml` |
| `vanilla_bounds_by_material.ps1` | Finds collision polygons of a material in an area (how we found Rockstar's pool water surfaces) and exports one file | edit the area box + material index |
| `water_xml.ps1` | Extracts every water map (Steam install + FiveM build overlay) and names the gta5 `water.xml` in force | `powershell -File water_xml.ps1 [-Out dir]` |
| `scan_garage_doors.ps1` | Every garage-door archetype (special attribute 5) with bounds, flags and ytyp | `powershell -File scan_garage_doors.ps1 > garage_doors.tsv` |
| `pool_water.py` | Vanilla water map + a pool's 2 m swim cells (inside the pool + room floor) + a calming quad → `tc_water.xml` (Tower City build copy; needs its `tower_crown.py`) | `py -3 pool_water.py` |
| `water.lua` | Client: `LoadWaterFromPath` the map only near the pool (150 m in / 200 m out), `ResetWater` when leaving and on stop, never on Cayo | ship in the resource |
| `water_diff.lua` | City-wide stray-water check: vanilla vs our water map on a grid, lists every difference | run in a client (rig `t.sh`) |
| `custom_props/tc_props.py` | Blender build of our own props: the render-target TV, the urinal, the faucet (CW XML) | `blender -b --python tc_props.py` |
| `custom_props/props_meta.py` | Render-target texture patch, CodeWalker import, ytyp compile, survey update | `py -3 props_meta.py` |
| `doors/door_fit.py` | **Doors.** The exact opening for a door archetype from its leaf bbox (Rockstar's 0 mm fit), hinge + pivot height, fillers for openings you cannot cut, casings, and the gate: side / head gaps + see-through rays per leaf (docs/06) | `py -3 doors/door_fit.py` (self-proof) |
| `footprint_check.py` | Props through walls / overlapping / in doorways, pivot-aware | `py -3 footprint_check.py props.json arch_ytyp.json` |
| `video_review.py` | Walkthrough video → labelled frame contact sheets for review | `py -3 video_review.py walk.mp4 review 3 2` |
| `merge_cols.py` | Blender: join an MLO's collision into one mesh per room before the composite (one BVH child per room: phInstGta pool) | `from merge_cols import merge_cols` in the build |
| `tc_tviews.sh` | Rig: screenshots from a scripted camera in a lot frame | `OX=.. OY=.. bash tc_tviews.sh tag "name u v z tu tv tz"` |
| `tc_fly.sh` | Rig: fly-through video along waypoints | `bash tc_fly.sh out.mp4 1.6 "u v z" "u v z" ...` |
| `doors/door_exact_example.py` | Every leaf against its frame on the built triangles (short or inside its frame fails), sliders against their meeting stile, planted proofs | `py door_exact.py [--plant short]` |
| `doors/door_gap_example.py` | Every leaf of a shop + house (panel, not bbox) against its drawn frame on the built files, roll-ups and sliders included | `py door_gap_check.py [--plant 0.01]` |
| `doors/door_swing_check_example.py` | Ground under each swing + nothing solid in the doorway itself, on the built collision | `py door_swing_check.py` |
| `furnish/prop_rest_check.py` | Does every prop stand on something? Real meshes, feet to the nearest surface, +-4 mm (Graveyard yard example) | `py prop_rest_check.py` |
| `gap_audit/club_gap_example.py` + `.sh` | Blender: light-gap gate from the plan (rooms, throats, stair well = the air), door leaves and thresholds, planted-fault proofs | `bash club_gap.sh`, `bash club_gap.sh --prove` |
| `flythrough/fly_path.py` | Fly-through track (world coords) + offline check against built triangles | `python fly_path.py check route.txt --tris site/bb/tris_*.npy --doors openings.json` |
| `flythrough/fly_rec.sh` | Rig: record that track on client CL at HOUR, HUD hidden, DOORS opened on cue | `CL=8 HOUR=22 DOORS="$(cat doors.txt)" bash fly_rec.sh out.mp4 route.txt` |

The project-specific build (rooms, partitions, layout tables) lives in the Tower City workspace (`work/tower_crown.py`, `work/tc_kit.py`).

### Clearing a block's edges and its ground (Tower City exterior review, 2026-10-24) - in `towercity/`
| Tool | What it does | Example |
|---|---|---|
| `extract_by_name.ps1` | Extracts game files by FILE NAME (best-ranked copy: patchday > dlc_patch > dlcpacks > base), resources re-saved as standalone RSC7 (a raw ydr extract will not import) | `-Out src/native -Names dt1_rd1_r1_12.ydr,dt1_rd1_fwy02.ydr` |
| `arch_dict.ps1` | The ytyp, drawableDictionary and txd of named archetypes (which .ydd holds a LOD / SLOD1 model); hash-only names (`hash_d50b466a`) match by Jenkins hash | `-Names dt1_props_combo0109_slod,hash_d50b466a` |
| `face_dump.py` / `tri_dump.py` | Blender: every face centre / triangle of vanilla drawables in world space (+ material) - plan cuts from Rockstar's own geometry | `blender -b --python tri_dump.py -- src/native out.json name ...` |
| `col_near.py` | Blender: which collision objects of which ybn reach a lot-frame box (finds a pillar's / wall's collision) | `-- dir u0 u1 v0 v1 z0 z1 names...` |
| `ybn_in_zones.ps1` | Every downtown ybn with triangles in the clean-up zones (the files the collision cut must process) | `powershell -File ybn_in_zones.ps1` |
| `ext_plan.py` + `ext_rules.py` | Zone rules for vanilla models: cut (polygon + height band + material), clone (Rockstar's own edge across a gap), move (a pillar), entity removal, occluder zones; applied inside `l0_cut.py` / `l0_col.py` | `py -3 ext_plan.py` |
| `ext_build.py` / `ext_meta.py` | Our paving over removed drives (copied base-tarmac triangles + 12 mm), a removed block's footprint, a pit closed; bollards / benches as map entities | `blender -b --python ext_build.py` |
| `lot_ground.py` + `l0_slab.py` | The lot slab's edge sampled every 0.5 m on the ground outside it; the inside draped from it | `py -3 lot_ground.py` |
| `slab_edge_check.py` | Gate: slab edge vs the ground outside it, every metre (proven on the 1.18 m Alta St defect) | `py -3 slab_edge_check.py [slab dir]` |
| `l0_occl.ps1` | Every vanilla occluder over the lots / zones, by overlap (not centre), from every `*occl*` ymap | `-Report` to list |
| `l0_maps.py` | + the LOD rule: a LOD / SLOD1 whose every descendant is gone is swapped (the floating rooftop props) | assemble runs it |
| `build_l0.sh` | Rebuilds every level-0 output from source + gates, then assembles (`ASSEMBLE=0` level 0 only) | `bash build_l0.sh` |
| `l0_cut_lod.py` | District LOD cut by the lot outline + the move rules' `lod` entries (a moved vanilla piece moved in its LOD / SLOD1 too; those are never lot-cut) | `blender -b --python l0_cut_lod.py -- file.ydd name ...` |
| `pair_sheet.py` | Before / after pair sheet from two shot folders with the same camera names (fails on a missing frame) | `py -3 pair_sheet.py before/ after/ out.jpg i1_under i2_top` |
| `tc_ext_final.sh` | Rig cameras for the last exterior items, incl. the forced-LOD trio (normal / `OverrideLodscaleThisFrame` 0.08 / 0.04) | `bash tc_ext_final.sh <tag> [i1..i4]` |

### Mall interior gates (Tower City mall review, 2026-10-24) - in `towercity/`
Read the build outputs (`tris_*.npy` + `mats_*.npy` triangle kinds, layouts' portals / `gap_regions` / `windows` / `street_partitions` /
`mirrors`, `signs.json`, `anchors.json`, all written by `tc_kit.export_all`); each one was proven on the defect it was written for.
| Tool | What it does | Example |
|---|---|---|
| `mall_gap_check.py` | Blender: portal-aware light-gap audit - a face counts only where the game DRAWS it (own room, or a room reached through a portal / seen through its portal's rectangle); seam scan of every outer wall; windows straddling a wall; mirror reflections that would show black | `blender -b --python mall_gap_check.py [-- only=prom,avenue pass=2 dirs=150]`, `-- probe=room,x,y,z,dx,dy,dz` traces one ray |
| `sign_check.py` | Every sign vs every triangle and prop: CLIP / FRONT / VIEW / WALL / TEXT | `py -3 sign_check.py --list [--debug name]` |
| `hang_check.py` | Every hung / mounted fitting meets its support within 8 cm (lamps, pendants, chandeliers, hanging-sign rods, flag wires) | `py -3 hang_check.py --list` |
| `upper_gap_check.py` | Upper floors' light-gap audit; now reads the window list (piers and raised sills included) from the layout | `blender -b --python upper_gap_check.py` |

### Night glow: vertex colours (Tower City, 2026-10-29) - in `towercity/`
| Tool | What it does | Example |
|---|---|---|
| `vcol_check.py` | Gate: Colour0 of every built drawable via CodeWalker XML. Fails on non-emissive G >= 250, an unclassed interior colour, or an emissive below 255 | `py -3 tools/vcol_check.py [--xml dir]` |
| `ydr_xml_dir.ps1` | Every ydr in a folder -> CodeWalker XML | `-InDir stream -OutDir xml [-Pattern tc_*.ydr]` |
| `tc_glow_shots.sh` | Rig: the standard exteriors + 500 m / 1 km + 3 interiors at a held hour | `bash tc_glow_shots.sh after 23` |
| `tc_glow_flyby.sh` | Rig: eased night orbit video round both lots | `bash tc_glow_flyby.sh out.mp4 23 36` |

### Counter kit: Rockstar props cut into modules (C9 DJ, 2026-10-25) - in `counter_kit/` (doc 11)
| Tool | What it does | Example |
|---|---|---|
| `../counters_scan.ps1` | Every counter / desk / bar / till archetype with counter-like bounds: ytyp, interior or prop, txd, size | `powershell -File counters_scan.ps1 -Out C:	mp\counters.tsv` |
| `../arch_info.ps1` | Texture dictionary, flags, lodDist, physics dictionary of named archetypes | `-Names bkr_bar_bar01,ba_trad_lower_bar` |
| `rsx.py` | Rockstar ydr XML as arrays: plane cuts with every attribute interpolated, turn / mirror / merge, write back with box collision or the source's own bounds moved; outline sections + gap check | library |
| `rsxview.py` | numpy textured rasteriser for previews and seam checks (no game needed) | library |
| `counters.py` + `counters_sets.py` + `counters_out.py` | The module recipes (straight, mitred corners, band / pedestal / native / composed ends, copied legs), welded joint faces, collision through the same recipe, auto collision for interior pieces, joint check gate, ytd per style, shop rows, joint table | `py -3 counters_out.py --check` / `py -3 counters_out.py` |
| `cw.ps1` | CodeWalker on Windows: ydr / ytyp / ytd (from a folder of .dds) import, `tex` finds named textures anywhere in the game | `cw.ps1 tex a,b out_dir preferred_txd` |
| `tints.ps1` | The tint values Rockstar gives an archetype's MLO entities (palette rows) | `-Names bkr_int_02_bar_wood` |
| `assemble_preview.py` | Chains modules by their joints (the placer's maths) and renders the result | `py -3 assemble_preview.py bkrw out.png el,s200,oc,s100,er` |
| `rig/placeat.sh`, `aimplace.sh`, `tab.sh`, `buy.sh`, `store.sh`, `cam.sh` | Rig: buy / place / store furniture through the real tablet and laser, aiming the laser at an exact floor point | `FP=1 bash placeat.sh <id> <x> <y> <standx> <standy> <tag>` |

### Site survey (Justice Center, 2026-10-28) - in `survey/` (doc 12; paths at the top of each script point at the JusticeCenter workspace)
| Tool | What it does | Example |
|---|---|---|
| `find_names.ps1` | Archetypes + files whose names match a regex, with ytyp and bounds | `-Rx 'cityhall|court'` |
| `block_files.ps1` | Every file of a block family (any prefix: `lr_`, `hei_`, `hi@`, `ma@`) + every entity of its ymaps | `-Rx '^(hei_|lr_|ma@|hi@)*sc1_19'` |
| `site_scan.ps1` | Entities within R (+ bounds), occluders, LOD / distant lights, car gens, ybns by bounds, path nodes, scenarios in a box | `-X 330 -Y -1615 -R 170` |
| `scenarios.ps1` | Scenario points of named regions in a box, with type names | `-BX0 .. -BY1 ..` |
| `ybn_heightmap.py` | Top-surface height map of ybn XML (triangles + boxes), 0.5 m | `py -3 ybn_heightmap.py` |
| `site_measure.py` / `lot_frame_map.py` | Min-area rectangles (grid heading, footprints) / the map in the lot frame with a 10 m grid | `py -3 site_measure.py` |
| `site_json.py` / `plan_v0.py` | site.json from the scans / the fit proposal drawn on the calibrated top-down | `py -3 plan_v0.py` |
| `survey_shots.sh` | Rig cameras; saves and restores the player's position, `tc_release.sh` on exit | `bash survey_shots.sh out "front x y z tx ty tz 50"` |
| `topdown_calib.sh` | Top-down shot + world -> screen calibration grid | `bash topdown_calib.sh plan.png 335 -1620 900 18 29` |
| `real_osm.py` | OpenStreetMap Overpass JSON -> cleaned GeoJSON + local metres; prints every building's levels / height | `py -3 real_osm.py` |
| `fit_v1.py` | The real layout on a GTA block at ONE scale (rotation + translation, LP per rotation, largest feasible scale) | `py -3 fit_v1.py` |
| `design_v1.py` | Floors (real height x scale, real floor counts), interiors vs shell, entrances, sally port on the fitted outlines | `py -3 design_v1.py` |
| `real_layout.py` / `plan_v1.py` / `section_v1.py` | Real footprint plan (north up) / plan on the calibrated top-down / elevation + every floor | `py -3 plan_v1.py` |
| `removal_v1.py` / `lights_dump.ps1` | Everything inside the kerb to remove (entities, LODs, ybns, occluders, LOD lights, AI) / distant-light positions | `py -3 removal_v1.py` |
| `map_data_sheet.py` | Four panels: collision heights, traffic, scenarios, entities, with the plan outlines | `py -3 map_data_sheet.py` |

### Clearing a whole block to one flat lot (Justice Center phase 1, 2026-10-28) - in `justice/` (doc 02 / 07)
| Tool | What it does |
|---|---|
| `lot_outline.py` | The lot outline = Rockstar's back-of-sidewalk line (union of the road models' surfaces, inner ring), every vertex with his height |
| `p1_slab.py` + `sidewalk_mat.py` | The lot slab: edge on his sidewalk edge vertex for vertex, draped inside, his sidewalk material; collision + 0.5 m apron |
| `p1_maps.py` | Block ymaps (every prefix) swapped to the empty model, road props inside the lot past the edge band, posters, car gens, LOD pass |
| `p1_col.py` | Block collision emptied; street collision files cut by the lot (triangles under z 37, primitives at any height, kept trunks protected) |
| `p1_cut_lod.py` | SLOD2 / SLOD3 / emissive / road SLOD2 cut by the lot; prop-combo LODs by the lot minus the band |
| `p1_occl.ps1` | Occluders over the lot (box occluders tested in WORLD space - local BBMin / BBMax) |
| `p1_lodlights.py` + `lodlights_find.ps1` | Distant LOD lights inside the lot -> z -1000, every DLC set |
| `p1_area.py` | Generates area_clear.lua: roads off, ONE scenario box, a few SetPedPathsInArea boxes, car-gen strips, one-time clear |
| `ground_check.py` (+ `ybnx.py`, `drawn_dump.py`) | Offline gate, drawn vs walked; `--plant` proves it |
| `jc_probe.py`, `joint_proof.py`, `scen_pool.py`, `jc_pair.sh` | Rig probes (grid, walk, ai, drive), the multi-map scenario proof, the blocking pool count, before / after shots |
| `near_ents.ps1`, `ymap_parents.ps1`, `scenarios_all.ps1`, `wire_spans.py`, `ybn_at.ps1` | Survey helpers: entities by bounds, child ymaps of LOD ymaps, every scenario region, wire spans to poles, files covering a point |

### Fitting a site on open ground (Block Boyz, west Sandy Shores, 2026-11-27) - in `survey/lot_fit/` (doc 12; copies, run from the project's `survey/scripts/`, data lands one folder up)
| Tool | What it does |
|---|---|
| `extra_scan.ps1` | Path nodes WITH their links (`NodeDictionary.Links[LinkID..]`; `YndNode.Links` is empty offline), scenario points with type names, grass instances (decoded positions) from the live ymap variant of each family |
| `heightmap.py` | Collision height map with the box as arguments and TWO surfaces: top and lowest walkable (the ground proxy under roofs / piers) |
| `search.py` | Masks (road collision files, lake water = connected ground-under-water-z inside a quad, house footprints) + the deepest clear W x D site over every heading / anchor |
| `fit.py`, `refine.py` | The same fit for any local width / origin range; rank the full-depth sites by ground range |
| `evaluate.py` | Per placement: ground stats, cut = fill pad z and volumes, roads / nodes crossing, nearest water, every entity within 10 m by kind, grass, scenarios, car gens -> placements.json |
| `plot.py` | Top-down PNGs: heights, shoreline, water, roads, poles, wrecks, bushes, the building outline + arch legs + front arrow per placement |

### Merging bought maps that ship the same vanilla file (2026-11-05 / 06) - in `map_merge/` (field notes "Two bought maps...", "Bought maps, round 2", "A map's fix to one occluder variant...")
| Tool | What it does |
|---|---|
| `find_vanilla*.ps1`, `vanilla_xml.ps1` | Pull the vanilla file from the game (every copy / one exact archive path, XML straight from the entry) |
| `occl_diff*.py`, `tri_diff.py`, `occl_tris.ps1` | Occluder diffs: boxes and occlude-model triangles vs vanilla |
| `merge_occl_n.ps1` | N-way occluder merge on ONE variant (CodeWalker API) |
| `occl_variant_merge.py` | Every author's occluder edit (vs its own base) applied to ANY variant (sc1_ / hei_ / lr_) by geometry: boxes by centre + size, models by triangle set; untouched data kept exactly; XML in, XML out (then `ymap_import.ps1`) |
| `occl_lib.py`, `occl_hits.py` | Occluder XML reader; which boxes / triangles of each file overlap a set of oriented footprints (2D SAT + z) |
| `footprints_grove.py`, `hood_fp.py` | Oriented footprints of packs' exterior entities and MLO rooms (CEntityDef yaw inverted, MLO instance not) - the Grove packs as the example |
| `arch_bounds_by_hash.ps1` | Bounds + bsRadius of vanilla archetypes by hash from every game ytyp |
| `xml_export_list.ps1`, `cwxml.ps1`, `ymap_import.ps1`, `ymap_check.ps1` | Batch export to XML, convert, import (name kept), load + name / parent check |
| `ent_diff*.py`, `merge_ents*.py`, `ybn_diff2.py`, `merge_ybn.py`, `merge_coll.py`, `lod_diff.py`, `merge_lod.py`, `lodlights.py` | Entity, collision and LOD-light diffs / merges |
| `merge_ymap_vanilla.py`, `cargen_diff.py` | (2026-11-09, round 3) Entity ymap merge rebuilt from VANILLA + every author's entity (guid) and car-generator edits, header extents = union, stops on overlap or other sections; car-gen diff |
| `lod_align.py`, `lod_diff2.py`, `lod_merge_vanilla.py` | LOD-light pair: is it index-aligned, diff vs vanilla for any pair name, merge rebuilt from vanilla (`--remove TAG=hashes` for an author whose pair is broken) |
| `ymf_drop.ps1` | (2026-11-11) Rebuild a pack's PSO `_manifest.ymf` without the imapDependencies_2 entries of ymaps the build leaves out; round-trip gate on the unedited file first |
| `game_names.ps1`, `hash_names.py` | (2026-11-11) Every RPF file name in the game -> resolve `hash_XXXXXXXX` names the prop catalogue lacks (vegetation, rubbish, road props) |
| `verify_occl.py`, `xml_same.py`, `xml_export_all.ps1`, `import_dir.ps1`, `footprints_17mov.py` | What changed from each reference to merged occluders; merged XML vs its re-export; ymap/ytyp/ybn to XML; XML folder -> ymaps with name/parent check; 17mov car-wash footprints |
| `jc_live/` | (2026-11-12) Taking a rig-only map live: `scan_live.py` (map stream names vs the server), `scan_repo.py` (same names in the repo, tracked or not), `backup_rig.py` (rig copies as found + sources.txt), `build_merge.sh` (the JC merge as a worked example), `install.py` (merged copy into every pack shipping the name, backup first, md5 log), `photo_views.py` + `photo_set.sh` (1920 px photo set via screenshot-basic, no HUD), `ground_probe.sh` (ped drop at each spot) |


### Slimming streamed files for client memory (2026-11-10) - in `texture_budget/` and `lod_range/` (field note "Slimming streamed files...")
| Tool | What it does |
|---|---|
| `texture_budget/tex_slim.ps1` | Texture budget for `.ytd` AND textures embedded in `.ydr` / `.ydd`: cap 2048, then while a file is not under 16 MiB physical (measured on the saved file): compress uncompressed 32-bit (`-Compress BC3` or `BC7` for dark greys), lossless opaque DXT5 -> DXT1, halve the largest (never under 512); a drawable that can't reach 16 at the floor stops halving at 48. Edits textures in place, gates on reload + whole-drawable XML minus textures. `-Mode scan` lists only. Tower City runs it in `assemble.sh` |
| `texture_budget/tex_verify.ps1` | Original vs slimmed file: every texture kept (name, usage, flags), unchanged ones byte-identical, DXT1 transcodes pixel-exact |
| `texture_budget/tex_list.ps1` | Every texture of a ytd / ydr / ydd (embedded): size, format, mips, bytes |
| `texture_budget/rsc_size.py` | Physical (VRAM) / system (RAM) MiB from the RSC7 header, as the stream audit decodes it; FXAP = escrowed |
| `lod_range/ymap_loddist.py` + `cw_ymap.ps1` | Set entity lodDist in a ymap's CodeWalker XML (text edit), recompute streamingExtents; compile with a byte-exact round-trip gate |
| `lod_range/vanilla_lod_scan.ps1` | Rockstar's far LOD ranges (every lodDist >= 2500 in LOD / SLOD / Cayo ymaps) to pick a realistic far range |

### Rain inside an MLO (Tower City, 2026-11-10) - in `rain/` (doc 02 "Rain inside", doc 07 step 6b)
| Tool | What it does |
|---|---|
| `rain/rainmeter.ps1` | Counts thin moving streak pixels (rain) between consecutive captures of the game window; median of N pairs |
| `rain/rain_measure.sh` | Rig: teleport to each spot, aim the camera, read interior / rain level, streak count + a shot per spot |
| `rain/rain_cover_check.py` | Gate (Tower City copy): every room floor point needs an up-facing opaque EXTERIOR face above it; glass only = FAIL |
| `rain/probe/rain_probe_gen.py`, `rain_probe_gen_onesided.py` | The probe map: opaque slabs over a court, one per model RenderMask / entity flag / face side (CodeWalker XML from a template ydr; `ydr_xml.ps1 -Mode import`, TequiBuild compile) |

### Rebuilding an outdoor site (Graveyard tow yard, 2026-11-23) - in `site_rebuild/` (field note "Rebuilding an outdoor site")
These read the project's own `site_plan.py` / `yard_plan.py` / `pave_ground.py` (the site outline, the barn, the paving height)
and `site/poles.tsv`. Copy them into the project's `tools/` and point them at its plan.
| Tool | What it does |
|---|---|
| `site_rebuild/lod_list.py` | Every LOD / SLOD placement near the site that the HD clear left in place -> `site/lod_targets.tsv` |
| `site_rebuild/lod_extract.ps1` | The `.ydd` dictionaries holding those models (via the area ytyps' `drawableDictionary`, hash names too) |
| `site_rebuild/lod_cut.py` + `lod_all.sh` | Cuts the site out of each distance model (keeps ground, the kept barn, the poles); writes only changed dictionaries |
| `site_rebuild/wires.py` + `wires_all.sh` | Power-line spans with a free end: re-hung onto a building wall (insulator anchors) or removed |
| `site_rebuild/prop_facing.py` | A vanilla prop's front, back and origin, measured from its mesh (heading for a given facing) |
| `site_rebuild/pave.py` | A paved lot laid Rockstar's way: 4-layer terrain shader blended by vertex colour 2 + Rockstar's own decals faded by vertex alpha |
| `site_rebuild/vanilla_copy.py` | Duplicate a building that is part of a Rockstar map model: cut its faces out of the model (every LOD), re-centre, lift its collision (poly boxes + non-ground triangles) out of the area .ybn and embed it; keeps Rockstar's texture dictionary by name |
| `site_rebuild/parking_plan.py` | Parking layout as data (stall rows, long truck stalls, hatched keep-clear boxes, arrows, accessible symbol) + a north-up plan PNG; `pave.py` paints it with Rockstar's worn road paint |
| `site_rebuild/arch_txd.ps1` | CodeWalker: an archetype's texture dictionary, lodDist and bounds from the game's ytyps (PowerShell 5.1: load ytyps with `New-Object YtypFile` + `.Load()`, no generic `GetFile[T]`) |
| `site_rebuild/ents_at.ps1` | The map entities (archetype, ymap, position) near a point: find the model behind a surface you like |
| `site_rebuild/shader_probe.py` | A vanilla ydr's materials: shader, textures, parameters, vertex colour and UV stats (Blender) |
| `site_rebuild/proc_tex.py` | Band-pass noise for small surfaces of our own (the lawn edging) |
| `site_rebuild/tex_scan.ps1` | Every map texture whose name matches a pattern, with size and dictionary -> `survey/<name>.tsv` |
| `site_rebuild/tex_extract.ps1` | Named vanilla textures as DDS (`name` via the scan, or `name@dict.ytd`), largest copy |
| `site_rebuild/tex_sheet.py` | A contact sheet of a folder of DDS files (Blender), to pick textures by eye |
| `site_rebuild/vanilla_tex.py` | The picked vanilla textures (roof, lawn, the Harmony lot's layers + decals); its name list feeds `tex_extract` |
| `site_rebuild/grass_at.ps1` | The grass-instance batches near a point: archetype, count, scale, lod, blade colours |
| `site_rebuild/lawn_grass.py` | Grows a lawn with vanilla grass batches in its own ymap (GrassInstanceList, contentFlags 1024) |
| `site_rebuild/vanilla_extract.ps1` | Everything in a box from the server's game build: map XML (world-wide maps only with an entity in the box: the street wires), lodlights, .ybn; or named .ydr |
| `site_rebuild/vanilla_models_bowl_example.py` | Which vanilla models near the site are terrain / wires / trim / cleared / cover (TRIM models are named: they bypass the reach filter) |
| `site_rebuild/trim_bowl_example.py` | Cut a KEPT vanilla drawable back where the lot now runs: a planter cut at a drawn line (faces crossing it bisected, the far side deleted, each wall / opaque hedge end capped in its own material with the hull of its section), and a road's curb + the curb-like gutter strip at its foot taken out along a whole frontage mouth. Blender, no shapely (site_plan's pure-Python polygon tests) |
| `site_rebuild/site_outline_bowl_example.py` | The lot outline round a kept street: `asphalt_edge` (the drawn road less curb, gutter strip and paint, traced per row), `mouth()` (the frontage strip opened to the road), FRONT zones less the drawn road |
| `site_rebuild/ground_bowl_example.py` | The drawn ground draped on the grade: cells clipped to the outline and triangulated (constrained Delaunay), blacktop under-layer at the street edge |
| `site_rebuild/grade_bowl_example.py` | The site's new grade: the lot's plane falling to the road at the drive, FRONT zones graded as banks to the road's own height, the arch feet cones, the round road end hold |
| `site_rebuild/powerline_bowl_example.py` | A moved street pole (spans rebuilt at Rockstar's insulators) + a new pole line round the lot with a service drop to the building, spans drawn with Rockstar's cable shader |
| `site_rebuild/cw_import.ps1` | CodeWalker XML -> .ydr for every `*.ydr.xml` in a folder, each loaded back as the check |
| `site_rebuild/roadworks_bowl_example.py` | A round road end of blacktop only (the road's own asphalt on its own mirrored mapping, out to the curve), as a closed solid (the hedge piece it once had is gone: see the field notes) |
| `site_rebuild/road_end_bowl_example.py` | The round end's geometry: the circle tangent to both cut curbs (straight lead + one arc), the road's height and slope carried past the cut and eased level, the asphalt mapping fitted per mirrored half, the grade hold and the lot carried up to the curve (`lot_reach`) |
| `site_rebuild/tex_extract_bowl_example.ps1` | Rockstar textures by name for the server's game build; `name@dict.ytd` from one dictionary, `name@model.ydr` from a model's own embedded textures |
| `site_rebuild/ybn_procs.ps1` | Material / procedural id / colour combinations of the collision at a point |
| `site_rebuild/vcol_stats.py` | Vertex colour layer stats of drawables (what Rockstar bakes into its ground) |
| `site_rebuild/ytd_build.ps1` | One texture dictionary from a folder of DDS files (for drawables that reference textures by name) |
| `site_rebuild/rig_swap.sh` | Close the game, swap the map resource on the rig, so stopping a map never crashes a connected client |

| `site_rebuild/open_ground/` | A site on open ground (Block Boyz, doc 12 "Preparing a site on open ground"): two-pass vanilla extractor, road-collision outline, membrane grade with a flat pad + sculpture-foot cones, collision cut + graded, vanilla ground lowered, wire spans on removed poles out (checked against the building / arch / sag), the lot's drawn ground, offline ground gate |
| `drift_track/` | A drift track as one model: plan (`drift_plan.py`), builder (`drift_track.py`, Blender), offline fit check (`drift_fit.py`), in-game self-driving test with video (`drift_rig.lua`, `drift_rig.py`) |
| `custom_props/reskin_prop_example.py` | A Rockstar prop's own-named copy with a newly drawn texture (a bench in black leatherette) |
| `prop_extract.ps1` | Named props as .ydr, with their shaders, textures and LODs |
| `rig_queue/` | The test rig's queue (who is on it, who is next, end signal, hands off) with its tests; installed as C:\C9Test\rig_queue.py behind rig_lock.sh |
| `rig/` | The test rig helpers (harness resource, t.sh, shots, recording, full restart, mirror_cleveland.py) saved from C:\C9Test |
