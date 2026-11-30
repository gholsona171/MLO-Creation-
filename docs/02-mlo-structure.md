# 02 · MLO structure — the rules the engine enforces silently

## Rooms and portals
- **At most 31 rooms + limbo per MLO.** The room id lives in 5 bits of the collision material. Group small spaces into one room
  (a bedroom and its en-suite can share an id; stalls and closets too).
- Room ids must run 0..n without gaps.
- Portal corners: the winding normal points INTO `roomTo`. Every window bay needs a limbo portal or you see nothing outside.
- A wall section with no geometry between two rooms shows as a floor-to-ceiling "sky strip" seam. When a partition stops short of a
  core or corner, add the missing piece as its own partition (Tower City spa: the stretch beside the lift core was missing).

## Collision
- **Embedded bounds in an MLO entity never collide.** Interior collision is a separate static ybn listed in the manifest's
  `Interiors > Bounds`.
- **The interior ybn must be in MLO-local coordinates** (the lot frame), not world. A world-frame ybn lands ~190 m away.
- Glass gets no useful collision (flag 64 does nothing); use a thin invisible box if a pane must block.
- Shape-test material hashes are not joaat of the material name.
- **A drawable's own (embedded) collision loads only when its archetype's `physicsDictionary` names it** (set it to the model's
  own name). Left empty, the model draws but rays, peds and cars pass through - found 2026-10-23 on the wow2easy roadside sign, asphalt
  lot, junkyard wall and gates (a box test: same ydr, empty -> no hit, own name -> hit). Probe every new collider in game.
- **Merge collision per room: one `BoundGeometryBVH` child per room, never one per box.** Sollumz
  `convert_objs_to_single_composite` makes one child per Blender object, and the game appears to spend one physics instance
  (phInstGta pool, 16384) per child: Tower City's thousands of one-box children went with the "phInstGta Pool Full" crash.
  Rockstar's interiors have 3-47 children. Before the composite, join every collision object of a room into one mesh and give it
  fresh collision materials per (room id, flags) - e.g. one plain + one FLAG_STAIRS - with `m.update_tag()` (see the RoomID rule
  below). Tool: `tools/merge_cols.py`. Residence floors 2026-10-23: 3,446 boxes -> 22 children (one per room).
  PROVEN 2026-10-23: merging all of Tower City (about 7,500 children -> 75) stopped the crash: the lift ride that crashed at the
  lobby stop and 4 of 4 noclip flights across the map ran with 0 pool errors. Put the merge inside the shared export step so
  every build gets it, and after a big merge rebuild every lot that uses the shared kit and run its clash sweep (a kit change made for one lot can surface overlaps in another).
- Probe with real floats: in Lua 5.4 `2395` is an integer and a shape-test native reads it as a garbage float (every ray "misses").
  Write `2395.0` or add `+ 0.0`.
- **The interior collision ybn must carry the MLO archetype's own name** (`<mlo>.ybn`). Any other name: the interior loads
  (`IsInteriorReady` = 1) but nobody is ever inside it.
- **Check the shipped ybn's RoomID, not the Blender value.** Run headless, Sollumz exports Blender's *evaluated* copy of each
  material. A `collision_properties.room_id` set from Python after import stays 0 in the file until you call `m.update_tag()` +
  `bpy.context.view_layer.update()`. Symptom: `GetInteriorFromEntity` = 0 standing on the floor, and since room props draw only
  when you are in the room, "all the props are gone". Verify: CodeWalker `YbnXml.GetXml` → every `<RoomID>` in `<Materials>` ≥ 1.

- **Out of room ids? A second MLO at the same origin.** A 31-room MLO that is full gets a sibling MLO for new floors (same lot
  origin, heading and z, its own ytyp registered with `DLC_ITYP_REQUEST`, its own `<mlo>.ybn`). Put floors linked by an internal
  stair in ONE MLO so the stair is one room through them. The two MLOs' boxes overlap; the room id in the collision under the
  player decides which interior he is in (verify `GetInteriorAtCoords` on the rig).

## Metadata
- The MLO's `itypDepArray` must list the ytyp of **every** prop placed in it. Build it from a survey (`find_arch_ytyp.ps1` →
  `arch_ytyp.json`) and fail the build on any unknown prop. A hand-kept list once missed `int_residential` and the tables never streamed.
- **Exterior archetypes never go in the INTERIOR_DATA ytyp** (they silently don't draw).
- Plain entity rotation quaternion = the conjugate of the intuitive one: (0, 0, -sin(h/2), cos(h/2)).
- **Stale archetype bounds** → blue sky / missing walls at certain camera angles. Recompute bbMin/bbMax from the exported geometry
  before every compile.
- Added room entity lodDist ~300–600; props 80–150.
- **Register every custom prop ytyp with `data_file 'DLC_ITYP_REQUEST'`.** A plain ymap pulls its custom ytyps in on demand; an
  MLO does not. Entities whose archetype isn't registered are silently skipped (`IsModelInCdimage` = false). Converting a prop-ymap
  shop to an MLO made every custom prop and door vanish until this was added.
- **An MLO room drawable needs `textureDictionary` set if its textures live in a ytd.** With it null, non-embedded textures bind to
  whatever was bound last (walls rendered with the floor's marble). The same goes for an exterior skin sharing the shell's ytd.
- Some door props are never instantiated as MLO entities even with an identical archetype and flags to one that works (wow2easy
  junkyard: the bay roll-up `rocky_door113`). A roll-up door sitting in an outer-wall opening can be a plain exterior map entity
  instead; keep its portal.

## Hiding vanilla buildings and LODs
- Hide a vanilla LOD by swapping its archetype for our own empty model in our ytyp (not lodDist 1, not a .ydr stand-in).
- Exterior lights of removed buildings fade at 60 m: remove their LOD lights too (`l0_lodlights.py` in Tower City).
- **Swap a LOD whose every descendant is gone - in EVERY ymap, the road ymaps included** (Tower City, 2026-10-24: "dark props
  floating in the air from far away, gone when you get close"). The removed roofs' AC units, masts and dishes were HD children of
  the ROAD ymap's prop-combo LODs (`dt1_props_combo0412_06_lod` ...), which the level-0 rule never touched ("road LODs stay"): the
  HD went, the LOD kept drawing them at distance. Rule (l0_maps.py): walk each LOD / SLOD1's descendants (parentIndex points into
  the `<parent>` ymap; a LOD's SLOD1 sits in the same ymap); all removed -> swap it to the empty model. Leaves you have no copy of
  count as kept (conservative). A LOD/SLOD1 with only SOME descendants removed keeps its entity; cut its MODEL by the lot outline
  instead (l0_cut_lod.py on the district dictionary that holds it - find it with `arch_dict.ps1`, the archetype's
  `drawableDictionary`). Tower City: 70 LODs swapped, 6 prop-combo SLOD1 / LOD models cut.
- **A vanilla piece you MOVE must move in its LOD and SLOD models too** (Tower City driveway pillar, 2026-10-24: moved 12.3 m in
  the HD deck model, but from a distance the deck's LOD and the SLOD1 over it still drew the column at its old spot). Swapping the
  LOD to an empty model would drop the whole deck at distance, so apply the same move rule to the LOD models: find the LOD entity
  (the HD entity's parentIndex into the `<parent>` ymap; its archetype is often only a hash, e.g. `hash_D50B466A`), find its
  drawable dictionary with `arch_dict.ps1` (matches hash names too: here `dt1_rd1_r1f_slod1_children.ydd`, not yet in our LOD
  folder - extract it with `extract_by_name.ps1`), and move the same faces there (LOD materials are the HD names + `_lod`; an SLOD
  has one material, so select by position + |normal z| <= 0.5). A LOD whose HD model is exempt from the lot cut must not be lot-cut
  either. Tower City: the move rule's `lod` entries in `ext_plan.py`, applied by `l0_cut_lod.py` (`ext_rules.apply_lod`); the build
  fails unless the expected face counts moved.
- **See a LOD up close: `OverrideLodscaleThisFrame(s)` every frame** (a thread) makes the game pick lower LODs near the camera - far
  views of a spot under a deck are always blocked by something. Distances scale by s: with 0.08 a 145 m HD fades at 12 m and its
  400 m LOD draws to 32 m; with 0.04 the SLOD1 shows. Same camera, three shots (normal / 0.08 / 0.04), before and after
  (`tc_ext_final.sh` i4). The before showed the ghost column fading in at 0.07-0.09.
- Find a floating thing's position from two or three screenshots: set a scripted camera, then `GetScreenCoordFromWorldCoord` on a
  3 m grid of candidate points and keep those landing on the thing's pixel in every view (the rays cross at the thing).

## Stairs
- 0.20 m rise / 0.27 m going, ramp collision under the treads. Size the stair first, then build the shaft around it.
- A stair in an open room (a house hall, a lobby) should not be a solid wedge: Antonio (Graveyard villa, 2026-11-24) asked for it
  "hollowed out, like real stairs". Build an open-riser floating stair instead of `tc_kit.stair()`'s visuals: 6 cm hardwood treads
  with open gaps, one steel spine down the middle (a block under each tread), frameless glass on each open side with a slim
  black handrail, open underneath. Keep `stair_plan()` for the numbers and `colprism(..., stairs=True)` for the walking ramp on
  the nosing line; the glass sides get collision (no falling off the top). Cap the side glass just under the upper floor where
  the void rail takes over, and stop it 1 cm short of the slab edge (no shared plane). Source:
  graveyard_towyard `tools/house.py`, "the stair".

## Windows
- Each window bay = a real hole in the shell + a reveal + one glass pane in the face plane + a limbo portal. Two glass layers close
  together flicker (draw-order swap); keep one.

## Mirrors (real reflections)
Copied from the Diamond penthouse (`vw_dlc_casino_apart.ytyp`, its bathroom mirrors):
- The mirror surface is a flat panel with shader **`mirror_default.sps`** (white diffuse + white spec, specularIntensityMult 1,
  render bucket 1). Glass shaders and vanilla mirror props on their own render grey or black.
- Each mirror gets an MLO **portal from its room to limbo (room 0)** whose four corners are exactly the mirror rectangle, on the
  mirror's plane, winding normal pointing into the mirror (away from the room). **Portal flags 260** in Rockstar's bathrooms
  (4 = mirror, + 256); 4 alone on a lounge mirror; 1284 on another bath. No attached objects.
- Rockstar's mirror entity uses entity flags 1572864; a community guide quotes archetype flag 8192, entity flag 559415298 and portal
  flag 1284 — verify on the rig, the Rockstar values are the reference.
- The game renders one mirror at a time (the nearest visible); keep mirrors where players look into them.
- **Merges are for COLLISION only.** The per-room collision merge (above) joins invisible bound pieces; it must never join visible
  models. Never merge a mirror (or any prop) into a room drawable to save entities: a mirror inside the model that holds it reflects
  nothing (next rule). After any merge, look into one mirror in game.
- **The mirror must be its own entity.** The reflection skips the entity that holds the mirror surface. Our first mirrors were
  part of the room shell, so the reflection showed the room's props floating on black (flag 4) or on sky (260 / 1284). Rockstar's
  mirror is a separate archetype (`vw_vwint02_pent_*_mirror`), and so is ours now: `tc_prop_mirror`, a 1 × 1 m panel placed with
  scaleXY = width, scaleZ = height (MLO entities take separate XY and Z scale). Portal flags 4.
- **No portal flag cures a black window in a mirror** (vineyard estate, 2026-11-30, rig): 4, 10244 (+ 2048 portal traversal + 8192 sees exterior)
  and 11268 on one build all reflect a window black; closed door leaves do reflect. Three cures: move the mirror to a wall facing a solid wall;
  in a bathroom frost the window opposite (a pane + frame in the ROOM's own drawable, in the reveal: `op(..., frost=True)` in estate_kit); or
  stand something of the room's own in front. Do not read a bright patch at a flat angle as a working window: ours was a white shower.
- Test with the ped standing at the mirror: `tc_mirrorflag.sh <flags>` re-runs only the metadata (no Blender) for flag experiments.
- **A reflection draws only the mirror's own room - every opening in front of the mirror reflects BLACK** (Tower City salon /
  barber / dance studio, 2026-10-24: the mirrors on the back walls faced the shop windows, the shopfront and the doorway onto the
  gallery - another room - and showed black patches exactly there). Mirrors are portals into a mirrored copy of the room; portals
  out of the room are not followed. So put the mirror on a wall whose half-space in front holds only solid walls of the same room:
  e.g. a full-width "mirror wall" across the shop (open at both ends) with the mirror on its back face, the reception and the
  shopfront behind it. Anything behind the mirror's plane (the doorway, the windows, the wall's own end openings) is never
  reflected. Proven offline by reflected rays (Tower City `work/mall_gap_check.py`, pass 3: eye points on the floor, every ray
  reflected off the mirror must meet a face of the mirror's room before any portal).

## A wing of an existing building as its own MLO (Tower City parking, 2026-10-23)
- A wing with its own use (the podium's parking decks) is a separate MLO at the building's origin, like the residence floors:
  its own ytyp (`DLC_ITYP_REQUEST`), its own `<mlo>.ybn`, its own timecycle (`carpark_dt1_03` for parking).
- **Line every outer-wall face inside the wing with the new MLO's own geometry** (a 0.2 m lining per room). The building's
  exterior model draws its inside faces only through a portal: from inside an MLO room they are simply not there.
- Openings in the outer wall: cut the hole in the exterior model's wall (and leave out any fake window it crosses), add the
  same hole + arch to the lining, and put the portal on the **room side of the lining** - the exterior's reveal then lies beyond
  the portal and is drawn through it. A portal on the outer face leaves the reveal on the room side, where the exterior is not
  drawn (void reveals).
- Ramps between decks: a smooth profile (parabolic vertical curves of 4 m at both ends, <= 1:7 between); the slab over the ramp
  opens where the headroom drops under ~2.6 m. The air over the ramp belongs to the ramp's room: portals on the guard parapets'
  middle lines link it to the upper deck.
- Check the facade grid from the numbers, not from memory: the podium's pilasters were at -70.25 + 7.5 k, not where assumed.
  Put an opening inside one pilaster bay so no pilaster is cut.

## Cutting vanilla models by their own polygon (footprint cuts)
- The level-0 lot cut removes faces inside the lot outline. Where the outline takes in something that must stay (a freeway
  ramp along the lot edge), cut the model by **its own polygon only**: Tower City `plan/footprint_cuts.json` (model -> world
  polygons, written from the plan module) is read by `l0_cut.py`; models listed there ignore the lot outline.
- Prove it with a dry run (`l0_cut.py -- --dry <models>`: dead / kept counts + every dead face centre) and check every dead
  centre lies inside its polygons before cutting for real.
- The lot cut also removed collision you may still need: a freeway barrier's collision on the lot edge was cut while its
  drawable stayed (a barrier you can drive through). Probe the cut collision along every edge a car can reach.
- Joining a new road to a vanilla one: take the join line and heights from the vanilla **visual** vertices (a polyline that
  follows the road's vertical curve - a straight fit was 2 cm off) and start your **collision** where the (cut) vanilla
  collision stops (it ended 0.35 m short of the visual edge). Then there is neither a visual seam nor a collision step.
- A lot slab built from measured edge heights: replace outliers one at a time, worst first. A one-pass median filter let three
  edge points sitting on a raised freeway pull true ground points 2.3 m up (a cliff at the parking's doors).

## Ground around a building: lots, cuts and blending (wow2easy junkyard, round 7, 2026-10-23)
Five ground defects at one garage, each from a different source step - check all of them on every new lot:
- **Cut along the outline before deleting by centre.** A rule "delete the vanilla ground face if its centre is inside the lot"
  on Rockstar's 2-7 m terrain triangles deletes triangles that stick out past the lot's edge: holes in a strip beside the lot.
  Split (bmesh `bisect_plane`) along every edge of the outline first, then the centre test is exact.
- **The lot's hole is the building's FLOOR outline, not its outer walls.** The lot stopped on the walls' outer faces, the
  interior floor collision starts on their inner lines: a 4-6 cm slit with no collision under every door. Run the lot under
  the outer skins to meet the floor. Same for a door-hole cut: keep the floor faces in the cut box (a cut from 1 cm under the
  floor took the floor out of the doorway - an 11 cm slit under the front doors).
- **A space you call "office" may be an open porch.** A rect left out of the lot "because the building steps out there" was a
  porch: no blacktop, and the porch slab's collision had been dropped with the slab - a fall-through under the porch roof.
- **"Not a ground material" is not "wall".** Removing an old wall's collision by "non-ground material within 0.9 m of the
  line" also took the yard's CONCRETE floor beside it: holes along both sides of the new wall. Never remove a flat face that
  lies on the ground (up-facing, within 0.4 m of the ground height).
- **Blend a lot's edge with graded ground, in the drawn terrain AND the collision, from one function.** `lot_plan.apron_z`:
  around the blacktop the ground is held between a fill bank and a cut bank measured from the NEAREST edge (1 m shoulder 1 cm
  under the edge, rounded crest, then 1:3), plus 1:3 cones from the ground near the lot (an old pad's 2 m drop behind a ridge).
  `ground.py ground_z` gives the same height to the drawn sand (`terrain.py`) and the collision (`site_col.py`); both first cut
  their triangles on the outline and a 1 m grid where the grading reaches; moved / new vertices get normals from the new shape.
  Never grade inside the client's yard. Overlay layers (hard surface, decals) are not moved - the graded sand covers them.
- **Drape a lot on its own ground.** The lot's height grid sagged 0.4 m at a corner: nodes on the plan's boundary got no
  height and were filled from the cliff below, and the "pole" median filter took the pad's own corner for a pole. Keep plan
  nodes exact (boundary included), never filter them, fill dips under the blacktop (it may not fall faster than 6 cm/m), and let
  ground BESIDE it only lift its edge (ground higher than the edge), never drag it down (the apron fills lower ground).
- Where the lot runs into a gateway of a yard that must not change, ease the lot down to the yard's ground (2 m taper).
- Vegetation the bank buries by more than 0.5 m goes (`site_clear.py` `buried`); shallower bushes stay.

## Hairline cracks in reshaped ground (wow2easy junkyard, round 7 seams, 2026-10-23)
Antonio: "very thin lines in the perimeter, like it did not meet". The collision was closed (hole grid clean) - these were in
the DRAWN ground, so only a drawn-mesh check finds them (`wow2easy_move/tools/crack_check.py`).
- **A 1 cm step at an open mesh edge reads as a crack.** The sand shoulder sat 1 cm under the blacktop's open edge. Seen low
  across the edge, that 1 cm slot looks under the blacktop into its shadow, and shows as a dark, sky-coloured line. Make the
  meeting edges coincide: the shoulder exactly at the edge's height, and the sand cut at every node of the blacktop's edge.
- **Rockstar's terrain is one mesh per material, so every material seam is a pair of duplicated edges.** Cut only "the faces
  that move" and a seam edge gets cut on one side and not the other. That is a T-junction, and once grading moves the vertex it
  becomes a crack. Cut EVERY face across each line within the grading's reach (both terrain models, same rule, so their shared
  border is cut alike). Then split every edge that still has a foreign vertex lying on it (`terrain.py close_t_junctions`).
- Keep the blacktop's height straight between the sand's nodes. Along integer grid lines the lot's bilinear height is straight
  between 1 m nodes. An eased taper (the gateway) is not, so the sand needs a node at every one of the blacktop's 0.5 m nodes.
- Cut the collision on the same grid as the drawn sand, or the drawn and walked banks part by up to 10 cm at creases.
- crack_check reports T (a vertex on another edge's inside, 1 mm-2 cm off it, that no other edge meets) and G (an open edge no
  other edge meets within 2 mm / 3 mm). It leaves out the decal feather, ground under the blacktop and the wall's foot. It lists
  open edges Rockstar ships himself (found in his unedited model) apart and does not count them. Proven on the known crack: the
  deployed build gave 908 T + 501 G, including the west-edge line.
- **A collision BVH child holds at most 32,767 primitives** (Sollumz refuses to export more). Fine cuts in Rockstar's ground
  pushed one child to 38,000. Don't cut under the blacktop (it's hidden and never graded). Split an oversized child into
  sibling BVH children by x (`site_col.py split_bvh`) - his own files have several children each. A failed export leaves the
  OLD file in place, so read the build log for `Error exporting`, not just the file count.

## Removing vanilla: long collision boxes and removed interiors (Tower City, 2026-10-23)
Two ways vanilla collision survives a lot cut and blocks cars with nothing visible:
- **Long box primitives.** Rockstar's plaza edges / kerbs are single boxes up to 100 m long. Judging a box by its centre misses
  one whose centre lands in a notch of the lot outline. Sample the box's footprint instead: all inside -> delete; partly inside
  -> triangulate it, BAKE its transform into the mesh (`ob.data.transform(ob.matrix_basis)`, identity basis, then
  `view_layer.update()` - the cut planes assume no scale and `matrix_world` is stale until updated) and cut it like triangles.
  Cut our own building / bridge outlines in every collision file, not only the lot outlines.
- **Removed interiors still collide.** Deleting a vanilla MLO instance from its ymap does NOT remove its collision: the
  interior stays registered (GetInteriorAtCoords still returns it, IsInteriorReady false) and its static bounds - the ybn named
  after the MLO archetype's physicsDictionary (find it by Jenkins hash in the RPFs) - keep loading. Ship that ybn emptied
  (Tower City: l0_maps writes work/l0_mlo_gone.json, l0_col empties those). Only for interiors unique to your block: shared
  ones (CEO offices, import garages) are used by other buildings.
- Find such walls in game with horizontal rays per shape-test flag (only flag 1 hits = map), then
  `DisableInterior(GetInteriorAtCoords(...), true)` as a diagnostic: if the ray clears, it is the interior.

## Clearing the EDGES of a cleared block (Tower City exterior review, 2026-10-24)
A lot outline traced at the kerb keeps everything outside it - including the old building's pieces that stood outside it. The
owner found them all from the street: a car-park entrance block (PARKING letters, mesh gates, a louvred vent wall) standing in
front of the new portico, a road branch on a freeway deck running into the new facade, a deck pillar with no collision in the new
garage's driveway. Rules (Tower City `work/ext_plan.py` -> `plan/ext_cuts.json`, applied by `ext_rules.py` inside l0_cut / l0_col):
- **Walk the outline from the street before building.** Anything of the old block's own models (`dt1_11_*`) left outside the lot
  is a leftover. Find which model draws a thing by hiding candidates one at a time (`CreateModelHide(x, y, z, r, hash, true)`,
  screenshot, `RemoveModelHide`) - the PARKING block was the plaza model's part outside the lot, not a "parking" model.
- **Zone rules, not a bigger lot**: per zone a polygon + height band (+ a material regex) and the models it applies to (regex).
  A height band lets a deck-level zone leave the street under it alone; a material rule (`road|marking|damage`) takes a drive's
  tarmac and paint and leaves its kerbs and planters. Models that only need zone rules (the freeway structure, the street model)
  are flagged `ext_only` so the lot outline never cuts them.
- **Close a cut road with Rockstar's own edge**: the deck's west edge across the removed branch mouth is the sidewalk + kerb +
  barrier of the straight stretch beside it, CLONED (faces in a source box copied with a shift, clipped to the gap) - drawable and
  collision by the same rule. Pick a source stretch with no dropped kerb (probe it). Cloned / moved faces are protected from every
  later cut (a bmesh face layer), or the lot cut eats them again.
- **Moving a vanilla piece** (a pillar in a driveway): split its faces (material regex: never the cap beam over it), shift, stretch
  the top to the deck soffit if the new spot has no cap; its collision moves by the same rule (walls only: `col_nz_max`, below the
  cap). Keep it on the same structural line (the deck edge) and well clear of the doors' turning paths.
- **A zone rule's edge leaves whatever overhangs it.** The PARKING block's cut stopped at its south wall face; its louvre ledge and
  roof-planter lip stuck out 0.95 m past that and stayed, floating, as "dark wedges" in front of the new facade (reported as the
  portico entablature's end - it was not; ray the pixel before blaming the nearest new model). Dump the triangles 0-2 m beyond every
  zone edge (`tri_dump.py`, per material) and add an overhang zone with a height band that spares what sits under it (planters).
- **A kept vanilla piece next to a cut must end on structure.** The planter island beside the removed branch had been carried by the
  old building; with it gone the island hung 2.5 m past the deck fascia. Cut it at the deck-edge barrier's inner face, run the
  cloned barrier + fascia (and the barrier's collision) on beside it, and fill a curved gap (a rounded kerb leaving asphalt beside
  the new straight kerb) with the cloned sidewalk clipped to a polygon along the kerb's foot line (Rockstar's own gutter vertices).
  Clone clips may be any simple polygon: bisect along every edge, keep faces whose centre is inside.
- **What a removed piece hid**: the branch deck covered the old car park's down-ramp pit (to z 15.9, drawn only by the removed
  interior). Probe the ground under every piece you remove (rays down per 1 m, collision + material) BEFORE cutting it; close
  pits with ground at the neighbours' height.
- **New paving that meets kerbs exactly**: copy the removed tarmac's own BASE triangles (the material that tiles the drive; patches,
  damage, dirt, blends and paint are overlays on top of it - copying them all clashed) 12 mm up as the paving. Then it meets every
  kerb and planter with no gap and no overlap.
- Paving over a drive mouth stays flush with the street: bollards on the mouth line make it plaza, not a driveway.
- Switch the zones' AI off in script (`area_clear.lua` OFF_ZONES: roads in an angled area, ped paths in 1.5 m tiles - an axis box
  around an angled zone switches off the neighbouring sidewalk too, a navmesh block only beyond the new edge).
- Remove occluders over every zone too, and test triangles by overlap (21 points + corners), boxes by a 5 x 5 footprint grid:
  centre-only tests miss big pieces that span an outline (`l0_occl.ps1`, every `*occl*` ymap near the lots, best-ranked copy).

## The lot slab's edge (Tower City, item 6, 2026-10-24)
- A slab draped from heights at its outline's CORNERS only is a straight line between corners up to 99 m apart; the sidewalk
  beside it is not: on Alta St the slab stood up to 1.18 m proud of the sidewalk ("a tan ring hovering round the base").
- Sample the edge every 0.5 m at the ground 0.25 m OUTSIDE it (`lot_ground.py`): your own exterior paving where it is there, else
  Rockstar's unedited collision - the LOWEST up-facing surface from 2 m under to 0.8 m over the old line (a deck over the edge, a
  planter or hedge top never lifts it, a pit never drops it). Drape the inside on a 2 m grid from those samples (inverse distance,
  d^-3); never move an edge vertex; the skirt runs down the subdivided edge (extrude the boundary, not the original corners).
- ~~Give it the read of the sidewalk round it (light grey flags)~~ - not enough. Antonio, 2026-10-24: "either your sidewalk colour
  takes over the entire sidewalk, or you leave it to the base sidewalk colour - two different colours look crazy and patchy".
  Our ground outside the buildings IS Rockstar's sidewalk: copy his material from the road model beside the lot (shader
  `normal_spec_detail.sps`, its parameters, its sampler texture NAMES, textures NOT embedded - bind his road txd through the
  archetype's `textureDictionary`), his UV scale + direction (median metres-per-UV of his faces, aligned with the street grid) and
  his vertex colour 0 (inverse-distance mean of his nearest sidewalk corners). Tower City: `sidewalk_mat.py`, survey
  `tools/sidewalk_dump.py` (west lot dc_sidewalk001, east dc_sidewalk004, txd dt1_rd1_1). The only exception is a deliberately
  different plaza surface ending at a clean kerbed / banded edge.
  Two traps found on the rig: (1) his sidewalk texture is a STRIP texture - dc_sidewalk001 is 4 x 4 flags over u 0..0.9 plus a
  cobble / drain band at u 0.9..1 that he lays along the kerb; tiled over a wide area the band repeats every 5 m. Cut the paving
  every 0.9 tile across u and give each face u 0..0.9 inside its tile (the seam falls on a flag joint). Look at the texture first
  (extract it: CodeWalker DDSIO.GetDDSFile; a texture missing from the model's txd lives in a parent, e.g. globalroads.ytd).
  (2) Vertex colours: read and write `color_srgb` (what Sollumz stores in the file); `.color` is linearised and came out dark.

## Inside a lot there is ONE ground, and what you see is what you stand on (Tower City, Antonio's shots 71-81, 2026-10-24)
Waist-deep in the Power St sidewalk, knee-deep in a planter's lawn, dark jagged patches and a red kerb piece "floating" in our
paving, a hole beside the steps. All the same family: the drawn ground and the collision were cut by DIFFERENT rules.
- A drawable whose entity origin is OUTSIDE a lot is never swapped and only cut if it is in the cut list - but the lot cut takes
  the collision of EVERY file inside the lot. So Rockstar's street models reaching into the lot (sidewalks, old dropped kerbs,
  road overlays) stayed drawn on/under the slab with no collision (you sink into them, they poke through), and the planters / hedges
  we meant to keep whole lost their collision inside the lot (knee-deep in the lawn). Rules:
  * every vanilla STREET model reaching into a lot is cut by the lot (drawable) - find them all from the drawn set (below), not a
    keyword list; models cut only by their own rules (footprint / ext_only) also lose their street-level faces inside the lots
    (a z band, so decks over the lot stay)
  * every feature kept whole (planters, hedges, the freeway / off-ramp structure) keeps its collision: survey its drawn triangles
    inside the lots (`kept_features.py`) and protect the collision faces on them from every cut (`ext_rules.on_kept`, l0_col; a box
    primitive reaching one is turned into triangles first). A height rule ("road collision above z 34.5 stays") is not enough: the
    off-ramp's low end dips under it.
  * where our paving owns an area the lot slab has a HOLE there, and the slab's hole edge takes the paving's height (no two
    surfaces on one spot, no step between them).
- Gate: `tools/ground_check.py` - on the BUILT files, a 0.5 m grid round both lots, two looks (to z 50 for decks, to z 38.5 for the
  street under them): the TOP up-facing drawn face (every vanilla model round the lots placed like the game - `drawn_dump.py` from
  `near_entities.tsv` + the cut models + our exteriors) against the TOP up-facing collision face (every shipped ybn + every vanilla
  ybn round the lots the resource does not ship, `ybn_near_lots.ps1`). MISMATCH (> 5 cm, under 2.2 m - above that it is something
  you walk under), NOCOL (drawn, no collision), HOLE (inside our area: nothing drawn). It names the model and the collision file
  per cluster; `ground_probe.py u,v` lists every face at a point. Proven first on the deployed build: it found the waist-deep sidewalk
  (the off-ramp model drawn 1.3-2.2 m over the slab's collision), the knee-deep planters and the hole by the steps.
- A rule edge near a curved Rockstar kerb or a road whose kerb is at an angle: clone his kerb BENT onto the line you need (clone kind
  'bend', `ext_rules._bend`: the source strip is cut every 0.5 m across its line, copied along the target polyline - offset kept,
  heights shifted by the target's foot height). Used for the San Andreas deck's new west kerb (following the road's gutter line) and
  Power St's kerb across the old car-park mouths.
- Gate: `tools/slab_edge_check.py` (slab top 0.1 m inside vs the ground 0.25 m outside, every metre): proven on the old slab
  (116 + 27 points over 6 cm, worst 1.18 m) -> new slab 0 + 1 (a kerb crossing). After a re-drape, run the cross-drawable
  check: a building's ground-level ledge that sat 3 cm over a sagging slab is now coplanar with the true ground.

## Signs (Tower City signage audit, 2026-10-24)
- A sign is a panel 5 cm off a wall. Every one must lie on a free surface: not across a pilaster, a ceiling, a soffit, a frame, an
  opening (a sign over a doorway's void "floats"), and not taller than the band of wall it sits in (0.4 m over a door: 0.34 m sign).
  Centre facade / court signs in ONE pilaster bay (work the bay grid out from the numbers).
- Facing must be one of +u / -u / +v / -v: a helper that mirrors layouts (a-frame '+a') passed '+a' through unchanged on one side, and
  the sign routine read it as a v-facing panel: every north-side sign stood ACROSS its wall, through it ("CLEVELAND ... LESS").
  tc_kit.sign now asserts the facing.
- Where no wall carries a sign (over an opening or a stair foot), hang it: a backing board and two rods into the ceiling
  (`tc_kit.hanging_sign`).
- Check every sign offline against every triangle and prop: `work/sign_check.py` (CLIP / FRONT / VIEW / WALL / TEXT).

## Nothing floats (2026-10-24)
- Chandeliers under a glass vault hang from the vault's STRUCTURE: a rib at a purlin joint, a saddle clamped round the rib, the rose
  under it, a jointed drop rod. A rod ending under glass, or 9 m short of anything, reads as floating. Every lamp / pendant /
  chandelier / hanging sign / flag wire records its support point and direction (tc_kit.ANCHORS); `work/hang_check.py` casts 8 cm
  from each toward its support and fails on any that meets nothing.
- A glazed fan / end window: put every member (hub, spokes, concentric bars, rim) on ONE centre plane with distinct depths (no shared
  face planes), spokes on the rays from the hub from inside the hub to inside the rim, concentric bars as scaled copies of the rim
  line (they cross each spoke on its centre line), glazing bars on every pane joint. Bars in two different planes look detached.
- An underground room has no sky: a "skylight" of clear glass with nothing over it shows the void (sky, distant city LODs). Use an
  opaque backlit laylight (emissive panel in a frame) as part of the closed ceiling, and lights under it.

## Tenant floors inside one big room (Tower City upper floors, 2026-10-23)
- A big empty space that has to become many shops does NOT need a room per shop. With the MLO near the 31-room cap, the units are
  partition walls inside the one room (Tower City: each side's levels 2 + 3 = one room, 9 units + corridor per storey). Everything
  in the room is drawn together, so no unit can show void; keep one view portal per storey along the whole frontage (gallery ->
  room) instead of one per opening, and a mirror portal (flags 4) per mirror.
- Put corridor / partition walls that meet a street wall in the gaps between its window bays (work the bay grid out from the
  numbers first): a wall ending in a pane looks wrong from outside and cuts the window portal.
  Don't trust a plan to do it: Tower City's tenant floors claimed it and four walls still met the glass. Make the window layout
  read the partitions and put a stone pier wherever one lands in a bay (split the bay, drop pieces under 1.2 m), and check it.
- Partitions must TOUCH, never overlap: two boxes overlapping at a corner put two same-facing faces on one plane (a sweep clash).
  Give each corner square to one wall.
- Floor slabs meet at the walls' centre lines (no gap under a doorway, no overlap); ceilings the same.
- A stair through a ceiling: cut the hole in the lower storey's ceiling too and line the hole's ends between the ceiling and the
  slab (the first build left the level-2 ceiling across the stair: you climbed through it).
- Every metadata writer must pass portal `flags` through: east_meta.py dropped them, so a mirror portal would have been plain.
- Ambient people for new floors get their OWN life area (Tower City `shops`) with its own spot fill (`Config.AreaSpotFill`): the
  spot-ped cap is global, and spots built earlier in a script fill first, so 90 new upper-floor seats in the mall's area would
  have emptied the court's benches.
- Light-gap audit on floors that open onto a glazed court: a ray that leaves through a shopfront and out of the vault's glass is
  not a hole. Classify rays by where they cross the frontage (opening / window) before counting gaps (Tower City
  `upper_gap_check.py`: 10,602 raw "gaps", 47 left after that, all single rays grazing a bay edge).

## Room timecycle names must be lower case (2026-10-25)
CodeWalker hashes a room's `timecycleName` exactly as written; the game looks timecycle modifiers up by the **lower-case** hash. A name with any capital (`INT_mall`, `MP_casino_apartment_exec`, `int_GasStation`) silently gives the room NO timecycle. On Tower City every room except the all-lower-case `carpark_dt1_03` ran with none for weeks, so the night bloom fixes did nothing. Write `tc.lower()` in the meta writer and gate it with a test over the built ytyp XML. Check in game: `GetInteriorRoomTimecycle(interior, room)` must equal `GetHashKey(name)` (GetHashKey lower-cases). Try presets live with `SetTimecycleModifier` first; it uses the right hash, so a live test can pass while the built room still fails.

## Clearing a whole block to one flat lot (Justice Center phase 1, Davis sc1_19, 2026-10-28)
Tools: `tools/justice/` (build `build_p1.sh`; every step wipes its output and rebuilds from the game files).
- **Take the lot outline from Rockstar's own back-of-sidewalk line, not a hand-drawn kerb.** The sidewalks round a GTA block are the
  ROAD models (`sc1_rd_r*`); the block's own ground starts where their surface ends. `lot_outline.py`: union (shapely) of the base road
  models' up-facing triangles near the block, closed by +-1 cm, the inner ring round the block centre = the outline; every vertex keeps
  his z; a vertex is dropped only where the edge runs straight through it in plan AND height. The slab's edge then lies on his
  sidewalk edge vertex for vertex: no step, no slit, no overlap (the survey's rounded kerb polygon was up to 4 m off).
- With that outline the road drawables reach into the lot by slivers only (< 0.02 m2): nothing of the street is cut.
- **Road collision files hold the old block's collision** (Rockstar packs collision by area): the vehicle files `hi@sc1_rd_0/1/7/8`
  held the car-park ramps, sunken beds and walls; `sc1_rd_1/4/10/14` held the trees' trunk and crown CAPSULES (an olive's crown at
  z 39 and huge palms' crowns at z 48 stood over the empty lot). Find every collision file with ANYTHING inside the lot - triangles,
  boxes AND primitives - and cut it; primitives inside go at any height. Keep the trunks of props you keep (KEEP_R round them).
- **Kept props in the edge band stood on the old raised beds**: set them down onto the slab (`jc_frame.slab_z`), never let them float.
- **A wire set whose bounds centre is inside the lot is not necessarily the block's.** Trace every span (`tools/justice/wire_spans.py`):
  here all 50 spans hung between street telegraph poles on the sidewalks -> kept.
- **Cutting SLOD2 / SLOD3 by the lot leaves a hole at distance** - cut them (they drew the old tower) AND give the lot slab a
  lodDist as far as the SLOD3's (15000 m here) until the new buildings bring their own LOD chain. Road SLOD2s (`sc1_lod_04_rd`) also
  carried the block's ground inside the lot: cut them too. Prop-combo LODs with kept band props are cut by the lot shrunk by the band.
- LOD pass (Tower City rule) needs EVERY child ymap of the LOD ymaps you edit (`ymap_parents.ps1`), or a LOD whose children live in an
  unread ymap looks childless and is wrongly swapped.
- **Box occluders: CodeWalker's BBMin / BBMax are LOCAL** to the box's Position and turned by its Orientation (quaternion about z).
  Tower City's `l0_occl.ps1` read them as world corners, so no box occluder ever matched (fixed in the repo copy; Tower City's working
  copy still has the old test). Davis: 8 boxes (3 tower, 5 sheriff) found only with the world-space test.
- **The scenario-blocking pool is ~45 areas per client, shared by EVERY resource** (proven on the rig 2026-10-28 with
  `DoesScenarioBlockingAreaExist` on every box: Tower City's 75 strips loading first held 45, every later add - Tower City's last 30 and
  all of Justice Center's - failed silently; Justice Center loading first held 15 / 15). A 0 return is a valid first handle, not a
  failure. Rule: ONE `AddScenarioBlockingArea` box per lot (the lot's world bounding box; its corners over the sidewalk only stop
  loiterers there). Proof on a fresh join with every map loaded: `tools/justice/joint_proof.py` (boxes held, 0 AMBIENT peds - population
  types 1-5 - in every lot after 3 min, sidewalk walkers still present; script peds such as a venue cashier, type 7, listed apart).
  Result 2026-10-28: 3 boxes held (Tower City 2, Justice Center 1), 0 ambient peds in all three lots, 6 walkers on the Davis sidewalks.
- **Walkers are not stopped by navmesh blocking objects**: they kept wandering the old plaza navmesh, floating at its old height
  (z 30.5 over the z 28.3 slab). `SetPedPathsInArea(..., false, 0)` over a FEW boxes inside the lot (14 here: the 4 m strips merged)
  held 0 walkers over 3 min. Keep the calls few (Tower City: ~140 small ones crashed the game on load). No permanent clean-up loop.
- Scan EVERY scenario region for the lot's points (`scenarios_all.ps1`): the survey's davis / rancho scan missed strawberry and
  south_los_santos and the lot's west end.
- PowerShell variable names ignore case: `$p` in a loop overwrote the polygon `$P` (every point test was false).

## An MLO inside a glazed exterior shell: the atrium galleria (Justice Center phase 3, 2026-10-28)
Tools: `tools/justice/p3/` (copies; the project runs from `JusticeCenter/work/p3`, `build_p3.sh`).
- **One room for a full-height galleria**, MLO-local = the lot frame (the exteriors' frame), so plan numbers carry over unchanged.
- **Exit portals on the stone / mullion BACK plane**, not on the glass: the curtain's mullions stand 0.15 m behind the pane, and
  exterior geometry on the room side of a portal is never drawn from inside. Make the portal span the whole opening between the
  room's linings, the end piers included, or the piers' inner faces become full-height sky strips.
- **Glass roof: the portal goes UNDER the beams** (roof - 0.55). The beams are exterior and are drawn only through the portal. The
  room's linings run up to the glass (the room's own drawable is always drawn), inset by exactly the distance the exterior insets
  its roof glass (`atrium_pieces`), so linings and roof meet with no gap and no overlap.
- **The hull band goes to the MLO** (`SEE_OUT` -> `mlo_voids`), so the MLO must bring the perimeter's collision itself: each
  curtain wall's full stone depth minus its door openings, and the roof glass as a walkable slab (or people on the roof fall in).
- Doors in a curtain wall: the leaves are MLO entities attached to that wall's exit portal, in the glass plane. The exterior cuts
  the opening (door top + 10 cm) and keeps the bays above as glass.
- Gate `jc3_gap_check.py`: portal-aware rays (one-sided faces, glass passed, a ray crossing an exit portal is fine), a grid pass
  plus a seam scan along every lining. Proven on a planted 0.6 m floor slit along the north glass (189 gap rays) before the clean run (0).

## Interior vertex colours: measure Rockstar's, per surface (2026-10-28)
Since 2026-10-29 tc_kit writes these itself: `init(vcol={room: 'glazed' | 'enclosed'})` + `VCOL_INT`, exteriors `VCOL_EXT` (field notes
'tower-city-night-glow', gate `tools/towercity/vcol_check.py`). Before that it wrote every interior Colour0 as (0, 0.2, 0) through
`.color` (linear: G ends up 123/255), and exteriors as 1.0. Rockstar's
interiors, measured with `tools/justice/p3/vcol_stats.py` on CodeWalker XML (median per floor / wall / ceiling and shader):
| Room kind | R (natural ambient) | G (artificial ambient) | B |
|---|---|---|---|
| enclosed (Mission Row `v_20_policedlc_shell`, IAA reception, bounty office) | 0 | 0.55-0.95 | 0 or 255 |
| small windows (Sandy sheriff `v_47_sheriff_shell`) | 0.12-0.30 | 0.17-0.44 | 0 |
| glazed (high-life apartment `apa_mp_h_01_shell` floor 154/107, walls 114/115; Pacific Standard shell 47-146 / 106-196) | 0.2-0.6 | 0.4-0.75 | 255 |
Write per room and surface class with `color_srgb` (what Sollumz stores) after `new_drawable` (wrap `TK.K.new_drawable` in the
build; never edit tc_kit). Emissive-shader faces keep 1.0. Check the BUILT file: `local_xml.ps1` turns a local ydr / ybn into XML,
then `vcol_stats.py` reads it (the galleria came out 153/107/255 floor, 115/115/255 walls, as written).

## Rain inside: glass roofs need a rain cap (Tower City court, 2026-11-10)
Antonio: "if it rained outside, it rained in the building". Only the mall court under the glass barrel vault (and the galleries / shop
rows that look into it) got rain; every room under an opaque roof stayed dry. Proven on the rig (THUNDER, 21:00, the streak meter
`tools/rain/rainmeter.ps1`, one probe map of test slabs over the court):
- **GTA stops rain with a top-down height map of the OPAQUE, UP-FACING EXTERIOR faces.** Being inside an MLO room does not stop it
  (the court is a room of `tc_under`, rain fell anyway); there is no room / portal / MLO flag for it. A room whose portals never reach
  limbo shows no rain at all (P1 under the court stayed dry with only glass + the court floor over it), but any room that sees the
  outside through a portal gets the rain box drawn in it, clipped only by that height map.
- What does NOT count: glass (alpha bucket - the vault's clear panes), interior room drawables, script-spawned props (CreateObject
  containers over the vault changed nothing), and faces turned DOWN (the map culls back faces). Model render masks without bit 0
  (2, 16, 32, 64, 128, 252) and entity flag ONLY_RENDER_IN_SHADOWS do not count either.
- What counts: one up-facing opaque face in an exterior drawable. Streaks under the probe strips (court floor, looking along it;
  open court 7.5k): two-sided slab 1.6k, **top face only 1.1k, top face only with model RenderMask 253 (no shadow pass) 2.1k**,
  bottom face only 14.7k. Looking up from below, the top-only face is invisible (a back face).
- **The fix (tc_kit `rain_cap`)**: every sloped glass pane gets a rain cap - the same polygon 5 cm outside it, wound to face up, opaque
  (`darkglass`), no collision, in its own exterior drawable (`tc_mall_raincap`) whose model RenderMask is **253** (all passes but
  shadows, so the sun still falls through the vault). On a curved roof offset radially from the barrel's axis so neighbouring caps
  share their edges; on a flat or lean-to roof offset STRAIGHT UP (along the normal the lean-to's high edge moved 2 cm off the
  vault's springing line and the gate caught a 2 cm strip with only glass over it). Upright glass (|n.z| < 0.2: windows, clerestory, fan window) needs none. From inside nothing changes (the cap is
  a back face); from outside / above the vault reads as dark tinted glass.
- Gate: `tools/rain/rain_cover_check.py` (Tower City `work/tools/`, in `build_east.sh`): every room floor point (1 m grid) must have
  an up-facing opaque exterior face above it; "glass only" fails. Rooms with only room geometry or nothing above (underground: the
  street and vanilla ground over them are not in the build files) are advisory - check them on the rig.
- Any MLO with a glass roof has this: the Justice Center atrium galleria (doc 02, phase 3) has a glass roof and no cap yet.
- Result on the rig (2026-11-11, THUNDER 21:00, full restart with the rebuilt resource): no streaks under the vault, in the galleries
  or the shop rows (before: streaks over the whole court, against the vault and in front of the shopfronts); the vault reads as
  dark tinted glass from above; pool, lifts and landing doors unchanged; no new FiveM memory warnings.

## Wall finishes are a shell round the walls, never boards on faces (Justice Center police HQ, 2026-11-11)
Antonio walked the police side and found "walls that are not connected, walls at weird angles, weird lips ... it didn't texture
everything properly". Cause, all in one pass: the skirting / wainscot / rail bands were laid AFTER the walls by reading each wall
FACE and putting a box proud of it. That pass skipped faces under 0.45 m (returns, jambs, pier sides), so bands broke at every
convex corner; it cut each band against whatever was already laid, so ends stood out as lips beside door casings; and the navy, gold,
skirting and tile were flat paints (64 px colour, no normal map). The courthouse side had a cousin: walls built as horizontal bands per
lining plus free-standing partitions, which crossed at every T-junction (coplanar faces, ~2600 sweep clashes once an "overlap 2 cm"
patch was tried; ~500 without it).
- **Build walls as a core + a shell.** Every wall (lining strips, partitions) is recorded as a 2D footprint in its plain finish. The
  finish bands are then one SOLID SHELL computed from those footprints: cut the room's plan on every wall edge +- each band depth;
  each cell knows its square distance to the walls and which wall it fronts; it gets a band where it is nearer than the band is deep.
  The shell wraps convex corners and meets itself in concave ones by construction; cells never overlap, so nothing z-fights.
  Tool: `tools/justice/p3/jc_shell.py` (`record`, `keep_clear`, `build(rooms, holes, bands_at, depths)`).
- Built-ins claim wall space: the shell is cut by door / window holes, by every solid box already standing (counters, casings,
  kit, bookcases, pilasters) and by keep_clear boxes for meshes (arched backdrops, framed boards), so bands stop on their sides.
- Partitions are core walls like any other: never draw a partition with its own bands - the shell gives it bands on both faces.
- Built-ins and plaques stand ON the core face (the shell stops round them) or off the shell's depth plus 2-3 cm, never 1 cm.
- A soffit / tray ring starts at the lining faces, not the room rect (it otherwise sits inside the lining: coplanar outer faces).
- No flat paint on a wall: re-colour a Rockstar surface (luminance kept, its normal map) or paint your own 256-512 px texture with a
  normal map (tiles with recessed grout, brushed metal streaks). Keep the approved colours.
- Gate: `tools/justice/p3/jc5_surface_gate.py` on the build's saved scene: SLIT (two solids facing 1 mm - 6 cm apart with an
  open gap of 10 x 10 cm or more), ANGLE (wall-sized faces off the lot grid), FLAT (64 px diffuse and no bump), UV (faces of
  0.25 m2+ with texture density off by 3x). Proven on a planted rotated cube + 2 cm slit + flat paint before each run.
- Audit at ped height before and after: 4 diagonal views per named space (`jc5_audit_cams.py`). Force the city lights on for the
  shots (`SetArtificialLightsState(false)`): the server's electrician job runs citywide blackouts that make rooms read black.

## Garage floors, power poles and yard lamps (Graveyard tow yard, round 13, 2026-11-24)
Antonio: "garage has a lip it shouldn't", "pole in front of house should be moved", "a wire that's not connected to nothing", "one light".
- **A garage floor is its own level, flush with the drive** (paving + 0 to 1 cm). One house floor for every room left a 19 cm render
  lip under the roll-up doors. Give rooms a floor level (`house_plan.floor_z(room)`), and everything that stands on a floor reads
  it: the slab under that room, the room's finish, the wall linings and partitions on its edges (down to the lower side's floor),
  door casings per face, furniture, ceiling-light drops. The garage slab runs out under each door to the wall's face (a concrete
  sill whose top = the finish): no white wall top in the doorway. A real step (one riser) stays at the inner doors.
- **Never pave under a house footprint.** Hidden while the floor sat high; the lowered garage met it and the paving showed through.
- **A step that wipes its output folder also wipes the texture dictionary built from it** (`pave.py` -> `jy_pave.ytd`): rerun the
  dictionary step after it, or the whole lot renders purple / sand in game.
- **Moving a vanilla power pole:** rewrite its `position` in its own ymap (same entity, index, LOD parent, rotation), check the new
  spot is inside the ymap's entitiesExtents, and carry every span end held at it by the move (re-string the span between its
  ends, sag scaled with the length). Distance-model cut and camera solids read the new place (`site_plan.POLES_MOVED`).
- **A drop down a pole (both ends on the same pole, one well below the other) hangs loose when its feeder is gone** (the old yard
  lamp's feeder was cut, its 5 m drop stayed). It stays only if a kept span starts at its foot; the feeder can be in ANOTHER wire
  model, so collect every model's kept span ends first, then judge (two passes: graveyard `tools/wires.py`, `wires_all.sh`).
- **A yard light: reuse a lamp the site already has.** Probe its model in game (`StartShapeTestRay` at the post, `GetEntityModel`,
  `GetModelDimensions`: the shop's car-park lamp, 12.7 m, two heads); its lights come on with the street lights (dark at 23:00,
  not yet at 21:00 dusk). Give its base a hatched island at a row's end so no stall is lost.
