# Field notes

Lessons kept as working notes during the builds (Cloud 9, Tower City, the junkyard garage), one per section. The docs 01-08 hold the worked-out rules; these are the short originals.

## mlo-archetype-bounds

Geometry added to an existing drawable (extending a floor/landing, raising a shaft) does NOT update the archetype's
bbMin/bbMax/bsRadius in the ytyp. GTA culls the whole drawable by that stale box, so from some camera angles the area
outside the box vanishes and sky (blue/white) shows through. Cost a day of chasing portals/room flags on Cloud 9 (2026-10-10).

**Why:** visibility uses the ytyp archetype bounds, not the ydr's own bounds.
**How to apply:** run work/v19_bounds.py (re-derives every custom drawable archetype bbox from geometry) before every
TequiBuild compile of v_int_64.ytyp; for any MLO, recompute archetype bounds after editing a drawable. Also check portals
cover the full opening when an opening is widened, and that rooms use the same room flags as their neighbours.
Related: [[cloud9-mlo-project]], [[feedback-mlo-stairs]]

## gta-hide-vanilla-lods

Proven in game on the Cloud 9 lot (2026-10-11):
- Removing an HD entity from its ymap is not enough: its LOD parent (in the `<parent>` ymap) draws in its place.
- Setting that LOD entity's lodDist to 1 is ALSO wrong: the SLOD above it then draws (blurry billboard).
- Vanilla LOD archetypes live in drawable dictionaries (.ydd), so a same-named .ydr "empty stand-in" is ignored.
- What works: keep the LOD entity, its lodDist and hierarchy; set its archetypeName to our own empty archetype
  (tll22_empty: plain DRAWABLE, 1 cm quad buried 5 m) defined in a resource ytyp + `data_file 'DLC_ITYP_REQUEST'`.
- Edit every same-named ymap variant (base, hei_, apa_; patchday copies are overridden by name).
- Exterior lights inside a drawable do work; the Sollumz template light had light_fade_distance 60, which hid them
  from more than about 60 m away. Set the fade to 150 or more and add a corona for visible heads.
- Cutting decal/ground faces under a new slab: bisect along the footprint edges first, then delete the inside faces.
  Deleting only fully-inside faces leaves pale wedges; deleting whole crossing faces leaves gaps.
Related: [[cloud9-mlo-project]], [[mlo-archetype-bounds]]

## gta-ymap-entity-gotchas

Found on Tower City level 1 (2026-10-19). Two map-entity rules:

**Quaternions by entity type**
- MLO instance (CMloInstanceDef) in a ymap: the real rotation (0,0,sin(h/2),cos(h/2)).
- Plain CEntityDef in a ymap: the conjugate (0,0,-sin(h/2),cos(h/2)).
- Entity inside an MLO: also the conjugate.

**Where exterior archetypes live**
- An exterior entity's archetype must live in its own plain ytyp, loaded with DLC_ITYP_REQUEST.
- If it sits inside the MLO's ytyp (which _manifest.ymf flags INTERIOR_DATA), the ymap entity never draws. There is no error.
- CreateObject of the same model still works, which hides the problem.
- World-space collision (separate ybn) still works too, so raycasts look fine.

**Debug tell:** what you see at the spot is only the interior geometry, drawn through the portal.

Related: [[tower-city-mlo]], [[mlo-archetype-bounds]].

## mlo-copy-rockstar-materials

When a material or effect won't come out right in an MLO, look at how Rockstar (or other creators) did it and copy
that, instead of guessing shaders. Antonio asked for exactly this on 2026-10-11 after two failed glass attempts.

**Why:** guessing gave opaque white/green "glass" twice; reading apa_mp_h_01_living_glass2 fixed it first try.
**How to apply:** extract a vanilla model that has the effect (TequiBuild extract), import in Sollumz, dump each
material's shader filename, render bucket and parameters, then reuse them.
- Clear glass: `glass_normal_spec_reflect.sps`, render bucket ALPHA, alpha diffuse (dark tint, alpha ~.05 for clear,
  .16 is milky), flat normal/spec, dark EnvironmentSampler, reflectivePower ~12, falloff 400, fresnel .85.
  `glass.sps` in the opaque bucket renders solid.
- Metal (club handrail ba_trad_rails): normal_spec, specularIntensityMult .7-.9, falloff 30-60, specularFresnel .9;
  its texture is chrome, so for brass use a dark gold diffuse (~.34,.235,.085) with those values.
- Rockstar props reskinned beat hand-modelled furniture for chairs/stools; hand-model only shapes vanilla lacks.
- Colours sampled from reference photos are sRGB and already lit: convert to linear (and darken) before writing
  them into our DDS textures, or they render far too bright (tomato-red booths, 2026-10-11).
- Run work/v26_collision_audit.py after layout changes: stale 'Fitted furniture collision' meshes and leftover
  vanilla boxes caused invisible blockers and walk-through walls.
Related: [[cloud9-mlo-project]], [[gta-hide-vanilla-lods]]

## mlo-mirrors-separate

A working MLO mirror = its own entity (Tower City: tc_prop_mirror, mirror_default.sps) + a mirror portal (flags 260) on its plane.
Built into the room drawable it reflects nothing - the reflection skips the entity holding the surface. The phInstGta crash fix
(2026-10-23) merges COLLISION per room only; never merge mirrors or props into a room model to save entities.

**Why:** Antonio, 2026-10-23: "that didn't merge the mirrors back into the building, did it? ... that was the reason mirrors didn't
work ... make sure you write that lesson down."

**How to apply:** any merge / optimisation pass touches bounds only; after it, stand at one mirror in game and check the reflection.
Playbook doc 02 (Mirrors + collision merge). Related: [[reference-mlo-playbook]], [[tower-city-mlo]].

## fivem-scenario-override-crash

Cloud 9 MLO, 2026-10-11. Goal: no ambient peds in the club (except bartender), no cars parking on the rebuilt lot.

- CRASHED (GTA5_b3258.exe+C5E707, 11 s after the manifest loaded): eclipse.ymt re-saved through CodeWalker's
  scenario model after deleting points (TequiBuild scnedit).
- WORKS: TequiBuild `scnpatch` - byte-patch Rockstar's own eclipse.ymt in place (per listed point: uAvailableInMpSp=1,
  NoSpawn flag, z -150 m; xy untouched so the 2D accel grid and all indices stay valid), re-wrap with the original
  resource header. Loaded with stream/eclipse.ymt + sp_manifest.ymt (PSO, region renamed compcache:/cloud9_lot/eclipse)
  + `data_file 'SCENARIO_POINTS_OVERRIDE_PSO_FILE' 'sp_manifest.ymt'`. Flags alone did NOT stop a parked car; the z
  sink did. Proof it is live: DoesScenarioExistInArea false at patched points, true at the bartender (/peds census).
- Streaming eclipse.ymt without the manifest has no effect.

**Why:** the first attempt mixed doc + forum methods and shipped untested; the client log showed which stage died.
**How to apply:** read the CitizenFX log before guessing; edit vanilla meta in place when only fields change. Caveat for
servers: only ONE resource can override sp_manifest, and the manifest is tied to the game build it was taken from (3258).
Related: [[cloud9-mlo-project]], [[gta-hide-vanilla-lods]]

## fivem-two-clients-one-pc

Worked 2026-10-11 on the MLO Workshop test server ([[cloud9-mlo-project]]):
- server.cfg `sv_lan 1` (else the duplicate account is dropped). In LAN mode players.json shows NO identifiers for
  either player, so licence-based frameworks (Qbox) cannot tell them apart - unsolved.
- Client 1: normal Connect-Localhost.ps1. Client 2: shortcut `FiveM.exe -cl2 +connect 127.0.0.1:30120` opened via
  explorer.exe (shortcut saved as server\Connect Localhost cl2.lnk). Second process is FiveM_cl2_b3258_GTAProcess.
- Traps: `-cl2 fivem://connect/...` fails ("should be launched directly from the shell", no master process) and took
  client 1 down; first -cl2 run pops a "select GTA5.exe" dialog (own setting PathCL2 in CitizenFX.ini, now saved).
- Antonio watches the screen: long silent waits look like a hang and he interrupts. Launch with a quick command, then
  watch with a background loop and say what is happening.

## feedback-mlo-stairs

Stairs in any MLO must match Rockstar's own stairs exactly.

**Rockstar's numbers** (measured 2026-10-19 from v_64_back_stairs + its collision in v_rockclub.ybn):
- Every riser 0.20 m, every going 0.27 m.
- The visible treads have NO collision.
- Collision is ONE smooth ramp along the nosing line (slope 0.20/0.27).
- The ramp starts one going in front of the bottom riser, at the lower floor.
- It meets the upper floor exactly at the top riser.
- N risers = N-1 treads; the ramp is N goings long.

**Why:**
- Antonio walked them and said they felt off and must match regular GTA stairs exactly.
- Mine had two faults:
  - The ramp was squeezed over N-1 goings, which made it steeper than the steps.
  - One flight had 0.196 m risers, because its floor-to-floor wasn't a multiple of 0.20.
- Stepped box collision makes peds hop.

**How to apply:**
- Always build stairs with `tc_kit.stair()` / `stair_plan()` (Tower City workspace, work/tc_kit.py). Antonio asked for a reusable stair tool like the door tool.
- `stair_plan()` refuses a floor-to-floor that isn't a multiple of 0.20. Fix the levels, never the risers. Example: Tower City P2 moved to 18.4.
- Lay out the shaft from the tool's result (`top` / `foot` / `run`) before modelling walls.
- Verify in game with a walk that logs vertical jerk and ragdoll/climb/jump states, in both directions. On 2026-10-19 all flights showed jerk ≤0.06 m per 50 ms and none of those states.

Related: [[feedback-mlo-seating]], [[cloud9-mlo-project]], [[tower-city-mlo]].

## feedback-mlo-seating

Antonio actually uses the seating (peds and his player sit), so every chair/sofa in any MLO must be built and verified for sitting — apply to all future rooms, not just the hideout.

- Heights: sofa 0.42–0.45 m, chair 0.45–0.50 m, desk 0.74–0.80 m. Seat + back collision boxes, 0.3 m clear around.
- Sit point ≈0.20–0.25 m in front of the backrest, z = seat surface (cushion centre perches peds on the edge, feet into tables).
- 0.38–0.45 m seat-front to coffee table is fine once the point is right. Little clipping is OK, a lot is not.
- Working scenarios on custom props: PROP_HUMAN_SEAT_ARMCHAIR, PROP_HUMAN_SEAT_CHAIR. COMPUTER/BENCH/CHAIR_UPRIGHT/MP_PLAYER don't play without Rockstar props.
- Verify with tll_capture `/sit/...` photos and hand over world sit coordinates. Full notes in the workspace MLO-Building-Guide.md ([[cloud9-mlo-project]]).

**Why:** he plans to use the chairs and couches in RP; looks alone aren't acceptance.
**How to apply:** for every new seat, design to these numbers, then sit-test in game before showing comparisons.

## feedback-mlo-native-doors

Doors in MLOs must be real game doors with real collision that moves with them: no scripts, no spawned panels,
no push-back hacks. Antonio's servers use their own lock systems (Qbox / ox_doorlock style), which register doors by
model + coords through the game door system; a scripted door breaks that.

**Why:** said explicitly 2026-10-10 after I built a script-slid panel ("Do not use any script at all").
**How to apply:** door = custom ydr (skeleton + embedded bound composite, origin per type: hinge for swing, bottom corner
for sliding) placed as an MLO entity; archetype flags Dynamic (1<<17) + Enable Door Physics (1<<26) = 67239936 and
specialAttribute 7 normal / 8 sliding / 5 garage (FiveM docs part-8; template prop_facgate_07b for sliding).
CRITICAL: set the archetype's physicsDictionary to the model's own name (e.g. tll19_secret_door) - with it empty the
embedded bound never loads: no collision, door system ignores ratios, peds walk through (proven in game 2026-10-10).
Same for any custom prop meant to use embedded collision. Archetype flags as Rockstar doors: 604110848.
Sliding doors travel toward model +X (origin side): put the origin at the corner the door slides toward.
Do not ship doortuning.ymt (needs replace_level_meta gta5 - conflicts with other resources); default tuning applies.
Hollow static collision where a sliding door's pocket is. Auto-open on approach is expected unless a lock system locks it.
Related: [[cloud9-mlo-project]], [[mlo-archetype-bounds]]

## feedback-mlo-data-file

Every MLO I build must include `mlo-data/<name>-coords.json` + README inside the resource (listed in fxmanifest `files`), regenerated whenever furniture moves. Must contain the exact street entrance door (model, position, heading, stand-outside/inside points; verify by photographing from the street), interior doors, floor heights, zones, every tested sit point (z = seat surface, heading, working scenario), and interaction points (racks, terminals, laptops). Use `GetInteriorAtCoords`, never a hard-coded interior id.

**Why:** Antonio builds seed/sit scripts with other AI tools and has always hated that MLOs don't publish their entrance coordinates.
**How to apply:** add new seats/interactions to the generator as each room is built ([[cloud9-mlo-project]], [[feedback-mlo-seating]]). Cloud 9 generator: work/v14_mlo_data.py.

## feedback-real-props-not-kit

Antonio (2026-10-22, Tower City crown floors): "you were supposed to look at how the other ones are built and use a lot of
that accessories and money and miscellaneous things ... there's no personality. It feels AI generated. Even your tables
don't make sense ... a solid block. You should be utilizing real props from GTA 5."

**Why:** box-built furniture (slab beds, block tables with no legroom, bare "sofa" slabs) reads as placeholder; the
vanilla interiors (Diamond penthouse, Agency office, casino, high-life apartments) get their character from dense,
specific props: cash piles, bottles, bags, art, magazines, remotes, food.

**How to apply:** every room of every MLO: furniture = real props (apa_mp_h_* / ex_mp_h_* apartment & executive sets,
v_corp_* / v_res_* / v_club_*, ch_prop_ch_* casino, sf_prop_sf_* agency, prop_* vanilla), plus cash (ex_cash_pile_*,
bkr_prop_bkr_cashpile_*, bkr_prop_moneypack_*), bar stock (spiritsrow / winerow / prop_glass_stack_*), and clutter.
Kit geometry only for things with no vanilla prop (pools, showers, signs, pendants). Catalogue of 8 299 props with sizes:
`TowerCity/survey/prop_catalogue.json` (built by survey/prop_catalogue.ps1); chosen props must be surveyed into
arch_ytyp.json via find_arch_ytyp.ps1 before a build. Prop convention: front = -y; heading 0/90/180/270 puts the back
against the N/W/S/E wall. Check footprints against room rects, doorways and each other before building. Related:
[[tower-city-mlo]], [[feedback-no-patchwork]], [[feedback-mlo-seating]].

## feedback-self-qa-gaps-seams

Before any MLO / building change goes to Antonio, I hunt the defects he keeps finding, instead of waiting for him to point them out:
- light gaps: corners, wall junctions, where walls were cut/extended (run wow2easy_move/tools/gap_check.sh - rays from inside every
  room, one-sided faces like the game; plus a point-by-point scan of every outer wall);
- seams where old meets new: ceiling/floor joins over removed walls, strips that a cut took out of a floor;
- material/colour mismatches where my added surface meets the original (same texture at a different UV scale/vertex colour);
- things exposed by moves (ground under a moved prop, a sign cut by a new window, furniture blocking a door);
- leftover / dangling pieces (wires ending in air, poles with nothing on them, transformer poles that fed a removed building,
  short re-hung spans sagging to the ground, lamps/LOD lights glowing over removed buildings at night);
- ground: leftover slabs/gravel/concrete under porches and at thresholds, AND their collision (drawable faces removed != collision);
- openings: every gate/door walked both ways with no lock scripts (doors seated on high ground, header above the door top);
- the client's world stays as it is - never clear his yard/props to make my thing fit; move my thing.
Tools: wow2easy_move/tools/gap_check.sh (light gaps), site_audit.sh (openings / ground material / sag), wires.py WIRES_SAG.

**Why:** 2026-10-23, round 6 of the junkyard garage: "I'm checking corners and looking for gaps in walls and gaps in seams where
we've added things ... wire that into our checks ... learn from what I'm telling you so I don't have to give as many prompts."
He also wants each of his points played back in my own words first ("explanations of what I'm telling you, so I can confirm").

**How to apply:** after each build: gap check + an in-game seam walk (corner shots at night, floor/ceiling at every edit line),
fix what turns up, THEN send shots. Play back his list before building; ask only where it is genuinely his call. Related:
[[feedback-room-by-room-signoff]], [[feedback-no-patchwork]], [[reference-mlo-playbook]].

Also (2026-10-23): ship every map with NO locks - doors and gates are plain native doors that push / slide open; the buyer runs
their own lock system. Never register doors with a lock script or write lock config for a delivery.

## feedback-probes-prove-they-ran

Never report "0 problems" from a probe unless it demonstrably ran: every rig call that gets no answer must raise, and every new
check is first run on a defect known to exist (it must flag it) before its clean results mean anything. On this PC, Python's
subprocess `bash` is WSL's (no distro) - use `C:\Program Files\Git\bin\bash.exe`.

**Why:** 2026-10-23 the visible-surface probe reported 0 issues for Tower City and the Graveyard garage, but every call had
silently failed; Antonio knew of a fall-through hole at the garage's north porch door and caught it.

**How to apply:** fail loudly, test the test on a known defect, then run it. Related: [[feedback-self-qa-gaps-seams]],
[[reference-mlo-playbook]].

## feedback-reference-side-by-side

When building anything to match Antonio's reference photos, every stage ends with side-by-side images (our render from the same angle and scale as each matching photo), a self-listed set of differences, fixes, and only then the next stage; the side-by-sides are sent to him.

**Why:** 2026-10-15, Cloud Nine Cruiser van: the background builder reached stage 3 fast, but the high top was too tall and boxy, windows too low, rear overhang about 0.25 m too long. Its checks only tested my spec estimates (2.54 m height), not his photos. He asked: "why didn't we pass on instructions for the builder to do side-by-side comparison of my image as he builds?" Same expectation as the MLO work ([[feedback-room-by-room-signoff]]).

Side-by-sides alone weren't enough: by 03j he was still saying "not right" on the rear and side. From then on, the builder lines up a camera to each photo in Blender and checks with an overlay (the photo at 50% over the render, plus an edge difference). Every outline has to sit on the photo's outline.

**How to apply:** put the side-by-side rule in every builder / subagent brief and plan from the start; photo measurements win over spec numbers; when reviewing renders myself, compare against the photo views (side, rear, front 3/4, interior) before forwarding. Related: [[cloud9-mlo-project]].

## feedback-room-by-room-signoff

Standing order for the Cloud 9 MLO ([[cloud9-mlo-project]]): finish the current area all the way through (no half-done hand-backs), then deliver in-game vs design-photo side-by-sides and stop. Only start the next area after Antonio explicitly says it's good / moves me on. Order agreed 2026-10-10: hacker lounge (Photo 3) → Cloud 9 signage → main lounge (Photo 1) → office (Photo 2).

**Why:** he wants to judge each room himself against his reference photos and expects them copied exactly, not approximated.
**How to apply:** within an area, push through every gap autonomously ([[feedback-fewer-questions]]); at the end, send comparisons + a short list of what still differs, then wait.

## feedback-videos-not-pictures

Antonio (2026-10-22): "when everything is done, I prefer a fly-through video and maybe a quick little video of you swimming in
the water. I don't want pictures."

**Why:** he reviews by walking through the space himself; stills hide how rooms connect and how things behave.

**How to apply:** screenshots are fine for my own checking (and for option comparisons he explicitly asks to see), but the final
hand-off of a build is a fly-through video of every changed room, plus short clips of interactions (swimming, doors, lifts),
compressed under 30 MB for his phone. Related: [[feedback-test-on-screen]], [[reference-mlo-playbook]].

## feedback-cinematic-flythrough

Hand-off fly-throughs must be smooth and cinematic, paced by section: the yard/wall perimeter FAST, gates and garage doors SLOW
so they can be watched opening, the building's perimeter MODERATE, interiors steady. He likes the camera turns ("camera flips")
- keep sweeping/orbiting moves, eased in and out, no jerky corners.

**Why:** 2026-10-23, round 6: "the video wasn't very smooth ... perimeter of the gate can be kind of fast ... watching the gate
open and the garage door open can be slow ... building moderate ... I do like your camera flips ... make it cinematic."

**How to apply:** per-segment speeds with eased (smoothstep/spline) camera paths and look-at targets, the doors/gates actually
opening on camera (walk a ped through, no lock scripts), never a camera through a closed door or a prop. Related:
[[feedback-videos-not-pictures]].

## feedback-no-patchwork

Never patchwork. If a part has to be redone (a light, a mesh, a function, a page), remove everything built for it and rebuild it clean from its source; no fixes layered on top, no filler pieces covering mistakes. Only patch when Antonio explicitly says so. Pass this rule to every subagent/builder.

**Why:** 2026-10-15, Cloud Nine Cruiser van: repeated patch passes on the rear (lamps, corner filler, cap) left doubled tail lamps sticking out of the body, dark triangles and leftover geometry. He said: "Nothing should ever be patchwork, ever. That's in any project we do moving forward. Commit that to Claude MD or wherever, everywhere."

**How to apply:** written into ~/.claude/CLAUDE.md and C:\Users\anton\CLAUDE.md as well; include it in every builder brief and plan; when a fix touches previous work, delete that work first, then rebuild. Related: [[feedback-reference-side-by-side]].

## envi-restaurants-findings

On Oct 19 2026, envi-restaurants was scanned on the C9Test rig with the local tool c9_animscan, plus a check of envi's open files.

**Grill (verified in game, two passes, client 2 watching):**
- No animation and no hand prop.
- It is menu-driven under a top-down scripted camera, and the cook is hidden locally.
- Flow: Use Grill → Slot N → category → recipe → "click to remove".
- The patty prop swaps model in place at 0/12/30/48/60 s of a 60 s cook: raw → rare → cooked → overcooked → burnt.
- Quality goes into the item metadata. Each cook adds station dirt.

**Other stations (from envi's README / open config, NOT scanned in game):**
- Cutting board: knife in the left hand, ingredient in the right, progress bar, chopped pieces appear.
- Microwave: guess the time, rotating plate.
- Oven: tray props.
- Sink: hand washing with mp_arresting a_uncuff.
- Cleaning anims: timetable@floyd@clean_kitchen, lamar tagging spray, coc_packing.
- Eating and drinking anims come from the config.

**Custom animation files:** the only one is envi-cooking-props/stream/model@water.ycd.

**Why:** Antonio asked whether C9 DJ is "ahead of the curve". It is on animation: 1.8.0 Mech.STEPS gives every step a GTA animation and a tool. He stopped in-game testing here and wants C9 DJ's station UX made as simple and nice as envi's menus.

**How to apply:**
- Don't chase envi "flip animations": they don't exist.
- Copy envi's simplicity (slot menu, category → recipe, visible stage props, click to take off) and keep our animations.
- Test restaurant `envitest` (job pizzathis) is on the rig at the Legion Square plaza; see C:\C9Test\plan\venues-restore.txt.

Related: [[c9-local-test-rig]], [[venues-160-test-progress]].

**Rebuild status (2026-10-19):**
- Design: `scripts/c9_dj/docs/STATION-MENUS.md`. Takeover brief: `STATION-MENUS-HANDOFF.md`. Both are on cloud9 branch `claude/c9dj-station-menus` (7f52b756); the worktree is C:\C9Test\cloud9-menus.
- The design is NOT yet approved by Antonio, and no code has changed.
- Push it through C:\C9Test\cloud9-notes (the test copy's push URL is disabled).

## exterior-vertex-colours (Justice Center phase 2, 2026-10-28)

Exterior vertex colours must copy Rockstar's, never 1.0. In his exterior models colour 0 is R = natural ambient, **G = artificial
ambient** (night light "from inside"), B = a third term. Measured (Sollumz import, `color_srgb`, model means): sc1_19_courts
0.467 / 0.054 / 0.222, sc1_19_sheriff 0.581 / 0.132 / 0.368, hw1_26_build01 0.484 / 0.015 / 0.485 - G is about 0.05 on walls.
With 1.0 (tc_kit's exterior default) every wall glowed evenly at 23:00 while the vanilla neighbours went dark.

**How to apply:** write his values (or his model's per-vertex colours) with `color_srgb` on every exterior and LOD model; only
night-light (emissive) models keep 1.0. Check at 23:00 next to vanilla buildings. Details: docs/13 "Night: vertex colours".

## interior-rooms-area-2 (Justice Center phase 3 courts tower, 2026-10-29)

- **Door leaf heading:** `v_ilev_ph_gendoor005` / `v_ilev_ph_cellgate` leaves run along the model's **-x** from the hinge (glass
  `v_ilev_ph_door01` along +x). Put the hinge at the opening's far end and point the heading's +x along the wall, so the leaf lies back
  across the opening. The first build had every leaf turned 180 degrees, into the wall beside its opening: all doors-both-ways walks
  failed. Now a unit test checks it: each leaf's far end (hinge + 1.30 m) must lie inside its opening.
- **Walking lanes through doors:** a 0.7 m lane through the middle of each leaf, 1.5 m either side, must miss every fitting (pew
  ends, bars, benches). A 4-seat pew block had its end 0.13 m from a door leaf's lane and the walker stuck on it. This is a plan-time
  test now: prove it on the old pew end, then pass.
- **Door probe geometry:** the probe's start and end points must be inside the rooms. The corridor beside the holding cells is 1.3 m,
  so a 1.5 m stand point was inside the wall and the walker never moved ("past_line -1.87"). Use a depth that fits the narrower side.
  The pass mark is depth minus the arrival radius (0.6 m), not a fixed 1.0.
- **Preview renders of windowless rooms:** a scene saved by the build has no Blender lights (game lights are not Blender lights), so
  inner rooms render black apart from the emissive lamp panels. The renderer adds area lights on a 4 m grid under each room region's
  ceiling (from the layout's zones). This is preview only; nothing changes in the build.
- **Saved-scene renders:** Sollumz could not re-import the built ydr (sign texture mips). The build now saves its own scene
  (`out/jc3_scene.blend`) and the renderer opens it. Rebuilding wipes `out/`, so never rebuild while a render is reading it.
- **Room walls = linings by region:** each room's lining comes from its own region: 0.1 against another room (back-to-back 0.2
  partitions), 0.2 on outer walls, thicker in the lobby. The footprint gate insets each region only on its boundary sides, per level.
- **Archetype names lower case (BIG):** the meta compiler hashes archetype and asset names exactly as written. The game hashes the
  .ydr file name lower case. Rooms named `jc_courts_crtA` never matched `jc_courts_crta.ydr`: every L3 / L5 room was unregistered
  (`IsModelInCdimage` false) and drew as a white void showing the outside world, while all offline gates passed. Collision, the
  room probe, door walks and sit tests all passed too, because they do not need the drawable. Rules:
  - Lower-case every drawable / archetype name at the source; jc3_meta now asserts it (proven on a planted name).
  - The rig `models` probe stands in the MLO (its ytyp loads only near it) and requires `IsModelInCdimage` for every room drawable,
    with a planted unstreamed name that must read false.
  - Look at the rooms in game (first-person shots per room) before trusting walk and sit passes.
- **Assemble must ship every room:** an assemble line written for the first room (`cp ... jc_courts_galleria.ydr`) silently left the
  later rooms out. The stream gate now checks that every room drawable the ytyp places is in `stream/` (with a plant). A gate inside
  `a && b` under `set -e` does NOT stop the script: use `gate || { echo ...; exit 1; }`.
- **Elevator leaf `v_ilev_finelevdoor01`:** the leaf runs +x from its origin (bounds x -0.15 .. 1.45) and opens by sliding along its
  -x. Put the origin at the opening's edge with the leaf lying across the opening (tc_kit.lift_bank: left car c + 0.65 heading 180,
  right car c - 0.65 heading 0). Turned the other way, the leaf rests in the wall and slides ACROSS the doorway as a ped walks up,
  so the lift can never be entered. The on-screen lift probe (`jc3_probe.py lifts`) caught it: walk in through the landing door,
  press E as a real key into the game window (`C9Test/key.ps1 -Vk 69 -Scan 18`), click the floor row in ox_lib (`oxclick.sh`),
  check the arrival floor. Control: E pressed outside a cab must open no menu.
- **Lift landings:** size the landing in front of every lift door first (>= 1.5 m deep, door wide) and check it in a unit test. The
  holding cells' wall once stood 0.3 m off the secure lift door, and no geometry gate noticed.
- **Fly-through look-ahead:** a camera that looks 6 m ahead along its path tips down onto the end point as it arrives. jc3_fly.sh now
  extrapolates the look target along the last leg. A still scripted camera inside an MLO shows the outside world for about 5 s before
  the interior takes it: trim the head of the first segment (jc3_fly_area2.sh). End each segment clear of walls and furniture.

## jail-area-4 (Justice Center phase 3, Jail I, MLO jc_jail, 2026-10-29)

- **Mission Row's block wall, measured** (`v_20_policedlc_shell`, shader xj_v_breeze03): the texture tiles every **4.05 m** and its
  dark wainscot band (bottom ~31 % of the texture) sits at the floor: DX v = -0.2471 z + c, i.e. Blender v = 0.2471 (z - floor) + 0.032.
  Anchor each wall face's v to its own floor. A wall taller than ~4 m bands TWICE (the second band ~4 m up reads as a stripe): use
  his concrete (xj_v_conc_wall) for the 6 m sally port and the stair shafts, and split a two-tier cell block's linings per tier so each
  tier gets its own wainscot. Other MR scales: speckled floor 1.71 m per UV, ceiling tile 0.85 m, concrete ~3.3 m. Colour0 medians:
  walls (0, 0.60, 0), floors (0, 0.65, 0), ceilings (0, 0.68, 0). Measure with a 20-line parser over the shell's CodeWalker XML.
- **A window between two rooms of one MLO: each room draws only its own half of the frame.** The vision windows in the holding cells'
  wall had the whole steel frame in the cell room; from booking, the frame's faces in FRONT of the portal plane belong to the other
  room's drawable and are not this room's to draw - the portal-aware gap check reported 81 rays through the frame edges. Split frame
  boxes at the portal plane (booking half / cell half); the one glass pane can sit on the plane.
- **Interior ground check (drawn vs walked), rules that made it trustworthy:** cast from just under the room's ceiling (a ray started
  at floor + 2 m began UNDER a glass screen's collision top and under stair ramps: false mismatches); skip grid points inside a solid
  (wall boxes); a drawn top more than 2.2 m over the collision is a fitting you walk under; stairs may differ by one riser. Plant: a
  1 x 1 m patch of floor collision removed must be found.
- **Wall lights in a stairwell go over the landings (landing + 2.4 m), never over a flight:** a wall lamp at a fixed height over a
  descending flight was 1.8 m above its treads (found by the ground check as a drawn face 1.8-2.0 m over the ramp).
- **Sally port drive gate:** a pure plan test (door width / height, ceiling, the tail clear of the doorway so the roll-up closes,
  platform / ramp outside the car's swept footprint, proven on a planted 4.6 m truck) + a built-geometry test: each vehicle's swept
  AABB (+0.3 m each side, floor + 0.15 to roof + 0.2, street to its stop) against every built triangle - ours drawn + collision and the
  exterior's - with a separating-axis triangle / box test (a vertex-in-box test misses big wall triangles). Plant: a pillar in the bay.
- **A secure route across a public galleria:** any ground-level walled corridor between two buildings that sit either side of an
  L-shaped hall cuts the hall in two unless it hugs the hall's outer band. Antonio chose a tunnel (B1, 6 m under L1 = the same 30-riser
  stair as L1 -> L2, top 2 m under every slab / hull bottom). Before digging under a cleared lot, scan the game for collision VERTICES
  and entities inside the tunnel's world box (`tools/justice/p4/below_scan.ps1`), then prove it with rays on the rig.
- **A lift stop in another MLO: no MLO-to-MLO doorway.** The courts tower's secure lift (jc_courts) gets a B1 stop drawn by jc_jail at
  exactly the same cab position (cab, front wall, `v_ilev_finelevdoor01` at c + 0.65, heading 180, as tc_kit.lift_bank's left car);
  the lift script fades between identical cabs, so the hand-over between the two interiors is the fade.
- **Build into a staging folder and swap**: another agent's assemble copies our out/ at any time. Build to out_next, run every gate there,
  then mv. A hold flag must have CONTENT: the build's own "delete 0-byte files" sweep (the hook-junk rule) deleted an empty flag file and
  the swap went ahead.
- **Filming aid for fly-throughs through native doors:** add the doors to the client's DoorSystem under hashes of your own, open by
  ratio, hold open; remove them afterwards (`jj_doorctl.py open|close`) - never shipped, never a lock.
- **Prove the rig runs the newest build before any test (Antonio, 2026-10-29).** He saw no steel tables in game: the rig still ran an
  older jc_jail while the newest sat in work/jail/out (another agent owns assemble / deploy). `jj_deploy_check.py` hashes every
  jc_jail_* / jc_jail.* file in the LIVE resource's stream against the build's output (missing, stale, extra), proven on a planted stale
  file; then a 13:00 shot of a room the change shows in (the dayroom's tables). Run it at the start of every rig session; a mismatch
  means no test. Name filters matter: `jc_jail*` also matched phase 2's `jc_jail1` / `jc_jail2` shells.
- **Deploy check (Antonio 2026-10-29: the rig ran an old Jail I build):** after every deploy, each MLO's live stream files must
  hash-match its build outputs (`tools/justice/deploy_check.py <live dir> courts jail`, proven first on a planted one-byte change).
  It is fatal at the end of assemble's deploy. When one MLO's owner needs its newest build live while another MLO is mid-build, use a
  single-MLO redeploy into the last gated deploy (`tools/justice/deploy_mlo.sh jail`): swap only that MLO's files, re-merge the one
  `_manifest.ymf`, run its stream gate and the deploy check. Never assemble half-built outputs to get one MLO out.
- **Windows Python + bash paths:** pass `cygpath -w` paths to py -3. A `/c/...` path is read as `C:\c\...`, and a check that cannot
  find its files must fail, never pass.
- **A roll-up in an outer-wall opening as a plain map entity needs Rockstar's MAP DOOR flags (1572864)**, not the plain entity default
  (32) a generic ymap writer puts on everything: with 32 the jail's sally-port roll-up stood as a wall and three test cars stopped
  nose-on against it (the drive test's collision log + video). Tower City's parking roll-ups were written with 1572864 explicitly.
- **Driving a test vehicle on a server with a keys resource:** keyless cars won't start (c9_vehiclekeys holds the engine off): spawn it
  with the engine on, give the player the key on the server (`exports.c9_vehiclekeys:GiveKeysByPlate(src, plate, true)`), then drive
  with short `TaskVehicleTempAction` pulses (23 gas, 22 reverse, 1 brake) along a straight line. `TaskVehicleDriveToCoord` re-routes
  over the street's road nodes and left the bay; `SetControlNormal` did nothing in the harness thread.
- **Rig tests are run by main, not by agents (Antonio, 2026-10-29).** An agent hands over one unattended runner per area
  (`tools/justice/p4/jj_rig_tests.sh <test>`: deploy check first, each test ends with one `JJ_TEST <name> PASS|FAIL` line).

## tower-city-night-glow (Tower City, 2026-10-29)

The Justice Center's 23:00 glow (exterior-vertex-colours above) was in Tower City too, because both come from the same kit. At 23:00
the tower and mall walls were evenly lit pink. From 1 km the tower was a solid orange block over a dark city. Offline it was the
same: every non-emissive face of tc_tower_ext / tc_mall_ext / tc_garage_ext / tc_ug_ext was Colour0 255/255/255. Interiors were
0/124/0 (the workshop kit's `(0, .2, 0)` through `.color`), emissive faces too.

**Measure the neighbours, not a far model.** The downtown blocks round the site (dt1_05_build1_h, dt1_06_build1_1 / build2_1,
dt1_07_building2, dt1_09_building_01, dt1_10_build1: 134k vertices) give Colour0 by surface: up 174/7/0, wall 132/30/0,
down (soffits) 84/12/0. G stays under about 45 on walls. B is 0 on two thirds of them.

**The fix lives in the kit, not on top of it.** tc_kit.export_all now writes `VCOL_EXT` per face normal (up / wall / down) on every
exterior model. `init(vcol={room: 'glazed' | 'enclosed'})` writes `VCOL_INT` per room: glazed 153/107/255 floor, 115/115/255
wall, 102/115/255 ceiling; enclosed 0/158/0, 0/153/0, 0/163/0. Every room must be classed or init asserts. Emissive-shader faces
get 1.0. All of it is written with `color_srgb`. Builds that pass no `vcol` (Justice Center p3, which writes its own colours in a
`new_drawable` wrapper) keep their interiors as they were. JC p2 overwrites the exterior colours in its own POST_EXT pass.

**Gate on the built files:** `tools/towercity/vcol_check.py` turns the stream into CodeWalker XML (`ydr_xml_dir.ps1`; shader names
come back as joaat hashes: emissive.sps = hash_9D183303, emissivenight.sps = hash_557DB6E4). It fails on:
- any non-emissive vertex with G >= 250;
- an interior colour that is not a VCOL_INT class;
- an emissive vertex below 255.
It runs in build_east / build_west / build_l0 after ground_check, before deploy. It was proven three ways: on the old build
(fail: 4 exteriors + every room), on one planted 255 vertex in the new tc_tower_ext (fail: 1 vertex), and on the clean build
(pass, 786,831 vertices). A half rebuild (west only) fails it on the east lot's old files, as it should.

**The rebuild changes colours only:** 81 of 84 drawables have identical positions / normals / UVs / indices, and the other 3 have the same
vertices to 1 cm. Our ytyps and ymaps are byte-identical, so the archetype bounds are unchanged.

**Rig shots (C9Test):** `tc_glow_shots.sh <tag> <hour> [ext|far|int]` takes the 6 standard exterior views, 500 m / 1 km / 500 m north,
and the mall court / tower lobby / casino, with the clock held. `tc_glow_flyby.sh <out.mp4> [hour] [secs]` is an eased
(smoothstep) night orbit round both lots.
- **Fly-through paths are checked offline before anyone records them** (`tools/justice/p4/jj_flycheck.py`): sample the camera's own
  Catmull-Rom spline every 0.2 m and measure to every built triangle - >= 0.9 m from any face, 0.45 m only within 1.2 m of a doorway;
  no hold > 3 s. The first jail paths hugged block walls for 25 s and came within 2 cm of a counter. Keep the camera >= 1.5 m above
  stair treads (perpendicular distance on a 36 deg flight is only 0.8 x the vertical), add a waypoint at the top of each flight, and give
  doorway legs two aligned points either side (the spline overshoots into the jamb otherwise). Record exactly the path's time
  (sum of len / speed): a padded duration left a 25 s static ending.
- **Recordings stopped from Git bash must flush continuously:** ffmpeg cannot be told to quit (its stdin is not a console); a hard-killed
  x264 / matroska recording "ended prematurely" or wrote nothing. Use `-tune zerolatency -flush_packets 1 -movflags
  +frag_keyframe+empty_moov` with a keyframe a second, remux to a plain mp4 and check its duration with ffprobe (proven on a testsrc
  recording killed at 6 s: 6.0 s valid).
- **Walk probe time limits scale with the leg** (6 s + 1.5 x length / 1.1 m/s): a flat 20 s failed a 36 m tunnel leg the walker was still
  walking. Prove the walk check on a planted leg into a wall (it must not arrive).
- **Sit-sheet cameras are picked, not fixed:** "2 m in front of the sitter" put the camera inside a counter, and for a chair facing a
  wall outside the building. Try spots round the sitter and take the first that is in the seat's room, outside every fitting, >= 0.9 m
  from other sitters and with a line of sight over the fittings (a booth's chairs: from behind, through its glass).
- **Filming door opener: close in a trap** - a fly that failed before its close left the roll-up open in the next pair shots; the close
  drives every door shut, reads each ratio back and only then removes them; the pair shots run it first.
- **DoorSystemGetOpenRatio reports the system's target, not the leaf:** after a "close", 50 of 51 doors read 1.0. Check doors
  PHYSICALLY: the door object at its spot, heading within 3 deg and position within 0.15 m of its placement. Reset = drive shut (ratio 0,
  locked), take every door out of the door system (the map default applies), then the physical check.
- **A walk-check plant must be unreachable by ANY path:** a leg into the property room's wall "arrived" - its door was standing open (the
  filming door opener had failed to close). Plant a target inside the building's solid hull, and count "arrived" only with the root ~1 m
  over the target floor (never on another level).
- Lua sent to the rig is compiled offline first (`jj_luacheck.py`, lupa's Lua runtime, proven on a planted syntax error).
- Compiling is not enough: EXECUTE it offline (`tools/justice/p4/jj_luasim.py`). 2026-10-30 a drive self-test died on the rig in
  `ValueError: could not convert string to float: '%.2f'` - a Python string holding `"%%.2f"` was never %-formatted, so Lua got a literal
  `%%` and returned the template. A dry run with stubbed results could not see it. The fix: run every chunk in lupa against a small mock
  of the natives (vectors with arithmetic, a game timer that advances, entities that remember position AND heading - without heading the
  mock spawn "failed" and the buggy chunk was never reached, a false pass), drive the real probe functions with `lua` routed there, and
  flag any result that still holds `%d/%f/%s`. Plus a static AST check: `%%` in a string literal that is not the left side of a `%`.
  Both proven on plants, and the unfixed probe must FAIL the sim before the fix counts.
- Test cars on a server with a keys script that blocks auto-start (c9_vehiclekeys `disableAutoStart`): a raw `SetVehicleEngineOn`
  reads "running" but the script switches it off every frame while a player is in the driver's seat, so gas moves the car 0.14 m (rig
  2026-10-30). Start the engine through the script (`exports.c9_vehiclekeys:ToggleEngine()` after its `CanDrive` is true) and check
  the engine still runs 1.5 s later and fuel > 0 (ox_fuel state bag) before calling the drive a test. The offline sim mocks that guard,
  and the pre-fix probe fails there at 0.0 m, as on the rig. Also: the sim must keep ONE Lua state across a probe's chunks (globals and
  cars persist on the rig); a fresh state per chunk hid the car between chunks.
- Seating the test driver is a step with its own checks, not one warp: stand the ped out of any vehicle and not ragdolled first, wait
  until the new car is networked and owned (request control), then warp with retries (3 warps, then SetPedIntoVehicle) until
  GetPedInVehicleSeat(v,-1) is the player; on failure report the seat occupant, ped state, door lock (rig 2026-10-30: the warp into the
  plant car straight after the self-test did not take). The sim runs the plant in the same Lua state right after the self-test and
  mocks a car that takes a ped only 1.5 s after it is created; the single-warp probe fails there with the rig's message. Mock tables
  must be declared before the first mock function that uses them, or Lua reads a nil global (here: the stub function).
- One driving method for every drive probe (rig 2026-10-30): TaskVehicleTempAction gas (23) / reverse (22) / brake (1) in 300 ms
  slices re-issued back to back moved the car 27 m; the same actions in 200 ms slices left it standing (-0.01 m). The self-test, the
  plant and the drive now share one Lua helper (DRV in jj_probe.py: slice + heading hold on the line, speed capped with
  SetEntityMaxSpeed), so the self-test proves the exact method the test uses. The sim moves its car only on that method (a 200 ms slice
  is planted and must not move it); the pre-fix probe fails there with the rig's "never moved". Lua that is %-formatted twice must
  not hold a Lua % operator: use math.fmod.
- Read ox_fuel's state bag only after it has seen the driver (a server round trip): wait for Entity(v).state.fuel up to 3 s.
- Hinge side matters for walkways: a native door swings both ways, and the leaf a walker pushes open lies at 90 deg from its hinge on
  the walker's side. book_stair's hinge stood at the opening's end next to the stair, so the pushed-open leaf lay across the foot of flight 1
  and the next leg stalled (rig 2026-10-30, all doors shut; it passed earlier only because the door system held the doors open). Gate:
  tools/justice/p4/jj_swing.py - for each walk route, the doors it pushes open, the leaf on the side it went (less the 0.3 m tip),
  must clear every other leg by the walker's body; proven on the old hinge. Fix in the plan (hinge="near": hinge at the wall end,
  heading +180), never by opening doors for the walker.
- A map garage door (prop_hw1_03_gardoor_01 as a ymap door) opens by itself when the player is near. A door test must first force it
  SHUT through the door system (registered, ratio 0, locked) before reading "shut"; releasing it hands it back to the map default.
- Test-car speed: neither a SetEntityMaxSpeed cap (at 2.8 m/s a standing car never started) nor TaskVehicleTempAction gas / brake
  slices can hold a walking-pace speed - a 300 ms gas slice keeps pulling about one slice longer and a brake slice nearly stops the car
  (rig 2026-10-30: 2.5 wanted, 0.0-5.75 m/s seen). Use a per-frame governor: the target speed (tapering to the stop) ramped at
  +2 / -3 m/s2 and SET with SetVehicleForwardSpeed every frame (negative to reverse), engine on, heading hold every 250 ms, and stop
  pushing on a new impact (physics still resolves the hit). Brake slices only to park. The self-test proves the governor (2.5 held
  +-0.7 for 5 s). The sim is fitted to the rig's slice response (one-slice lag, gas 8, brake 9 m/s2) so the old slice loop fails there,
  and has the jail's west face as a wall so the plant's impact must register while the speed is being set.
- A freshly spawned test car can report a contact before it moves (rig 2026-10-30: contacts AT the spawn, horizontal normals); an
  impact counter that stops the drive on the first hit then stops it on frame one, and only the probe that ignores impacts (the
  self-test) ever moved. Contacts before the car has moved 0.5 m and within 1 s of a leg's start are spawn contacts: count them apart,
  log what the car touches (flag, normal, material, objects within 4.5 m). Spawn in open street, 2 m clear all round.
- A mock clock must tick per frame (Wait(0) = 16 ms), not per GetGameTimer call: a 50 ms tick per call made the mock time outrun a
  per-frame governor. With the frame clock the mock's ramp matched the rig's speeds slice for slice.
- Fly-throughs: never ease each leg - a smoothstep per waypoint leg stops the camera at every point (stop-start, static moments),
  and hold legs plus a recording margin leave long static ends (rig 2026-10-30 review). Build the track once (tools/justice/p4/
  jj_flypath.py): Catmull-Rom through the points, speed per POINT blended by cosine, ease only at the first / last 1.5 m, aim smoothed
  over 0.7 s, sampled every 0.4 s and played back with a Catmull-Rom in time; the clip = motion + 1 s. The check (jj_flycheck.py) reads
  the same frames: CLOSE (0.9 m, 0.45 at doors), HUG (rays both sides at camera and body height: nearer >= 1.2 m or centred in the
  middle 30 %), STATIC (< 0.25 m/s and < 5 deg/s for > 2 s); each proven on a plant. A rail under the camera narrows a stair: measure
  the space across at body height too, or the check pushes the camera into the mid wall.
- Never LOCK a door that is not physically shut: a locked door-system door freezes at its current angle, and ratio 0 cannot bring it
  home (rig 2026-10-30: 14 doors locked part-open at ~10 / 30 / 46 deg, every close and hold failed on the same 14). Unlock, ratio 0
  (forced), poll the leaves physically and drive again; nudge a leaf still open after 8 s (its heading set to the placement while
  unlocked); only when every leaf is shut LOCK (hold) or release (close), then read again. A released map door has no spring.
- Door work needs the doors streamed in: after a restart the player is far away and 0 of 51 objects are found. Stand the player in
  the building, put the focus on the doors' centre, poll until every object is found (20 s max), then clear the focus and put the
  player back. The sim mocks both (locked = frozen, objects only near the focus after 3 s); the old door control fails there exactly
  as on the rig. Mock locals must be declared before the functions that use them, or the catch-all stub answers (0 is truthy in Lua).
- Photos with a map garage door in view: release to the map default and it opens by itself near the player (the 23:00 pair shots
  showed the sally roll-up open). Hold every door LOCKED shut in the door system for the shots (jj_doorctl.py hold) and release in
  the step's exit trap.
- A door placed as a plain EXTERIOR map entity (ymap) in a building's opening renders black on its inside face at night: the MLO's
  lights do not reach an exterior entity and the night's natural ambient is ~0 (Jail I's sally roll-up at 23:00, 2026-10-30; its
  vertex colour was fine: Rockstar's prop has Colour0 136/133/129 on both faces). Put an opening's door in the MLO as an entity of the
  room it opens from (same model, coords, heading, door flags), so interior light reaches its inside face; check the inside at 23:00.
  CAUTION: a ROLL-UP moved into the MLO (flags 1572866) never opened for cars (jc-interiors, police garages: they were moved out to a
  map ymap for that). For a roll-up, first light its inner face from the interior (a light aimed at it, an emissive strip over the
  opening, a light-only portal attachment) and keep it a map entity; move it in only if that fails, then re-run the drive test in AND
  out through the door system before shipping.
- A FAIL line must carry the reason: the rig runner appends the newest log's traceback last line / `PROBE:` line when the detail is empty.
- **Count impacts, not contact, in a drive test:** HasEntityCollidedWithAnything is true every frame a car rolls on the floor (~2300 per
  run). Count a frame only when `GetCollisionNormalOfLastHitForEntity` is not the ground's (|n.z| < 0.6) and 0.6 s after the previous
  impact; prove it on an off-line drive into a wall. Read a garage door PHYSICALLY (object offset + pitch from its placement) while the
  car is near it: the sally-port roll-up (map door flags) opened for a car arriving from the street, then the cars reversing out stopped
  with their rears on its line - it had closed behind them.

## police-hq-area-3 (Justice Center phase 3, Police HQ + B1 garage in jc_courts, 2026-10-30)

- **The exterior colonnade follows the garage doors:** moving the garage doors moved the end of the east arcade (it stops at the door
  pier), so the lobby behind it suddenly did not front the whole glass run. A unit test now checks that the lobby region fronts
  every arcade glass segment (GAR_N to the link), proven on the old line.
- **One portal per glass run, not per door span:** portals cut around each door span left slits the gap check found. Put a single
  portal over the whole glass run, a little inside the glass (EG - 0.3).
- **A reveal belongs to the room it starts in:** put the portal at the plane where the next room starts (ramp foot at U_FOOT across
  the full lane), not at the middle of a reveal; a counter ledge that crosses a wall plane is split there and the lobby draws its half.
- **Cut a slab hole by bisecting on the hole lines, then delete the faces inside:** deleting faces whose centre is inside the hole
  left saw-tooth holes (ground check HOLE cells along the edge).
- **The street opening = the garage room:** a garage room wider than its door opening drew over the facade beside the door.
- **Garage bay lines as a decal shader**, not raised paint (paint coplanar with the slab flickers; raised paint was a trip edge).
- **Ramps:** build each ramp as a prism over the clear lane (inset 0.2 from the linings) so the ramp top is never coplanar with a
  lining foot; 4 m parabolic transitions at both ends, 1:7 between, checked by a unit test for the car's ground clearance.
- **Cross-drawable flicker check at 3 cm:** a driveway strip 3 cm over the slab still flickered at distance; its last 0.4 m eases to
  +3.8 cm and the cross check uses DZ 0.03 (proven on a planted strip).
- **One-way garage loop:** check the loop's lane paths never meet head-on in a plan test (IN lane, U-turn, return, OUT lane), and
  steer the drive probe by waypoints (SetEntityHeading capped per tick + SetVehicleForwardSpeed); count IMPACTS only (see the jail's
  note above), with an open-plaza and a planted-wall control.
- **Interview mirror:** Rockstar's `vw_vwint02_pent_mbt_mirror` (1.87 x 1.24, plane YZ) scaled to the window, as its own entity, with
  a mirror portal (flags 4) to limbo; the observation side is dark glass plus a room-to-room portal.
- **Gap rays explained:** `tools/justice/p3/tools_gap_why.py` names the first triangle (and its room) each leaking gap ray would hit,
  which turns a gap count into a fix list.
- **Anything that goes below the lot slab needs a hole in it - drawn AND collision** (jail secure stair, 6 m down): phase 1's slab at
  28.29 crossed the shaft as an invisible floor; the walker stood on it 2.5 risers down. An earlier "pass" of that leg was false: the
  arrival test had no z. Gate `jj_intrusion.py`: every other build's drawn + collision triangles against each room's clear volume (SAT),
  proven on a planted slab, run before every rig session. Hook: `jj_hooks.SLAB_HOLES` -> `p2_plan.SLAB_HOLES` -> `p1_slab.py`.
- **A garage door the server's lock system will run** (Antonio: "client add locks"): the game auto-opens a roll-up only for a car
  arriving from outside. The drive test opens it for the back-out leg through the door system (held open while the car is near, then
  released and removed), as a lock script would; the mlo-data marks the door `lock_config_required` with model hash and coords.
- **A slab hole's edge gets no skirt or apron:** the lot slab's collision apron (0.5 m out, 3 cm down) and the drawn skirt were
  extruded from EVERY boundary edge, so once holes were cut, the apron reached 0.5 m back into each hole. Jail I's stair still had
  51 collision triangles across it after the hole was cut. Extrude only the lot's outer edge (skip edges lying on a hole's lines).
  Found by jc-jail's `jj_intrusion.py` (every foreign triangle against every room's clear volume, proven on a plant), now a fatal gate
  in build_p1.sh. Hole numbers that belong to another agent's MLO are read lazily from its hooks file (jj_hooks -> jj_plan imports
  p2_plan: a module-level import is circular).
- **Never edit a shell script while it runs:** bash reads the file by offset as it goes; inserting lines into build_p1.sh mid-run
  gave "syntax error near unexpected token" at a line that was fine. Edit, then start a fresh run.
- **No sit tests for client builds (Antonio, 2026-10-30):** clients likely run no sit script. Seats are still built to sensible heights
  (chairs 0.45-0.50, benches / stools ~0.45, bunks 0.48), but there is no sit probe or sit sheet in the rig runs.
- **Drive tests with several cars in a row:** clear the spawn spot of vehicles (ClearAreaOfVehicles), require the car on the line and
  heading before it moves (abort "nothing was tested" otherwise), delete it for certain (mission entity + DeleteVehicle + check) - a
  leftover car from the previous run pushed the next one 8 m off the line and the third 100 m away. A garage door the client's lock
  system runs is opened through the door system for BOTH legs in the test: the game's own auto-open fired for the first car only.
- **Drive test pieces, each proven on its own first** (`drive_selftest`): the garage door read-back (shut ~0 / door-system open > 1 /
  shut ~0) with the door OBJECT looked up anew at every read and measured against its placement (a handle taken before the door was
  registered read 0 while a car drove under the open door); a car on a purged street moves >= 2 m on 2 s of gas; it is deleted for
  certain. Purge = every vehicle within 30 m, mission entities included (ClearAreaOfVehicles leaves those - a car left by an earlier
  run blocked two test cars at their spawn). A car that never moves is "nothing was tested", not a failed bay.
- **Rockstar's penthouse mirror is no single pane:** `vw_vwint02_pent_mbt_mirror` is TWO panels (y 0.30..0.94 and -0.94..-0.30, a 0.6 m
  gap) and its reflecting normal is **-x**. Scaled to a 5.6 m interview window it left a see-through strip, and turned with +x into
  the room it showed its back: from the interview room the window read as clear glass into the observation room. Read a vanilla
  model's vertex normals (vanilla_xml.ps1) before placing it. The interview mirrors are now our own 1 x 1 m `mirror_default` panel
  (Tower City's tc_prop_mirror recipe, facing -Y, heading 90 / 270, scaled to the span) with its own archetype in the MLO's ytyp; a unit
  test turns the panel normal by the heading and checks it faces the interview room (proven on the old heading).
- **A garage roll-up inside an MLO does not open for cars:** placed as an MLO entity (flags 1572866) the police roll-ups stayed shut
  and the drive test stopped on the IN door. Garage roll-ups are plain MAP door entities with flags 1572864 in their own ymap
  (`jc_courts_ext.ymap`; Tower City gar_meta, Jail I's sally port). Write that ymap's extents from the doors, not the writer's origin.
- **Check a drive control's lines offline first** (`tools/justice/p3/jc3_corridor.py`): the first "open plaza" line crossed a site
  planter (5 impacts) and the "planted wall" line ran into the open arcade (0 impacts, arrived) - an inverted control. The open line
  must list no near-vertical built face; the wall line must list the wall, and the wall run must NOT arrive.
- **Police roll-ups as map doors still stay shut for a car** (rig 2026-10-30, as Jail I's sally port): the buyer's door-lock system opens
  them. The garage drive (`tools/justice/p3/jc3_gdrive.py`) opens both through the door system (registered, open ratio 1, held), reads
  each door's opening from a fresh object read-back while the car is at it, then shuts and releases them; a self-test step proves the
  read-back (shut / open / shut) and that a keyed car moves. It drives with jc-jail's method (jj_probe DRV: TaskVehicleTempAction
  slices, speed cap, engine via c9_vehiclekeys ToggleEngine), the heading turned toward each waypoint 0.9 deg a frame for the turns.
  The buyer README lists both roll-ups (hash, coords, heading) under "Access / locks"; mlo-data carries them as street doors.
- **mlo-data written for area 1 went stale silently:** it listed every door of the MLO (68) as a galleria street door. Street doors are
  the doors on a portal to limbo; the rest go in `interior_doors`, each with its model hash.
- **Swept-path gate for garage drives** (`tools/justice/p3/jc3_drive_sweep.py`, fatal in build_p1.sh, proven on a planted column): the
  real footprint (width x length + 0.15 m) moved along the probe's OWN route every 0.25 m against every built face that is not a
  driving surface (drawn + collision, ours and phase 2's), the placed props' survey boxes and the bollards, with the floor taken WHERE
  THE OBSTACLE STANDS (a 6 m body spans 0.9 m of a 1:7 ramp; a ceiling plate spans rooms). It reproduced the rig's stop (the IN lane's
  line 0.8 m off the lining: the plan measured from the wall line, not the lining's face). Waypoint checks (a corridor along the
  centre line) missed it.
- **The route lives in the plan** (`jc3_pgarage.loop_route`): the plan drawing, the swept-path gate and the rig drive use one list.
  Lane lines are set off the LINING faces by the vehicle's swing on the turn (hypot(r + w/2, l/2) - r for a body turned about its
  centre, which is how the heading-hold probe turns it).
- **A 6.2 m van does not fit a garage loop that a car does:** with a 10 m deep turning pocket at the ramp feet, the IN turn and the
  U-turn into the OUT lane cannot both clear for policet, turned about its centre (rear in the walled lane) or about its rear axle
  (front corner into the lane divider, and into a 3.5 m aisle beside a fuel island). Size the van's U-turn pocket (~13 m) and its
  aisles before drawing a loop; gate the vehicles the client actually drives there.
- **Colonnade floor slabs over a basement:** phase 2's 0.5 m colonnade slab (28.3 .. 28.8) hung 8 cm under B1's ceiling (28.38),
  drawn and colliding. Phase 2 now cuts everything it builds against `p2_plan.below_mlo(k)` (B1 + walls up to its ceiling).
  (A first, wrong read blamed the colonnade floor height - PL.G is the colonnade FLOOR, 28.8; check what a z means before rebuilding.)
- **A ramp's collision is ONE welded surface, never per-slice boxes** (rig 2026-10-30: police3 climbing the OUT ramp counted impacts
  at exactly the 0.5 m slice boundaries; going down it rolled over them). Prisms with their own collision leave a vertical end face
  flush under every seam, and wheels climbing a slope catch its top edge. Draw the slices; build the collision as one open, up-facing
  strip with shared vertices. Gate: `tools/justice/p3/jc3_ramp_seams.py` reads the compiled bound (CodeWalker XML; GeometryBVH
  vertices are relative to GeometryCenter) and fails on any riser reaching the driving surface inside a lane (found 360 on the old
  build). A geometry sweep cannot find this, because nothing stands above the surface.
- **Size the garage for the vehicles that will use it, and say so:** Antonio 2026-10-30: B1 is for patrol cars; the transport van uses
  the sally port. The plan holds the design vehicle (`jc3_pgarage.VEHICLES`); lane lines = the lining face + the body's turn swing +
  0.3 m for the probe's chord steering (the van's larger swing had hidden that allowance); mlo-data `police_garage` and the buyer
  README state it.
- Side-by-side hand-back sheet: `tools/justice/p3/jc3_sheet.py` (Blender | 13:00 | 23:00 per view, labelled).

## police-hq-dressing (Justice Center area 3, 2026-10-31: Antonio "garage & headquarters look basic")
- **Dress from Rockstar's own station:** `survey/mlo_scan.tsv` lists every entity of Mission Row (`hei_heist_police_dlc`,
  `v_policehub`): folders, paper piles, mugs, lamps, keyboards, notice boards `v_20_notbrd*`, `v_20_lspd_sign`, `v_20_copfile*`,
  `v_20_evidence01`, `prop_game_clock_02`, printers, vending, water coolers, CCTV, extinguishers. The fire station gives the garage set.
  The dressing is plan data (`jc3_police_dress.py`, `jc3_pgarage_dress.py`): wall items placed by wall line + side + lining thickness,
  desks with seeded clutter so no two desks match.
- **Measure which side a wall model shows before hanging it:** Mission Row's notice boards face **+y** (their paper faces' normals),
  the whiteboard, pinboard, clock and LSPD sign face -y. Placed by the whiteboard's convention every notice board would have hung
  backwards (`facing` = summed up-facing area per side from the CodeWalker XML normals).
- **A dressing gate per prop** (`jc3_dress_check.py`, plants: a board 0.3 m off its wall, a prop in the wrong room, a board across a
  door): every prop inside its OWN room's zone (eleven lockers had stayed in the public lobby after the patrol room shrank - another
  room's entities only draw when that room is visible); wall items with a built face behind them (the stair's lining is 0.15, not 0.1;
  the lobby ceiling is CEIL - 0.2 in the tall hall, 2.6 m in the low hall); no wall item over a door opening.
- **Skirting boards in one pass over the built walls:** every vertical wall face meeting the floor gets a 10 cm board, cut against
  every wall box and every board already placed, none on faces under 0.45 m (jambs, split-lining ends). 2 cm proud: the sweep reads
  same-facing faces within 1.2 cm as fighting (12 mm boards and 6 mm hazard bands both failed). The ground check now treats a
  horizontal drawn face under 5 cm wide as trim, not ground (a sample landed on a board's top).
- **Previews with the props:** `vanilla_xml.ps1` now also reads fragments (`.yft` -> `<name>.yft.xml`: vending machines, monitors,
  TVs, water coolers, CCTV), the renderer takes either XML, and `tools/counter_kit/cw.ps1 tex` fetches the shared-txd textures into
  `survey/vanilla/_tex` (87 for this pass). Without the export the preview silently skipped every new prop.
- Check every new placement against the existing layout and the route's swing: the NE extinguisher sat in the corner turn's front
  swing (the drive sweep found it); a sofa, a flag and a copier stood in door swings (found while planning, from INTO).
- **Second dressing pass (Antonio: records, captain's office, B1 hall):** open shelving `v_corp_cabshelves01` in runs with 1 m+
  aisles instead of the dark `v_corp_offshelfdark` blocks; a commander's office = meeting table under a wall TV, sofa corner on a rug
  (`apa_mp_h_01_acc_rug`: a FLAT prop, excluded from the footprint gate), bookshelf with awards, framed pictures (measured: they face
  +y), gun rack, safe. Rockstar has NO wheel-stop and NO first-aid / eyewash prop: those are our own blocks / small cabinets with
  signs (kit geometry only where no prop exists); wheel stops 10 cm high stay under the drive sweep's 0.15 m body band.
- **One model, one kind:** making `prop_tyre_rack_01` a wall-hung model also turned the workshop's free-standing racks into wall items
  (the dressing gate found no wall behind them). A model is either hung or standing across the whole build.
- The drive sweep keeps paying off: every new hall item near a corner (a hose cabinet in the NW turn, the eyewash in the NE turn, an
  extinguisher earlier) was in the car's front swing; put wall items on the aisles' straights.

## Police HQ redesign (Justice Center area 3, 2026-10-31): dense rooms, a colour board, our own insignia
- **"Too much open space" is a plan problem, not a dressing problem.** Redraw the floor as rooms off narrow corridors (public side and
  secure side apart, every room with one job) before adding a single prop; then dress each room for its job. One plan module holds
  the named spaces, the doors (room, name, floor, axis, plane, a0) and every space's finish; the build, the dressing, the gates and the
  plan drawing all read it.
- **Partitions inside one MLO room:** run each partition the whole shared edge of its two spaces, then cut the room's OWN lining
  cells out of it (the same `_grid_lining` cells the lining draws). Only an end with the room all round it (four probes 0.15 m off
  the joint) is a partition joint (0.1 short of the other's line; at an L or a cross one of them runs through the uncovered 0.2
  square). Testing "is the end inside the region" with a closed rectangle test counts the region's own boundary as inside: 16 ends
  ran into the linings and fought them (the sweep caught every one).
- **Cross walls meeting a glazed face land on a pier**, never on a glass bay (a plan test: every wall line against the bays, proven on
  the old line that sat on glass) - same rule as the west window gaps.
- **Doors on partitions get a plan test:** each inner door on the shared edge of two of its room's spaces with 0.2 m of wall at both
  jambs (the plant: a 1.4 m door in a 1.6 m corridor end, jamb to jamb).
- **Trim bands (the colour board) in one pass over the built wall faces:** per finish a list of (material, bottom, top, proud):
  skirting 2 cm, wainscot / cladding 3.5 cm, stripe 4.8 cm; bands of one face never overlap in height, so equal proud steps are fine,
  and anything hung on them (signs at 5 cm, art panels at 6.5 cm) clears them. Keep every band's top face UNDER 5 cm deep (stripes 4.8 cm, not 5.0): the
  ground check skips horizontal faces under 5 cm wide as trim; an 11.75 m stripe at exactly 5.0 cm read as walkable ground with no
  collision (2 MISMATCH cells at 1.13 m). Merge collinear face pieces of one finish first (the
  linings and the partitions are split at every grid line and door), or every split leaves a notch in the stripe. Wall props stand off
  the band they hang against (`trim_proud(room, u, v, z0, z1)` + 1 cm).
- **Insignia from public descriptions, drawn in code** (PIL: badge, patch, seal, wall panels) and placed as quads (normal_spec) or
  decals (decal.sps, name ending `_d`) - never traced from anyone's image. Text on a seal's bottom arc must read left to right the
  right way up: walk the bottom arc anticlockwise and rotate each letter by -(angle - 90).
- **Texture rules learned the hard way:** a texture's sides must be powers of two (the DDS writer builds a full mip chain:
  `cannot reshape array of size 30800 into shape (17,2,110,2,4)` from a 220 x 280 panel); a material / texture name must be
  file-safe (`COPY / SUPPLY` and `MEN'S LOCKERS` broke the sign texture paths).
- **Facing of new wall / against-wall models:** `tools/justice/model_facing.py` (area per normal direction from the CodeWalker XML;
  proven on the notice board +y and the whiteboard -y). Two-sided results (lockers, shelving, toilets) need a second look: a toilet's
  tank (the tall side) is its back. Models that face along x (FIB urinal row, paper-towel unit) were left out rather than guessed.
- **Mesh cage walls (evidence cage, armory):** Rockstar's chain-link fence props are 4.2 m outdoor panels or 2.07 m security panels and
  never fit a 2.6 m room, so the cage is our frame in Rockstar's own material: Mission Row's armoury mesh (`v_20_armoury_gate`,
  `normal_cutout.sps`, `xj_v_metmesh` + `_n`, HardAlphaBlend 1, ~0.2 m per UV). Posts every <= 1.4 m, rails BETWEEN the posts (rails
  run through the posts share their bottom / top faces: 68 sweep clashes), the mesh as two one-sided quads 1 mm apart, a 4 cm collision
  slab, doors hung in short block frames. Stock shelving on its measured shelf levels (up-facing vertices: prop_shelves_01 0.08 / 0.74 /
  1.31 / 1.86); a 0.2 m3 crate on the bottom shelf counts as a floor prop for the footprint gate.
- **Rig UI in shots:** qbx_core's "Qbox Multichar" character menu is an ox_lib context menu; ox_lib exports every `lib` function, so the
  harness closes it with `exports.ox_lib:hideContext(false)` (check `exports.ox_lib:getOpenContextMenu()` is nil) - no resource stopped.
  The harness's own screenshot is the game frame only (no NUI): prove UI fixes with a window grab, on the menu reopened as a plant.
- **Secure rooms read windowless (Antonio, 2026-11-01: armory, evidence, interview):** keep the facade's glazing outside, line the room
  solid inside (no hole in the lining for those bays) but KEEP the bays' limbo portal: from outside the glass then shows the lining, not
  a void. Weapons sit behind a mesh cage line with a cell-gate door and an issue vestibule in front, not on open shelves.
- **A briefing room is desks, not chairs:** rows of desks (two officers each, papers, folders, clipboards) facing the lectern and the
  board; a sea of chairs read as "a detective room facing a whiteboard".

## Two bought maps that replace the same vanilla file (2026-11-05, Malmqvist Grove Street vs KQ Davis Pharmacy vs Gabz Bennys)
- Before installing a bought map, compare its stream file names (case-insensitive) with every stream file already on the server.
  A SAME FILE hit (`lr_sc1_occl_00.ymap`, `sc1_28_0.ybn`, `lr_sc1_rd_critical_0.ymap` here) means the second one loaded undoes
  the first: its building gets vanilla occluders (walls vanish) or vanilla collision back. Load order is not a fix.
- Merge 3-way: pull the vanilla file from the game (newest copy wins: check `update.rpf\dlc_patch\...` before `x64*.rpf`), diff each
  author against vanilla, take one author's file and apply the other's change. Occluders: compare triangle by triangle per occlude
  model and box by box. Collision: compare per BVH child, polygon by polygon. Ymaps: match entities by guid, field by field.
  Install the merged copy in EVERY resource that ships the file, so all copies are identical.
- CodeWalker cannot round-trip a ybn that another tool exported with off-centre geometry centres: it clamps vertices on import and
  moves polygons in every child. Use the CodeWalker-built author's file as the base and add the other author's polygons to it.
- A ymap saved by CodeWalker loses its name unless `.Name` is set first; check name and parent after every import.
- Tools: `tools/map_merge/` (find_vanilla*.ps1 pulls the vanilla file, occl_diff.py / tri_diff.py / ybn_diff2.py / ent_diff.py diff,
  merge_occl.ps1 / merge_ybn.py / merge_ents.py merge, cwxml.ps1 / ymap_import.ps1 convert, loadcheck.ps1 / ymap_check.ps1 / ybn_load.py
  verify). Worked example with every step: the Cleveland RP rebuild's `rebuild/install/malmqvist_merge/merge.md`.

## Bought maps, round 2 (2026-11-05: Malmqvist Vagos Hood, Grimzy Grove Compound, GreenBeerg Groove Street, Bennys, KQ pharmacy)
- **bsRadius 0 hides exteriors.** The Vagos Hood's ytyps shipped every plain archetype with bsRadius 0. The game then culls the exterior
  shell as a single point at its centre: when that point is behind anything (a vanilla building, an occluder) the whole outside vanishes
  while the MLO interior (its own bounds) still draws, so you see a bare interior shell from the street. Fix: set bsRadius to half the
  bounding-box diagonal in each ytyp (nothing else changes). Check bsRadius on every bought map's ytyps before blaming occluders.
- **Occluder files come in variants.** Sector sc1 has `sc1_occl_0N`, `hei_sc1_occl_0N` and `lr_sc1_occl_0N`; a map that cuts only the
  `lr_` copy still gets the old occluders from the others. Test every occluder against the building footprints rotated to their
  placements (not axis-aligned boxes) across all variants, and ship cut copies of each variant that overlaps.
- **Two packs that rebuild the same vanilla building cannot both run** (Grimzy compound vs Lince night club: both ship locked copies of
  `sc1_21_roundred` and rebuild `sc1_21_0.ybn` in the same place). Pick one; merge only what is mergeable.
- **CodeWalker traps:** `YmapFile.Save()` drops LOD lights (export XML from the archive entry and rebuild with XmlMeta instead);
  ybn XML import clamps vertices on Sollumz exports (GeometryCenter 0,0,0) - `tools/map_merge/merge_coll.py` rewrites each child so it
  round-trips exactly. Compare collision from different exporters by box centre + edge lengths with ~5 cm tolerance.
- Worked examples: Cleveland RP rebuild `rebuild/install/grove_merge/merge.md` and `rebuild/install/vagos_occl/round2/note.md`.

## A map's fix to one occluder variant undoes every other pack's cuts in the files it ships (2026-11-06, Grimzy compound "disappearing")
- The Vagos hood fix shipped `sc1_occl_00` + `hei_sc1_occl_00` built from VANILLA minus only the hood's 5 triangles. The Grove packs
  (Grimzy, gcom, kq pharmacy) had only cut `lr_sc1_occl_00`, so those two new files put back every occluder they had removed: Grimzy's
  3 boxes and the big low model it deleted (an empty lot where its compound stands), gcom's 5 boxes, kq's 7 triangles.
- Rule: when you ship ANY variant of an occluder file (`sc1_` / `hei_` / `lr_` occl_0N), build it from that variant's vanilla with the
  union of EVERY installed pack's cuts for that file (every resource on the server, plus the rig-only ones like JC), not just your own.
  Then run the footprint check for every pack, not only the one you were fixing.
- The variants are not copies of each other: sc1/hei_occl_00 have 9 boxes and one model that lr_ lacks (and the reverse), and shared
  models list the same triangles in a different order. Match boxes by centre + size (cos/sin +-2) and models by triangle set, never by index.
- Two resources streaming the same variant name (hood + JC on the rig) fight by load order: ship identical copies to both.
- Tools: `tools/map_merge/occl_variant_merge.py` (every author's edit vs its own base, applied by geometry to any variant, XML in / XML
  out, stops on anything it cannot map), `occl_hits.py` + `footprints_grove.py` (oriented footprints vs occluders), `arch_bounds_by_hash.ps1`.
  Worked example: Cleveland RP rebuild `rebuild/install/grove_occl_variants/note.md`.

## Bought maps, round 3: 17mov car washes + mine vs the server (2026-11-09)
- **Rebuild every merged file from vanilla**, not from one author's file: vanilla XML + each author's edit vs vanilla. Author files carry
  junk (17mov's `lr_sc1_occl_00` has an unresolved name hash and a broken `instancedData` block). `map_merge/merge_ymap_vanilla.py` does
  entities (by guid) AND car generators (by position + every field); car-gen edits are real edits (17mov removes 2 at a wash, JC removes 31).
- **Check a LOD-light pair is index-aligned before trusting it** (`lod_align.py`). Light i is `hash[i]` etc. in `vw_lodlights_X` plus
  `position[i]` / `RGBI[i]` in `vw_distlodlights_X`. 17mov's medium012 removed 26 hashes from one file but 14 positions (+ the last 12 cut off)
  from the other, so every light after index 91 got another light's data. Take the author's intent (lights removed in both files, plus ones
  at its own sites) and rebuild the pair from vanilla with `lod_merge_vanilla.py --remove TAG=h1,h2...`. Removing a street light lowers
  `numStreetLights`.
- **A pack can ship its `hei_` occluder as a renamed copy of its `lr_` file** (amb-hospital `hei_sc1_occl_03` = its lr_ file: loses hei_'s 15
  extra boxes and uses lr_'s version of a model). Take the edit from the lr_ file vs vanilla lr_ and apply it to vanilla hei_ by geometry.
- **An installed union file already holds other packs' cuts.** Feeding it to `occl_variant_merge.py` next to one of those packs cuts the same
  triangles twice; the tool now counts them as covered (boxes too) instead of stopping.
- **A rig-only pack in a merge leaks into production.** "Identical copies everywhere" puts justice_center's ([localtest]) prop and car-gen edits into
  Grimzy / gcom / hood copies. Build a second set without the rig-only pack for production and say which is which.
- **Two packs rebuilding one vanilla yard (17mov mine vs EVO K9 wind-farm facility, x 2432..2498 y 1567..1608):** both replace `ch3_01_27.ybn`
  and `ch3_01_wf_l01.ydr` with different custom geometry; 17mov deletes the vanilla building whose footprint K9's MLO uses and puts props through
  it. Their MLO rooms do not overlap, but the yards do: stop, write the facts, Antonio picks one.
- CodeWalker re-exports show a ymap's name as `hash_XXXXXXXX` when it is not in its string table: compare names as joaat (`xml_same.py`), and
  `<x></x>` equals `<x />`.
- Tools: `merge_ymap_vanilla.py`, `cargen_diff.py`, `lod_merge_vanilla.py`, `lod_align.py`, `lod_diff2.py`, `verify_occl.py` (what changed from each
  reference to the merged occluders), `xml_export_all.ps1` (ymap / ytyp / ybn to XML), `import_dir.ps1` (XML dir -> ymaps + name / parent check),
  `xml_same.py`, `footprints_17mov.py`. Worked example: Cleveland RP rebuild `rebuild/install/17mov_merge/merge.md`.

## Rebuilding one MLO's props: what actually regenerates (Tower City count room, 2026-11-06)
- **Props live only in the MLO ytyp, but the ytyp comes from the full room build.** A heading change in `tower_lower.py` reaches
  `tc_tower.ytyp` only through `l3_build.py` (Blender: writes every `tc_tw_*` drawable + `l3/l3_layout.json`, whose `props` list is
  the source) and then `west_meta.py` (layout -> `work/west/bin/tc_tower.ytyp` + milo ymap). No shortcut: editing the layout json or the
  ytyp is patchwork. Then `DEPLOY=0 bash assemble.sh` builds `resource/`; a full assemble deploy wipes and replaces the rig copy.
- **Check the rig copy against `resource/` before deploying.** The C9Test `tower_city` was a 2026-10-25 deploy (104 files older than
  `resource/`, and other sessions had changed its config.lua / water.lua / README). A full `assemble.sh` would have shipped all of that
  at once. Diff first (`diff -rq resource/tower_city <rig>`), and say what else goes live with the one fix.
- **Check Sollumz is there before a Blender build.** After the Windows profile was reset (AppData\Roaming rebuilt 2026-11-05) Blender's
  user profile was gone and every build died at `TK.init` with `No module named 'bl_ext.user_default.sollumz'`. Reinstall with the
  workshop's own scripts (`2026-10-10/.../work/install_sollumz.py`, then `configure_sollumz.py`, both `blender -b --python`): the zip is
  local (`work/downloads/Sollumz-2.9.0.zip`) but its native deps (szio, pymateria) download from PyPI, so it needs network + an OK.
  Quick test: `blender -b --python-expr "import bl_ext.user_default.sollumz"`.
  Reinstall attempt 2026-11-06: the extension itself installs from the local zip, but the deps step failed. (1) `szio` is not on PyPI:
  Sollumz's requirements.txt pulls it from `--extra-index-url https://static.cfx.re/whl/` (pymateria from PyPI), so approve both
  hosts. (2) Blender's bundled Python failed TLS on both hosts (`CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate`)
  while curl and the system Python reached pypi.org fine: something on this PC re-signs HTTPS with a root that is only in the Windows
  store. Blender's pip only trusts its own certifi bundle. Do not turn verification off (`--trusted-host`). Use the Windows store
  (pip's truststore feature, `PIP_USE_FEATURE=truststore`) or find what intercepts TLS.
  **What fixed it:** fetch the `truststore` wheel with the system Python (whose TLS works: `py -3 -m pip download truststore --no-deps
  --only-binary=:all: --python-version 3.11 -d <dir>`), install it offline into Blender's Python (`4.5/python/bin/python.exe -m pip
  install --no-index --no-deps <dir>/truststore-*.whl`), then run `install_sollumz.py` with `PIP_USE_FEATURE=truststore` set and then
  `configure_sollumz.py` (`native_available: true`). Certificate checks stay on; downloads came from pypi.org and static.cfx.re only.
- **A wall prop's depth is usually all behind its pivot.** `hei_prop_hei_securitypanel` (keypad): bbox y -0.02 .. +0.136, front -Y,
  flat back at y +0.136, z +-0.305 (pivot mid-height). Placing its pivot 2 cm off the wall buried 11.6 cm of it in the wall, over the
  wainscot. Pivot = wall face - R(heading) * (0, bbMax.y, 0) - 5 mm, and lift it so its bbMin.z clears any dado / band below.
- **MLO entity guids are base + index** (mlo_meta): removing props renumbers every later entity's guid, so an XML diff of the ytyp shows
  hundreds of guid changes. Compare entities by (archetype, position) and map room attachedObjects through the same keys.
- **Removing props can drop a manifest dependency** (here `h4_prop_h4_money_01` left west/interior.json). That only reaches the game via
  site_meta's `_manifest.ymf`; an extra dep left in an older manifest is harmless, a missing one is not.
- **Facing, measured instead of guessed:** `prop_monitor_w_large` / `prop_monitor_01b` are `.yft` (not `.ydr`, so `ydr_xml.ps1` says
  "not found"; read them with `YftXml`): the screen quad / emissive sits at y = -0.07, front -Y. `prop_off_chair_01`'s backrest is at
  +Y (mean y +0.30 above z 0.75), front -Y. A desk's monitors and its chairs therefore take headings 180 apart, the monitors pointing at
  the chair side.

## Ambient people inside an MLO: making them panic (Tower City life, 2026-11-06: Antonio "react like they would outside")
- **Why they never reacted:** the life script spawned them with `SetBlockingOfNonTemporaryEvents(ped, true)`,
  `SetPedFleeAttributes(ped, 0, false)` and `SetPedKeepTask(ped, true)` (seated ones are also frozen with collision off). The first one
  is what makes a ped ignore gunfire, explosions and bodies.
- **Don't just unblock events.** GTA's own flee needs the navmesh, and our interiors have none: freed peds run into walls or freeze.
  Keep the events blocked and script the panic yourself.
- **What works:** route the panic over the walk graph the walkers already use. Run Dijkstra once from every route end (one neighbour =
  a door, corridor end or stair head) to get each node's next step towards its nearest exit. On a threat: unfreeze and re-enable
  collision on seated peds, `ClearPedTasksImmediately`, a shouted `GENERIC_FRIGHTENED_HIGH`, about 30% `TaskCower` for 2.5-6 s, then
  `TaskGoStraightToCoord` at speed 3.0 (sprint) node to node, and delete them at the exit once they are off screen. Keep the area from
  refilling until it has been quiet a while (90 s).
- **Detecting threats client side:** `IsPedShooting` over `GetGamePool('CPed')` catches players, guards and police alike.
  `IsPedCurrentWeaponSilenced` gives a short range. `IsExplosionInSphere(-1, ...)` covers explosions. A 60 m gun range left half of a
  110 m casino floor sitting, so use 100 m and check the floor (|dz| < 8) so other levels stay calm.
- Leave guards and the functional peds of other scripts (rcore_casino dealers) alone.

## Rebranding a bought (escrowed) MLO through its textures (Senora sheriff station -> Cleveland PD, 2026-11-06)
- **Check what is locked first.** Read the first 4 bytes of every stream file: `RSC7` = readable, `FXAP` = escrow-encrypted. On
  Ibonoja's station every ydr / yft was FXAP but all three ytds were RSC7, and the author ships a `stream/EDITABLE/` ytd + a PNG
  layout guide meant for rebranding. Never decrypt or work around FXAP; replace only readable textures, report the rest.
- **`escrow_ignore` is case sensitive.** `'stream/editable/flags'` did not match the `EDITABLE` folder, so the "editable" flags
  were encrypted anyway.
- **Find what a texture drives without opening the models:** dump the ytyps / ymaps with CodeWalker (`MetaXml.GetXml($ytyp, [ref]$fn)`),
  resolve the `hash_XXXXXXXX` names with joaat over the resource's own file names, and read each archetype's `textureDictionary`
  (empty = textures embedded in the drawable = locked with it). The archetype's bbMin/bbMax gives each decal quad's size in metres,
  so its aspect tells you how big its UV cell is in the atlas (room labels 0.313 x 0.045 m = a 250 x 36 px row).
- **Keep every UV cell.** Measure each element's bbox in the original atlas (alpha > 100) and put the new art in the same cell, same
  baseline and cap height; a changed word may grow only into free space of its own cell. A sanity pass found a shipped bug: the
  atlas had no "ROOM" under SHOOTING, so that decal rendered nothing.
- **Same format, same mips, same flags:** `tools/texture_rebrand/encode.py` writes DXT1 / DXT5 with a full mip chain using Pillow's
  own block encoder (each level encoded alone, then concatenated under one header; transparent RGB bled from neighbours so mips
  never darken edges). `ytd_swap.ps1` swaps named textures in the original ytd, copies name / usage / usage flags, refuses a size,
  format or mip-count change, and reloads the result to check. Every other texture stays byte-identical.
- **Encrypted models cannot be rendered offline**, so verify decals as mock-ups: lay the cells (read back out of the built ytd) on the
  station's own wall / concrete textures at their real metre size, then check the facade colour in game after the planned restart.
- Streaming `prop_flag_sheriff.yft` etc. under vanilla names replaces those flags across the whole map: note it when a bought MLO does.

## Replacing a bought MLO's locked props with our own (Senora station, 2026-11-06)
- **Locked drawable, readable placement:** an FXAP ydr cannot be opened, but its archetype def (bounds, flags, lodDist) sits in a
  readable ytyp and its placements in the readable MLO ytyp / ymap. Build ours to those bounds (same pivot = the bbox the def
  states), give it OUR name, swap the def in the same ytyp (no new ytyp to load), rename the placed entities, delete the locked
  file. No decal over it, no override resource. `tools/texture_rebrand/edit_meta.py` is the worked example.
- **Meta round-trip gate:** `cw_meta.ps1` compiles CodeWalker XML (ymap / ytyp) and re-exports it; the text must be identical to
  the source. Run it on the UNEDITED originals first (they passed: ytyp, MLO ytyp, ymap, car-generator ymap), then on the edits.
  Work on CodeWalker's own export (names as `hash_XXXXXXXX`) and match names by joaat, so nothing else gets renamed.
- **Bought maps often stream vanilla names** (`prop_flag_sheriff.yft`, `prop_flagpole_2b.yft`...): that replaces the model across the
  whole map. Our replacement gets its own name (`cpd_flag_police`) placed only at the station; deleting the override returns every
  other copy to vanilla. Slots that only needed vanilla back (the US / state flag) keep their placement and simply stop being
  overridden: no gap.
- **Cloth flags:** CodeWalker exports Rockstar's `prop_flag_*.yft` with its cloth (`YftXml.GetXml`) and imports it again
  (`XmlYft.GetYft`, cloth kept). Re-issue it under our name: rename every `prop_flag_x` in the XML, put our 256 x 128 DXT1 / 6-mip
  texture in the `<name>/` folder, import (`make_flags.py`, `cw_import.ps1`). Archetype: ASSET_TYPE_FRAGMENT, Rockstar's bounds,
  flags 570556416, lodDist 120.
- **Flat wall props without knowing which face is the front:** a locked poster's bounds say only "plane through x = 0". Build two
  faces 0.4 mm apart, each readable from its own side (one faces the wall and is culled). GTA winding is counter-clockwise about
  the vertex normal (checked on prop_flagpole_1a); `build_props.py fix_winding` enforces it.
- Check the result offline: `cw_export.ps1` (built binary -> XML + dds) then `counter_kit/rsxview.py`. For a fragment, feed it the
  cloth drawable (the one the game shows).
- **Which atlas cell a locked decal samples is a guess until seen in game** (Senora fix1, 2026-11-06). Archetype names lied: the
  exterior `logo_ext_sheriff` sampled the cell I had given the detective badge, and `logo_detective` stands in the lobby, not at a
  detectives' door. Before giving a cell a SPECIFIC meaning (a unit badge, a room name), check where its decals stand (entity
  positions in the ytyp / ymap) and have it seen in game. Where cells can't be pinned down, give the uncertain ones art that's right
  wherever it lands (the main emblem).

## Slimming streamed files for client memory (Cleveland RP stream audit follow-up, 2026-11-10)
Players timed out / lost models from client streaming memory. Three jobs: kq islands' 20 km lodDist, the hospital + DC Beauty texture
dictionaries, Tower City's embedded textures. Tools: `tools/texture_budget/` (tex_slim, tex_verify, tex_list, rsc_size) and `tools/lod_range/`.
- **Measure physical size from the saved file, never estimate it.** `rsc_size.py` decodes the RSC7 header like the audit. Page packing
  inflates it: `tc_mall_avenue.ydr` read 103 MiB with 78.8 MiB of texture data and only 4.2 MiB of vertex + index buffers - "phys minus
  textures" (24 MiB) is page rounding, not geometry. tex_slim saves and re-measures before every halving decision.
- **Sollumz-built textures are the Tower City cost.** `mlo_surface.dds()` writes every `tex_mat` / sign texture as uncompressed
  A8R8G8B8 on purpose (DXT5's 5:6:5 endpoints turned dark greys into purple / green speckle, V13). 4 bytes a pixel: 67 MiB of
  tc_mall_avenue's 79. BC7 keeps the resolution and the dark greys (7-8 bit endpoints) at 1 byte a pixel. GTA V / FiveM read BC7 in
  ytd and embedded dictionaries (CodeWalker `D3DFMT_BC7`). Done as a build step (`TowerCity/work/assemble.sh`, tex_slim `-Compress BC7`)
  after the stream folder is assembled - every build gets it, nothing is hand-edited.
- **CodeWalker `DDSIO.GetDDSFile` throws "Invalid slice pitch" / "Invalid row pitch"** on non-square textures whose mips run to 1x1
  (1024 x 256 with 11 levels: every Sollumz sign) - the same error that stopped the Nov 5 gun shrink on `w_pi_pdhkusp.ytd`. tex_slim
  writes the DDS itself from the texture's fields. Sollumz stores w*h*bpp*4/3 bytes, a few bytes short of the tail mips (2x2, 1x1):
  pad them; DDSIO.GetPixels says "Mipmap not in texture!" on those levels, so compare levels of 4x4 and up only.
- **An opaque DXT5 is a DXT1 for free.** A DXT5 colour block is a DXT1 4-colour block; where its endpoints are in 3-colour order
  (c0 <= c1) swap them and XOR every 2-bit index with 1 (all 0 when c0 == c1). If the alpha block decodes to 255 for every texel
  (levels 4x4 and up), the DXT1 decodes to the same pixels at half the bytes. Proven pixel-exact with CodeWalker on 303 DC Beauty
  textures and every hospital one (`tex_verify.ps1`). It runs before any halving.
- **Embedded textures: change the texture objects IN PLACE.** A drawable's shader parameters point at the texture objects of its
  embedded dictionary; build a fresh dictionary and the old textures are still referenced (written twice, nothing saved). tex_slim
  sets Width / Height / Levels / Format / Stride / Data on the same objects, then gates on the whole-file CodeWalker XML with the
  texture entries left out: identical to the original or the file is not written.
- **The 512 floor stops some files above 16 MiB.** `dcbeauty_txd.ytd` is 132 textures at 512 x 512 (no mips) + 117 at 256: nothing
  can be halved, so the lossless DXT1 step is all there is (48.3 -> 32 MiB, under the 48 MiB "Oversized" line, still over 16).
  Tower City's 1024 x 256 / 1024 x 128 sign strips can't be halved either (256 < 512): such a drawable's halving target falls back to
  48 MiB so textures are not cut for nothing.
- **An orphan HD island with lodDist 20000 has no LOD to fall back to.** KuzQuality's islands are single escrowed HD models placed as
  `LODTYPES_DEPTH_ORPHANHD` with no parent / children, so the whole model + its txd stays resident anywhere within 20 km (the whole
  map). Lowering lodDist cuts only the far range (no hole: there is no chain). Rockstar's comparable far models (vanilla scan,
  `lod_range/vanilla_lod_scan.ps1`): Cayo Perico terrain SLOD2 2500 / SLOD3 5000 / SLOD4 10000 and prop SLOD3 4000 / SLOD4 8000, the
  prologue's distant scenery LODs 4000 - all tiny low-poly models. For a full HD model 4000 m was used: no island is resident in the
  city, Davis, Grove, Sandy or Paleto; they still draw from the coasts facing them. `ymap_loddist.py` edits only the lodDist values +
  recomputes streamingExtents (position +- (lodDist + bsRadius)); `cw_ymap.ps1 build` compiles and refuses a non-identical
  re-export (run it on the unedited original first). The ymaps were in the pack's `escrow_ignore` (meant to be edited).
- **`Copy-Item $src -LiteralPath $dst` copies $dst onto $src.** With a positional path AND `-LiteralPath`, LiteralPath is the SOURCE
  and the positional one the destination: it silently put the original ymap over the edited one. For paths with `[brackets]` use
  `[IO.File]::Copy(src, dst, $true)`, and reload the shipped file to check.
- **Conflict-check proof layout:** a proof folder named like the resource (`...\kq_islands_pack\resources\...`) hides every hit,
  because the checker skips any path containing `\<resource>\`. Give the scratch server root a neutral name.
- **Rebuilding Tower City from source ships everything in `work/` since the rig's last deploy.** The rig / VPS copy was the
  2026-10-25 build; `resource/` was 2026-10-29 (night-glow vertex colours) and `work/l3` had the 2026-11-06 count-room rebuild not yet
  assembled. The slimmed build carries all of it: say so and diff (`diff -rq`) before it goes live.

## rain-inside-glass-roof (Tower City, 2026-11-10)
It rained in the mall court under the glass vault. Not a room / portal / flag problem: GTA clips rain with a top-down map of opaque,
up-facing exterior faces, and glass is not in it. Fix = a rain cap per sloped glass pane (an up-facing opaque face 5 cm outside, own
exterior drawable, model RenderMask 253 so it casts no shadow). Inside nothing changes (back face); outside the vault reads as tinted
glass. Proof and the probe numbers: doc 02 "Rain inside". Gate: `rain_cover_check.py`.
- Editing a running bash script (adding the gate line to `build_east.sh` while it ran) broke the run with "syntax error near `}'":
  bash reads the file as it goes. Edit build scripts only between runs.
- Test maps on a live rig without a restart: quit the game (F8 `quit` by keys - `t.sh cmd ... quit` does nothing), `refresh` +
  `ensure <map>` with nobody in, reconnect. Never `ensure` a stream resource with a player in.
- A new exterior drawable must be known to every gate: Tower City's `vcol_check.py` classed exteriors by name (`*_ext`) and failed
  `tc_mall_raincap` as an interior with exterior colours. It now reads every layout's `ext` list (the builds' own truth).

## Installing a BrunX map (brnx_courthouse, ULSA campus library, 2026-11-11)
- **Keymaster API hiccup:** `/v1/me/asset-grants` returned `500 failed to get asset grants` for every query for a few minutes while
  `/v1/me` worked (the portal page showed an empty list). Retrying a few seconds later with `sort=asset.name` worked; nothing was wrong
  with the session. Retry before assuming a sign-in problem.
- **Every BrunX map needs `brnx_bridge`** (fxmanifest `dependencies { 'brnx_bridge' }`, the map will not start without it). The bridge
  is free on GitHub (brunxscripts/brunx_bridge), not on Keymaster. It holds the maps' elevator coords in its own `shared/config.lua`
  (`Config.MapElevators['brnx_courthouse']`); the map itself runs no script. Upstream it also streams Cayo Perico files
  (`h4_islandx_mansion*.ymap`, `h4_beach_party_1.ybn`, `this_is_a_map`) for every player, polls `brnx_cayopericobridge` every 2 s,
  scans every started resource's stream folder 10 s after start (`/compchecker`) and calls GitHub for a version check. Install only
  what the map uses (framework + elevators); the Cleveland RP copy lists what was left out in its fxmanifest.
- Map position from the readable ytyp/ymap: `tools/survey/mlo_world_coords.py` (rooms, exit portals, named props in world coords).
- The shipped conflict check's `--refs bh1_35` also hits animation lists (`anims.json`) that happen to contain the string: noise.

## Evaluating free / third-party map + script packs (anarchy trap house, uWuCafe, 2026-11-11)
- **No 7-Zip on the PC:** Windows' own `C:\Windows\System32\tar.exe` (bsdtar / libarchive) lists and extracts `.rar` (`tar -tvf`, `tar -xf x.rar -C dir`).
  Use it before installing anything.
- **`find_vanilla2_v2.ps1` needs a short `-Out`** (e.g. `C:\C9Test\eval_vanilla`): the tag folder is the whole RPF path including the file
  name, so a scratch folder under AppData passes 260 characters and WriteAllBytes fails. Each file lands at `<Out>\<rpf path>\<name>\<name>`.
- **Name the hashes:** the prop catalogue only knows furniture / clutter. `tools/map_merge/game_names.ps1` dumps every RPF file name
  (~245k) and `hash_names.py` joaats them: it named the trap house's 87 added `prop_bush_med_03`, weeds, fences and the swapped streetlight.
- **Leaving one of a pack's Rockstar ymaps out means rebuilding its `_manifest.ymf` too.** The manifest carries an imapDependencies_2
  entry for every ymap the pack ships, Rockstar ones included; justice_center ships its own entry for the same ymap. `map_merge/ymf_drop.ps1`
  rebuilds the manifest without the named entries (PSO: `YmfFile.Load(bytes, RpfBinaryFileEntry)` + `PsoXml.GetXml`, back with
  `XmlPso.GetPso(doc).Save()`; `MetaXml.GetXml` only says "Couldn't find block 0" on a PSO ymf). Gate: the unedited file must round-trip first.
- **Generic model names** (`shell.ydr`, `shell_col.ybn`, `wash.ytd`, `pounds.ytd`) clash with any other pack using them. Generate the
  checker with `--ours '~none~'` so EVERY stream file is listed, not just the Rockstar ones; proven with a planted `SHELL.ydr` (case-insensitive).
- **Old QBCore job scripts "for a Gabz MLO"** often grant items from the CLIENT (`TriggerServerEvent('QBCore:Server:AddItem', ...)`): any
  player can give himself any item where that event exists, and on Qbox it does not exist (the job does nothing). Not installable; a rewrite.
- **Prop packs under Rockstar names** (`apa_prop_cs_plastic_cup_01`, `prop_cs_bowl_01b`, `v_ret_247_noodle1` ...) replace those props for
  every script: grep the server's emote menus for the names (cylex_animmenuv2 uses all five) before installing; re-issue under our own names.
- **`py -3 -I` hides user site-packages** (Pillow etc.): `-I` is right for scripts that READ untrusted downloads, but contact sheets and
  other tooling on our own files need a plain `py -3`.
- Trap house rig result (2026-11-11): installed as Cleveland-RP `1369e7d`. Walk in / out passed both ways, 0 holes in 441 floor + 2,832
  yard rays, dry under THUNDER, no Pool Full / memory / duplicate-archetype lines of its own. Shell lodDist 100 with no LOD model: it
  pops in at about 100 m (normal for small free MLOs). Ambient peds sit on its chairs (the chair props carry seat scenarios).

## Finding the file that hangs a player's game (2026-11-11)
Symptom: the client log floods with `Ignoring Z_BUF_ERROR with avail_in == 0` (thousands a second, from a streaming
thread) right after the player spawns, then "FiveM has stopped responding". A streamed RSC7 file near the player is cut
short or damaged: its packed data ends before the size its header promises. Find it with `tools/check_stream_files.ps1`
(run on the server's resources folder): it unpacks every .ytd/.ydr/.yft/.ydd/.ybn/.ymap/.ytyp/.ycd and compares with the
header (page-flag sizes: base 0x200 << (flags & 0xF), nine page counts). Encrypted RSC8 / FXAP (escrow) files are skipped.
If the server's files are all clean, the player's own FiveM cache is broken: clear data\cache, server-cache, server-cache-priv.

## A reversed portal hides the whole building (Justice Center auditorium, 2026-11-11)
Symptom (Antonio on the rig): from the lobby the auditorium looked empty; inside it, the chairs vanished and came back as he
turned; back out in the lobby EVERYTHING was gone except a few door / window frames, and it stayed gone.
Cause: the door portal lobby -> auditorium had its corners wound so the normal pointed OUT of its `roomTo` (the build passed
`into = -1` for a room on the +v side). Drawing through it works from both sides, so no render or gate showed anything. The game's
room tracker does not: it ignored the walk IN (ped and camera stayed "in the lobby" while standing in the auditorium, so the
auditorium drew only through the door) and took the walk OUT as the walk in (standing in the lobby, the tracker said
"auditorium", a room whose only way to the rest is that door behind you: nothing of the building drew). Two other doors of the
same wing had the same flip.
How it was found: `tools/justice/p3/jc6_roomwalk.py` walks the ped through each door (TaskGoStraightToCoord, real portal
crossings, never a teleport across the door) and at every waypoint reads `GetRoomKeyFromEntity(ped)`,
`GetRoomKeyForGameViewport()` and `GetInteriorFromGameplayCam()`; the room it should be in is the smallest zone rect holding the
spot. Before the fix: lobby OK, auditorium "lobby", lobby again "auditorium". Collision room ids, room boxes and portal counts
were all fine; only the walk shows it.
Rule: every portal's normal points INTO its `roomTo` (limbo: away from the room). `tools/justice/p3/jc6_portal_gate.py` checks every
portal of a built layout (a point 0.4 m along the normal must be in the 'to' room's zone, 0.4 m against it in the 'from' room's),
proven on a planted reversed portal; it runs in the build. After any portal change, walk every door both ways with the roomwalk
probe and turn the camera a full circle inside: the view room must hold.
Also from this hunt: a room whose only portal is one door (no window to limbo) cannot recover once the tracker is wrong in it, so
give glazed rooms their window portal even when curtains line the glass; and keep a sibling MLO's box off the other MLO's rooms
(the jail's prisoner tunnel ran under the courts and stretched Jail I's box over the lobby and the auditorium: the tunnel became a
room of the courts MLO). Neither was the cause here, both were removed while looking.

## Prove the live interior is your build: count its rooms in game (Justice Center, 2026-11-12)
- Symptom: after a deploy and a restart, the new government rooms tracked as the lobby. The ped's room key stayed the lobby even
  when it was teleported into them, although their collision carried the right RoomID and the ytyp was right.
- Cause: a repo mirror run between the deploy and the restart copied an old copy of the same resource over the rig build. The
  live ytyp was 3 days old and had 24 rooms, not 30.
- Check after every deploy and restart, before any test: stand in the interior, then
  `GetInteriorRoomCount(GetInteriorFromEntity(ped))` must equal the ytyp's room count, and
  `GetInteriorRoomIndexByHash(int, joaat(name))` must be >= 0 for the newest room. A file-hash check that runs before the restart
  does not prove what the game loaded.
- Keep rig-only resources out of any mirror or sync that writes the rig (C9Test: mirror_cleveland.py RIG_BUILT).

## Built-in workstations: read the model before dressing it (Justice Center desks, 2026-11-12)
- v_corp_officedesk is a whole workstation. Its screens (the emissive face points -y), keyboard, tower and cables are part of
  the model, its top is at z 0.90, and its only clear area is the end at x -1.25 .. -0.75. The user sits on its -y side.
- Our desk sets had put the chair at +y (the cable side), added monitors facing that chair, and set them on a 0.76 top. Players
  saw reversed screens, a third monitor half inside the desk, and monitors poking up out of it.
- Rule: before you dress a furniture model, split its ydr.xml by shader / texture (screen, keyboard, cables) and map what stands
  on its top. Put the chair facing the model's own screens, and put clutter only on the clear area
  (tools/justice/p3/jc_desk.py `workstation`).

## Door casings: find the door's own wall, not a wall across it (2026-11-12)
- The casing finder took any solid at the door's edge as "the wall". The stair's south lining runs across the door's wall, and
  its far face became the casing plane. A navy door frame stood 2 m out in the stairwell (the "diagonal blue rail" a player
  reported).
- Rule: only solids up to 0.6 m thick across the door's plane count as its wall (jc3_police_build.door_casings).

## Taking a rig-only map live: one merged set for every shared Rockstar name (Justice Center, 2026-11-12)
- A map that was rig-only (`[localtest]`) and is now going live needs its shared vanilla names re-merged, not just copied: the
  other packs on the rig were carrying the no-JC "production" copies, so JC and the hood / Grove / 17mov / amb-hospital / Bennys
  each held a different file of the same name, and only one of each loads.
- Scan by name first (`tools/map_merge/jc_live/scan_live.py <stream dir>`): every stream file of the map against every stream file
  on the server. Then rebuild each name from the newest vanilla + each AUTHOR's own copy (never a previous merge, never an author file
  as the base). The previous merges' installed copies are NOT sources, only backups: take each author's edit from the copy it shipped
  (17mov, amb, Bennys, Grimzy, gcom), and a pack that was already cut by us in steps from each step vs the file that step started from
  (hood `lr_sc1_occl_01`: its first cut vs vanilla, its round-2 cut vs the file it was cut from).
- A name only the new map ships (`sc1_occl_03`) still gets the other packs' cuts when it is a variant of a shared file.
- Feed the merge into the map's build instead of editing its output: the build keeps its own vanilla-based files as the merge's
  input, the merged files sit in `work/live_merge/bin`, and assemble copies them in only when `jc_inputs.md5` still matches the inputs
  (else it stops: "LIVE MERGE STALE"). A later rebuild cannot silently ship an unmerged copy.
- A pack whose live copies were never in the repo (the hood's `*_occl_01` on the rig only) has to be added there too, or the VPS keeps fighting.
- Repo mirror runs write the rig: until the repo carries the merged files, a mirror puts the old copies back.
- Prove it in game with a FULL restart (stream files changed), a scripted-camera photo set of every merged spot, and a ground probe at
  each (`ground_probe.sh`). `photo_set.sh` takes the frame through the harness's screenshot-basic grab (no HUD / NUI) and writes 1920 px jpgs.
- PowerShell `Resolve-Path` treats `[maps]` as a wildcard: pass `[` / `]` escaped with a backtick (`` `[ ``) when a script resolves a
  resource path; Git Bash eats `\` in inline Python / sed, so write scripts that touch Windows paths to a file.
- Worked example: Cleveland RP rebuild `rebuild/install/jc_live_merge/merge.md` (12 files, 27 copies).

## 2026-11-19 Checking bought / handed-over MLO packs against a live server (Cleveland RP, 45 packs)
- Three checks, in this order: (1) same stream file NAMES as anything on the server (`cleveland_stream_index.json`-style
  name -> resources index; `tools/mlo_check/clash.py`); (2) MLO placements and custom-ymap extents that overlap the server's
  (`tools/map_merge/mlo_scan.ps1` on both trees, then `tools/mlo_check/overlap.py`); (3) the packs against EACH OTHER, with md5:
  identical duplicates are harmless, different copies of one vanilla occl / lodlights / road ymap are a merge job (`map_merge/`).
- Bounding-box overlap of vanilla road / LOD ymaps (`lr_sc1_rd`, `hei_dt1_rd1`) is noise: two packs editing different tiles always
  "overlap". Only count a box hit when one side is a custom or `_milo_` ymap; a same-name file is the real signal.
- Leaked bundles repeat the same map under several names (hub / hub_1.0 / impound_bennys, LMC / lost, vu / vanilla_unicorn,
  records / studio, pillbox v1 / v2, a "pizzeria" that is mostly the cat cafe). Pick one copy per map before checking.
- An MLO with no ymap (only `v_int_*.ytyp` + ydrs) replaces a vanilla interior: it can't clash by position, only by file name.
- Photo lineup on the rig (`tools/mlo_check/photos/`): `lineup.sh` = 4 ring shots + the 2 biggest rooms' 4 corners each.
  * Pass float coordinates to natives from generated Lua (`32` is an INTEGER in Lua 5.4; `GetInteriorAtCoords(x,y,32)` returns 0).
  * Never call `GetInteriorRoomExtents` / room natives on interior 0: it throws in extra-natives-five and a run of them crashed the
    client (GTA5_b3258.exe+93419F). Guard `i ~= 0`, `PinInteriorInMemory`, wait `IsInteriorReady`.
  * A scripted camera keeps streaming focus (`SetFocusPosAndVel`): `ClearFocus` and stand the ped (unfrozen) inside before looking
    an interior up, or it never streams in.
  * On Cleveland the weather/time sync and `c9_hud` win every frame: set `LocalPlayer.state.syncWeather=false`, fire
    `qb-weathersync:client:DisableSync` and `dd_hud:client:setVisible(false)` before the camera.

## 2026-11-23 Rebuilding an outdoor site (Graveyard tow yard, Senora): what bit
- **Stopping a map resource under a connected player crashes the client.** Close the game first, then stop / start the
  resource, then rejoin (`tools/site_rebuild/rig_swap.sh`).
- **Distance models keep what you cleared.** Swapping HD entities to an empty model leaves their LOD / SLOD parents drawing the
  old junk, bushes and buildings from ~100 m out (road, hills, air). A LOD can be swapped only when ALL its children are
  cleared, and SLODs are never covered by that. Cut the site out of them instead (`tools/site_rebuild/lod_list.py` ->
  `lod_extract.ps1` -> `lod_cut.py`, run by `lod_all.sh`): the area's LODs are not single ydr files. They live in
  `<slod>_children.ydd` dictionaries, found through each archetype's `drawableDictionary` in `country_04_metadata_*.ytyp`
  (archetypes the ymap only names `hash_xxxxxxxx` matched by hash). Keep up-facing ground faces (a land SLOD with a hole shows
  from far away), the barn you kept, and faces within 0.6 m of a standing pole (1.5 m kept the bushes at the poles' feet).
  Check from 75 m and 120 m up, not only at ground level.
- **Cutting a mesh along a line: pick faces by extent, not by corners.** `terrain.py` picked faces with a corner near each
  edge. Long thin ground triangles that span the pool had no corner near any pool edge, were never cut, and showed as a
  "rock" sloping into the basin. Test the face's bounding box against the edge's.
- **Lower the ground under a pool's walls, not its water line.** Lower the ground to below the pool floor inside the pool rect
  + wall thickness, and bring it back up under the coping. Cut at the water's edge and the slope climbs into the open basin.
- **Collision holes after the grid cut.** Delete the hole's faces by centre only AFTER cutting the ground on the 2 m grid the
  hole sits on. Before the cut, a big face reaching into the pool keeps its centre outside and stays: ground at the corners.
- **tc_kit `SOLIDS` is global.** Door leaves are built at the origin, so they overlap one another and `cull_buried` deletes one
  leaf's faces inside another (invisible doors). Take the leaves' boxes back out right after building them
  (`n = len(TK.SOLIDS)` ... `del TK.SOLIDS[n:]`).
- **`apa_mp_h_kit_kitchen_01_a` is 4.2 m tall.** In a 3.1 m house it pokes through the ceiling into the room above. Build the
  kitchen (base run, worktop, splashback, wall units, hood, hob, sink, fridge column, island) with kit boxes instead.
- **Power lines:** a span ends on the crossarm, up to ~1.3 m from the pole's centre, so "held by a pole" needs about 2.5 m in
  plan. Spans with a free end can be re-hung onto a building wall (`wires.py`: the line from the pole through the free end,
  to an insulator `prop_telegwall_01b` 3 cm off the wall), sag scaled with the new length.
- **Decode a bought resource with its names** (CodeWalker `JenkIndex.Ensure` for every file / archetype name in the stream
  before `GetXml`), or every archetype comes out as a hash.
- Custom water physics depends on the spot: see doc 05, "Water physics is location-bound".

## 2026-11-23 (later) Graveyard round 2: facing, doors, roof, ground, lawn
- **Measure a prop's facing, don't guess it.** `tools/site_rebuild/prop_facing.py` reads the model: the tall part (backrest,
  headboard, cistern) is the back. Seats, beds, toilets, sinks and loungers in the apartment / vanilla sets face -y at heading 0,
  so a GTA heading turns that front: 0 south, 90 east, 180 north, 270 west. Beds and bedside chests have their origin AT the
  back edge (the headboard / wall side). Two seats with a low shell (`apa_mp_h_yacht_barstool_01`) measure wrong: confirm with a
  rig photo. Antonio caught dining chairs and bar stools facing away from their table.
- **Interior doors need a frame.** A bare slab in a plaster opening reads wrong (and walnut slabs read orange). Give every
  doorway side + head jambs (the head jamb closes the gap over the leaf), architraves on both faces, black levers on both
  sides, and keep the paint colour in one constant for the client's scheme.
- **A parapet "cap" must be a ring.** One plate over the whole footprint at parapet height hid the roof: from the air the roof
  had "no texture". Cap only the wall tops.
- **Ground that reads as one slab:** photo tiles carry their own cracks, which repeat as a grid over a big lot, and flat-shaded
  2 m cells make a checker from the air. Use a feature-free procedural grain (`proc_tex.py`), smooth shading, and scatter the
  character as decals (`decal.sps`): cracks, sealed cracks, alligator cracking, oil, broad wear. No square repair patches:
  they read as grey tiles. Game sunlight lifts dark greys a lot: blacktop ~0.12 linear in the texture reads right; 0.235
  read as concrete.
- **Share textures across many tiles:** reference them by name (`embedded = False`), pack the DDS files into one ytd
  (`ytd_build.ps1`, CodeWalker DDSIO) and set every archetype's `textureDictionary`. 19 tiles: zip 94 -> 83 MB.
- **Procedural grass from collision did not grow** on this desert site (GRASS_SHORT + procedural id 148): the area's own
  ground uses no procedural ids (its scrub comes from grass-instance ymaps). Don't promise game grass from a procedural id
  without a rig check. A muted olive lawn texture plus real shrub / tree props read as a yard.
- `prop_bush_ornament_01` is a topiary sculpture, not a shrub; `prop_bush_med_03` is a natural one.

## 2026-11-23 (later) Graveyard round 3: native grass, native textures, judging the ground by photo
- **Rockstar grows grass two ways.** Parks and wild ground (Mirror Park, the desert scrub) use **grass-instance batches** in
  `*_grass_*.ymap` (`GrassInstanceList`: `proc_grasses01/01b`, `proc_grassplantmix_01/02`, `proc_grassdandelion01`, ...; each blade
  has its own colour, park greens about (105,107,83)). Kept city lawns (Rockford Hills, the golf club, the Chumash houses) have
  **no blades**: a lawn texture (plus a fur shell shader). The collision under both carries procedural id 0. So "native grass"
  = our own grass ymap (`lawn_grass.py`, `grass_at.ps1` to copy a vanilla mix), contentFlags 1024, no entities. Mirror Park
  scales (0.3..0.8) read as an unmown meadow on a house lawn, and even at a third of that the park MIX (random spots, mixed
  archetypes and heights, dandelions) reads as a raggedy yard: clumps with bare ground between. A "nice yard with blades"
  (Antonio) = one fine archetype (`proc_grasses01b`) on an even 0.4 m grid with a little jitter, one short scale
  (0.20..0.26), one green (88,112,62): ~6 blades per m2, ~21k for a 3,300 m2 lawn, under 1,000 per 12 m batch.
- **Use the game's own textures for big surfaces, and pick them by looking.** `tex_scan.ps1` lists names, `tex_extract.ps1`
  pulls them (any texture: `name@dict.ytd`), `tex_sheet.py` makes a contact sheet. Then shoot a vanilla place that uses the
  texture, in the same forced light, next to ours. Graveyard's picks: roof `sc1_rsn_ns_ground_0010` (Chumash modern house,
  -3011 750: same style), lawn `ch1_10_ih_manicuredgrass01`, lot `ap1_dc_parking_tarmac_01_dark`.
- **What failed for a big lot:** `dc_parking_tarmac_01` read pale and its soft blotches showed a 3 m grid from the air;
  `cs_rsn_sl_freewaytarmac_001_drk` carries lane wheel-stripes that corrugate a lot; gravel roof ballast
  (`rsn_dc_roofgravel_001`) reads as black-and-white noise up close. Light "sun-bleach" decals made pale clouds from the air,
  and decals with specular turned cracks white in top-down sun: decals get `specularIntensityMult` 0, nothing lighter than the
  blacktop, and fewer cracks than you think (150 cracks + 60 tar seals on 1.2 ha read as a crazed lot; 80 + 20 read right).
- **Photos the client can judge ground from:** eye level in three directions, a low grazing shot, two close-ups, 10 m up, and
  straight down from 30 m and 60 m, all at forced midday. Click PLAY first: the character screen otherwise sits in every shot.
- **Vanilla roof kit** (`v_rooftop.ytyp`): `prop_aircon_m_09` (stands on the roof; `prop_aircon_s_*` hang on walls),
  `prop_solarpanel_03` (tilted, faces -y at heading 0: south), `prop_skylight_04` (flat), `prop_roofvent_05a / 10a`.
- PowerShell variables are case-insensitive: a `$y` loop variable overwrote the `-Y` parameter. A backslash in a regex path must
  be doubled (`-notmatch 'levels\\gta5'`), or `\g` throws on every entry. Give each scan its own output name.

## 2026-11-23 (later) Graveyard round 4: a paved lot that looks real = copy how Rockstar paves one
- **One flat tarmac texture + drawn cracks never reads real** (Antonio, after three tries). Rockstar's lots are a *blend*: find a lot
  you like in game, `ents_at.ps1 -X -Y -R` for its model, extract it, `shader_probe.py` for its recipe. The Harmony used-car lot
  (`cs6_03_usedlotmc`, ~1208 2719) is `terrain_cb_w_4lyr_pxm_spm`: four layers with parallax height maps (`im_concrete09a` worn
  tarmac, `im_concrete11a` alligator-cracked, `cs_rsn_sl_road_0007` old grey road, `cs_rsn_sl_desgravelstonesdirt_01` gravel),
  heightScale .03 / heightBias .015, bumpiness 1.1, specularIntensityMult .01, ~3 m repeat. Its dressing is a second mesh
  (`_d001`) of decals faded by **vertex colour 1 alpha** (0 at the rim): busted tarmac, dirt tracks, gravel, oil splats, stains, drains.
- **Which colour set picks the layer: vertex colour 2** (Sollumz "Color 2"), proven on the rig (one half of the lot forced to
  layer 0 in colour 2, the other with colour 1 red and colour 2 = layer 3: colour 2 won both, colour 1 RGB tinted nothing).
  Green picks pair (0/1) or (2/3), blue the layer inside it: layer0 (0,0), layer1 (0,1), layer2 (1,0), layer3 (1,1), blended in
  between. Paint it from smooth world-space noise; gravel only along the open rim (gravel inside reads as a dirt yard).
- **Copy Rockstar's DDS byte for byte** into your own ytd under your own names (keeps their compression; `tex_extract` with
  `name@dict.ytd`, then `shutil.copyfile` + `bpy.data.images.load`). Alpha textures are stored as `<name><name>_a` in the ytd.
- **Forced midday light bleaches every ground**: the Harmony lot itself shoots pale grey under `MS.cam`'s 13:00 EXTRASUNNY.
  Judge against a vanilla lot shot in the same light, never against the texture swatch.
- **Repeat vs grid:** Harmony's 3.1 m repeat shows a checker from 60 m up on a 1.2 ha yard; 5.5 m plus wider layer patches
  (noise 17 / 23 m) hides it and still reads right at eye level.
- **Blender loads no image by a relative path** (`..\site\...` fails with "Cannot read"): resolve output folders first. A build
  that greps Blender's output passes silently on a script error and keeps the old model; make the step fail on `Traceback`.

## Graveyard round 5 (2026-11-23): a second copy of a map building, new client logo, black fence
- **Copying part of a Rockstar model** (the pole barn lives inside cs4_02_sy_wallc): keep only faces inside the building's rect
  (every LOD), move the mesh so the origin is the rect centre at ground height, archetype `textureDictionary` = the vanilla model's
  txd (find it with `tools/site_rebuild/arch_txd.ps1`), lodDist ~300 (no LOD model of its own). Its collision is NOT in the ydr:
  it is poly boxes in the area's static .ybn (pick the newest DLC set, e.g. `lr_` over `hei_` over base); convex-hull each box,
  keep non-ground triangles, embed as a BVH composite. Verified with down-rays on the rig (roof hit). Tool: `vanilla_copy.py`.
- **Turn the copy 180 degrees about its rect** to mirror it onto the opposite fence: the real geometry is not centred in the
  survey rect, so the copy lands at the mirrored end; check with a north-up top-down shot (camera look point a hair NORTH of
  the camera position; a hair south flips the picture).
- **"Black" steel that reads brown-grey in sun**: the cause is the specular (map 0.45 x mult 0.55), not the diffuse. Matte black
  = diffuse ~0.012, spec map 0.15, specularIntensityMult 0.2, falloff 30.
- **Swapping a client logo**: keep the client's file as the single source in tex/new; every derived texture (shop panels, road
  board, posters) is generated from it by one script, and the shop step embeds it into every material that used the old logo.
- **Rect tuples**: a list mixing (x0, y0, x1, y1) and (x0, x1, y0, y1) rects silently disabled decals over a whole quarter of
  the lot; convert explicitly where the list is built.

## Graveyard round 6 (2026-11-23): parking that makes sense
- **Lay stalls round what stands there**: dump every HD entity inside the site from the BUILT stream ymaps (CodeWalker), resolve
  hashes with joaat over the survey names; mark power poles, lamp posts, gate openings and every roll-up door (MLO door entities,
  local -> world with the shop heading). Customers park OUTSIDE the yard gate (walk in by the side door), staff/finished cars
  nose to a fence, long back-in stalls for truck + gooseneck, hatched keep-clear aprons in front of roll-up doors, poles in a
  stall area get a small hatched island. Draw the plan PNG from the same data before building and send it.
- **Rockstar's parking paint**: `cls_cs3_07_newroadmarkings01..._a` (worn white / yellow strips, run along v; white u 54-86 px,
  yellow 7-39 px of 512) and `..._02_a` (arrows, point +u) in cs3_07_tg.ytd, wheelchair in `bh1_13_roadmarkings..._a`
  (bh1_14_detail.ytd); all `decal.sps`, diffuse alpha only, copied byte for byte into the lot's ytd. Lines 12-15 cm, strips
  repeat every 3 m, cut into 1 m pieces so they follow the ground, 2.7 cm over the surface (above the grime decals).
- Paint uses its own "on asphalt" test: the buildings' planning rects (NO_DECALS) are bigger than the buildings and refused
  stalls next to them.

## Graveyard round 7 (2026-11-23): brand-new blacktop
- **"Looks like it was just built, no oil"**: Rockstar's freshly laid road tarmac `cs_rsl_ps_newtarmac_001` (ch1+hi.ytd; the
  desert highways) as layer 0 of the 4-layer terrain shader, soft half-strength patches of `tun_tarmac` (tuner car meet) and
  `ap1_dc_parking_tarmac_01_dark` so the lot doesn't tile; normals `dc_parking_tarmac_01_n` / `tun_tarmac_n` (newtarmac has
  none of its own). Height maps flat (heightScale 0), no wear decals at all. Reads as fresh black asphalt in the noon light.
- **Crisp paint**: Rockstar's downtown car-park atlas `im_carparkmarkings01` - white RGBA in dt1_09_carpark_ov4+hidr.ytd
  (`..._a_bigim_carparkmarkings01_a_big`; the sc1_06 `_a_big` alone is only the mask), yellow in sc1_06_carpark+hidr.ytd. Same
  layout: line strip u 852-954 of 1024 (full v), straight arrow u 52-215 v-tail y532 -> tip y1011 (points -v), wheelchair
  x 24-439 y 16-475. Worn alternative for old lots: cs3_07 newroadmarkings (round 6).

## Villa remake lessons (Graveyard, 2026-11-23)
- **Window flicker = a sill sharing a face with the wall.** A sill box whose top sat at the opening's bottom edge (where the wall
  piece below ends) z-fought on every window. Use a frame bar INSIDE the opening instead; never two coplanar faces.
- **Glass panes need their own collision.** A `glass_pane` is a single face with no collision: players walked through every
  window and the shower glass. Add a thin colbox in the pane's plane (sliders: the fixed part only; the leaf carries its own).
- **Interior door leaves in a flat noise colour read as marble.** Use a real wood texture (oak) on leaves.
- **Removing a power pole:** take out the pole AND its insulators (radius), drop it from the pole list the wire and LOD steps
  read, and make spans that ended on it go away: re-hanging them onto the house put a cable outside the balcony glass.
- **Shot script and client id:** `tcshot.sh` takes `CL=<server id>` (`t.sh players`); with the wrong id the camera commands go
  nowhere and you get 9 screenshots of the spawn street. It now exits on CAM FAILED instead of saving junk.
- `make_conflict_check.py --ours` takes several prefixes (`jy_,c9hp_`): a map that ships our own prop pack must not list those
  files as replaced Rockstar files.
- **Never script the rig login** (`qbx_core:server:loadCharacter`), even when `tc_connect.sh`'s client-1 call happens to hit your id. It leaves the character-select overlay up ("Already loading a character"), and shots show the menu over the world. Restart the client and click PLAY with `clickwin.ps1 -X 231 -Y 1029`. (Graveyard, 2026-11-23)

## Curved building lessons (Block Boyz truck club, 2026-11-27)
- **Freeform plans:** use `tools/curved_walls/geom.py`. It builds one mitred outline in runs, forces straight chords wherever a
  leaf sits, and groups portals over facets. A smooth superellipse club (60 m) came to 60 portals.
- **The exterior soffit is drawn inside too.** Once you look out through any exit portal, the whole ext drawable renders
  (portal visibility is per entity, not clipped). An interior ceiling 3 cm under the shell's underside therefore z-fights,
  because the two interpolated grids touch. Hang the interior ceiling 15 cm under the shell.
- **The `zfight.json` scan can report false clashes between two big ring grids.** Ray-probe the blend (`scene.ray_cast`
  upward) before changing anything.
- **A finish 1 cm over a slab is a clash.** Build a deck or mezzanine as ONE solid in its top material. Rail shoes sit 5 mm into
  the floor. Floor decals need >= 1 cm steps.
- **Glass roll-up leaves:** rails go BETWEEN the stiles. Full-width rails over the stiles share their faces and flicker.
- **Arches and sculpture over a roof:** check the clearance against the roof's real thickness at its ring, not one
  conservative number. The approved line cut the shell's lip by 2.7 m.
- **Review renders of a built blend:** hide collision objects (they render opaque). Swap Sollumz materials by name for
  Principled stand-ins, and place copies of the door leaves from build.json.

## Lot + fittings lessons (Block Boyz truck club, 2026-11-27, "Build all of it")
- **tc_kit builds in a local frame and exports the exterior collision through `L2W`.** With `set_origin(0, 0, 0)` (a build
  authored at the origin, placed later by its ymap) the static ext collision (`*_ext_col.ybn`: deck, the walls' outer faces,
  the arch) came out at the WORLD origin, not at the building: its box read x -4..67, y -14..46. `set_origin` has no height,
  so set `TK.L2W = Translation((x, y, z)) @ Rotation(heading)` from the site file before `export_all`. Check every static ybn's
  BoxMin/BoxMax with `cw_xml.ps1` after a build: it must sit at the site's world coordinates.
- **A lot plan is data with checks** (`tools/site_rebuild/lot_plan_example.py`, from the club): lanes, stalls, angled
  pull-throughs (parallelograms whose feet and heads sit on the aisle and the lane), show pad, lamp posts, keep-clear hatching
  clipped to the site, all checked (on the site, off the lanes, clear of the pad, >= 4 m in plan from every KEPT power line
  span read from wires.py's reports) and drawn to a PNG for the client. The paving step paints `paint()` and the map step
  places `lights()`: nothing is placed by hand.
- **Lot lamps under a power line:** never put an 8-9 m lamp post along an edge the kept power line follows. The first plan
  put one 1.6 m under a kept span at the NE corner; the wire check caught it.
- **Rockstar textures from a named dictionary:** `tex_extract.ps1` takes `name@dict.ytd` (e.g. the city's fresh tarmac
  `cs_rsl_ps_newtarmac_001@ch1+hi.ytd`, the car-park markings atlases) next to plain names searched by path.
- **Never start a long build with `&` inside a tool call that also returns.** The `&` child kept running after the call
  "finished", a second build started, and both wrote the same folders (a test then failed on half-written XML). Use the
  harness's background run for the whole command, and kill stray `build.sh` / blender workers before a rerun.
- **Shop props for a truck club:** two-post lift `tr_prop_tr_car_lift_01a` (3.95 x 2.3 m, posts on local x), bar stool
  `bkr_prop_biker_barstool_01` (faces -y), double-arm lot lamp `prop_streetlight_04` (arms +-2.45 m on local y, 8.6 m),
  one-arm `prop_streetlight_03` (arm on local -y, 2.5 m, 8.9 m).

## Lighting, letters, fly-through lessons (Block Boyz truck club, 2026-11-27, round 2)
- **Fixture-only lighting reads right in game:** every light sits a few cm under a visible fixture (linear pendants on a 6 m grid
  in the hall, flush downlights on a 2.6 m grid in rooms, lights every 2.5-6 m along each glowing LED strip). Give the lamp face a
  3 cm gap to its housing: faces closer than that tripled the overlap-scan count.
- **A dark ceiling must be matte.** The hall ceiling (rgb .10, spec .2) showed every pendant light as a bright glossy oval on it;
  at spec .03 it is a plain dark ceiling. Keep spec low on any dark surface under many point lights.
- **Two-faced 3D letters: mind which way "right" is.** Letters stood along a curve read correctly only when the logo's +x runs
  to the READER's right: for a reader on the side of normal n (n = the along-vector a turned left), that is -a, not +a. Both sets
  read mirrored in game until swapped (and the 13 small leftover overlap flags on the letters went with it). Check one photo
  from each side before anything else.
- **The rig's test player gets screen blur / camera shake from osp_ambulance** (blood-type symptoms `DRUNK_SHAKE`, knockout
  `hud_def_blur`). Before photos or videos: the script's own full revive `TriggerClientEvent('hospital:client:Revive', id, true)`
  (what txAdmin's heal fires), then clear timecycles, shakes and post fx and reset hunger / thirst (Block Boyz `tools/bbheal.sh`).
- **c9_hud hides with `exports.c9_hud:SetVisible(false)`** (its NUI is captured by gdigrab; DisplayHud does not hide it).
  `flythrough/fly_rec.sh` does it and gives it back after.
- **Fly-through routes are checked offline FIRST, every time** (`flythrough/fly_path.py check`, world-coordinate port of the jail
  tools). Five rounds on the club's route found: a pool-room waypoint inside the curved front wall (the room is a wedge, not
  its plan rectangle), the climb onto a mezzanine cutting under it, pendants 1.2 m above the rail it had to cross, and the
  mezzanine rail's cap under a descending camera. Map free space at eye height around a tight spot
  (distance to the nearest triangle on a grid) before placing points. Register open doorways as door spots (`--doors` takes
  doors.json + your openings) or every doorway reads as a wall. A 0.9 m door's own centre line is 0.44 m from its jambs:
  pass `--door-clear 0.4` and say so in the route, never a blanket lower limit.
- **The game client may ignore CloseMainWindow and the quit dialog** (it stayed in, the player still listed). Drop it with
  `taskkill //IM FiveM_b3258_GTAProcess.exe //F` + `FiveM.exe`, then wait for the server's player list to empty before
  restarting a stream resource.

## Round 3 lessons (Block Boyz truck club, 2026-11-27): night haze, glass stair, native pool props, signs
- **Night "fog-like glow" in an MLO = rooms with no timecycle.** The club's rooms had an empty timecycleName; at 22:00 the hall
  read hazy and blown even in a still scripted shot. With `mp_heist_tuner_smshop_default` on both rooms the same scripted shot
  at 22:00 is clean (the earlier note that scripted cams skip room timecycles did not hold here: check before emulating).
  Verify in game: `GetInteriorRoomTimecycle(int, GetInteriorRoomIndexByHash(int, GetRoomKeyFromEntity(ped))) == GetHashKey(name)`.
- **Floating glass stair recipe** (Block Boyz `build.py`, after the tow yard house): frosted glass treads on one steel spine with
  a steel seat under each, glass on the open side with a black handrail, a stairs-flagged ramp collision. Seat every steel part
  1 cm INTO the glass (level faces flickered: 35 overlap flags), and run glass standoffs right through the pane as bolts with a
  2.5 cm cap (an end inside a 2 cm pane sits 1 cm from both faces: flagged).
- **Native pool props stay script-findable inside an MLO:** `prop_pooltable_3b`, `prop_pool_rack_01` (wall cue rack, back at
  local y 0, faces -y) and `sf_prop_sf_dj_desk_02a` placed as MLO entities all came back from `GetClosestObjectOfType`, so pool
  scripts that look for the table / rack work without a spawner. (Our own static archetypes do not: those are buildings.)
- **DJ desk `sf_prop_sf_dj_desk_02a`:** its working side (decks, mixer) is local +y; the DJ stands there. Heading so that +y
  points AWAY from the audience (first placement faced the hall with its back: Antonio caught it). Needs game build 2545+.
- **A flat sign quad is wound for the READER:** facing +y, the reader's right is +x (forward x up). Wound the other way the
  picture faces the wall and you see only the backing (the chapter sign came out blank).

## Replacing a whole venue (Block Boyz moved onto the Vinewood Bowl, 2026-11-27)
Antonio: "I want my MLO placed in place of the bowl ... clear it, flatten it, and then do it." The club, its 110-stall lot, loop,
show pad and lamps were lifted from Sandy Shores and refitted where the Bowl stood (blockboyz_truckclub/tools: `site_outline.py`,
`site_plan.py`, `grade.py`, `ground_col.py`, `ground.py`, `terrain.py`, `lod_cut.py`, `ground_gate.py`). What was different from
clearing an open lot:
- **Which map copy is live decides everything.** At the Bowl the Executives IPLs are on (`IsIplActive('apa_ch2_04') == true`, base
  off), so the ground scan ranks copies `apa_ > lr_ > hei_ > base` (hi@ / ma@ never ground) and `site_clear.py`'s VARIANT regex
  must include `apa_`, or the live copy keeps every seat. Ask the rig before scanning.
- **Road detection by file name misses roads.** Marlowe Dr north of y 536 has no `*roads*` collision; check by material instead:
  tarmac is collision material type 4 / 5 / 6 in CodeWalker XML (`<Materials><Item><Type value=..>`).
- **A venue's seats are box primitives with no ground under them.** Cutting + regrading Rockstar's ground leaves holes where the
  seats were. Instead cut EVERYTHING on the site and ship the site's own ground collision from the grade
  (`tools/site_rebuild/ground_col.py`: 1 m cells, TARMAC on the paved lot, GRASS_SHORT off it, one BVH child per 64 m tile).
  Faces that cross the outline are bisected along it first (bmesh `bisect_plane` per outline edge), so the kept half meets ours.
- **One lattice for grade, drawn ground and collision.** The grade is read with triangle interpolation (split on the
  (i,j)-(i+1,j+1) diagonal, not bilinear), and the drawn ground's 1 m cells and the collision's 1 m nodes both sit ON the grade's
  lattice (offset = grade origin % 1, here 0.5 m) with the same diagonal. Any mismatch (2 m collision under 1 m drawn ground,
  bilinear vs triangles, a 0.5 m shift) showed as 0.3-0.6 m float / sink on the banks.
- **"Flatten it" = a plane, not a membrane.** A least-squares membrane over a bowl left the lot at p95 18 % slope. The paved lot is
  one plane, level along the club's axis and behind it (pad, back apron, the arch's buried back foot all on one level), falling
  ~2-3 % straight out from the club's front to the road's own height at the driveway (`grade.plane`, shared with the outline step).
- **Banks: a ramp between the lot and the old ground, sized by the height to climb.** A fixed-width bank either ate the lot or
  left 5-7 m cliffs; a membrane bank left a 2.9 m lip at the outline. What worked: grow the site 10 m round the hollow into the
  hill (3 m off roads, clear of the kept mansion, stopping 2 m short of old slopes over 1.5), keep a cell paved only when its
  distance to the outline >= |old ground just outside - plane| / 1.0 + 1 m, and grade the grass as
  z = (1-t)·lot_edge + t·old_ground_at_outline with t = d_lot / (d_lot + d_outline) (both targets smoothed, or the ramp creases).
- **Rockstar's drawn ground must be cut on a ring just inside the outline too** (`terrain.py`, `site_plan.json` site_ring, 0.5 m
  in), not only on the outline + a 4 m grid: on a steep bank a 4 m triangle from the outline vertex (held at the old height) runs
  straight and stands 0.26 m above the grass just inside.
- **Far-view models: find their types in the right level folder, and cut the ground too.** `lod_extract.ps1` looked for the
  archetypes' drawable dictionaries only in `country_04` ytyps (Sandy) and found 0 of 312 at the Bowl; the area is now a site
  setting (`site.json map_area`: `cityhills_02` for Vinewood). And at a venue the "keep up-facing faces near the old ground" rule
  keeps the whole venue (seat rows, stage floors, car-park tops ARE the old ground): on the site cut everything, keep ground only
  in the margin outside, and draw the site's own ground as far as the land SLOD it replaces (ch2_lod3_s2a: 1750 m).
- **Never force a re-exported Rockstar model's textures out of it.** `terrain.py` / `lod_cut.py` / `wires.py` set every texture
  `embedded = False` (fine at Sandy). Vinewood's land models carry some textures inside the .ydr (ch2_04_land06:
  cs_rsn_tf_forest3, rn_tf_mudbank_002 + _n); dropped, those faces drew untextured: a purple-grey smear over the hill behind the
  club and grey shards across the hills, seen only in the in-game shots (every gate passed). Sollumz's import already marks which
  ones were embedded: keep its flags. Compare a vanilla and a re-exported model's `<TextureDictionary>` in CodeWalker XML.
- **Hold the bank's outer ring at the real old ground.** A smooth bank target met Rockstar's ground only at the outside nodes, so
  the first nodes inside sat up to 1.4 m off the rock faces and a retaining wall beside them (the wall's gap cells have no
  up-facing ground and were filled from its top). `grade.py` EDGE: grass nodes within 1 m of the outside are held at the raw ground.
  A cell with no up-facing collision (a wall face, a rock-ledge gap) is ground at the FOOT of the wall: fill gaps from the lowest
  neighbour, one ring at a time (`ground_scan.fill_gaps`), the same in the grade and in the gate.
- **The outline gate must allow steps that were already there.** Where the outline runs along a rock face or a retaining wall the
  old ground drops up to 2 m inside 0.5 m, which a grade sampled every 1 m cannot follow. `ground_gate.py` EDGE_STEP now fails a
  step only if it differs from the plan AND is bigger than the old ground's own drop across the same two cells.
- **Occlusion step speed:** test the site's bounding box before the point-in-polygon (PowerShell, 800-point outline, 13 occlusion
  maps): 25 min -> seconds.
- **Fit the big rectangle last.** The loop block (192.5 x 64.5 m) was re-searched (heading +-30, 2 m steps, full lot checks) after
  every outline change. Keep the search coarse and time-boxed.
- **Drawn ground off the lot comes from the venue's own land model's textures** (ch2_04_land07: cs_rsn_tf_bushgrass1a,
  cs_tf_rsn_redgrass1, dh_ch02_ground_02 + _n), same 4-layer terrain shader as the blacktop.
- Rig helpers: scripted-camera coords passed from bash into Lua natives must be floats (`$2+0.0`). The harness `/shot` came back
  blank for world shots; `winshot.ps1 -Proc FiveM_b3258_GTAProcess` works. Start the FiveM client through
  `explorer.exe <FiveM.lnk>`: `Start-Process` on the shortcut gets "should be launched directly from the shell". Files over 10 MB
  for Google Drive go by copying into `G:\My Drive\...` (Drive for desktop), not the Drive MCP upload (10 MB cap).
- **Edit Rockstar's maps from the SERVER'S game build, never from the Steam install.** Cleveland enforces b3258; the Steam
  install is newer (update.rpf 2.0 GB with mp2024_02 .. mp2026_01). Its `update.rpf\dlc_patch\mpapartment` holds 2025 copies of
  the Bowl's maps: `apa_ch2_04_long_4.ymap` 342 entities with the hill `ch2_04_land06` removed (for Rockstar's mansions, which
  bob74_ipl loads only on b3717+), `apa_ch2_04.ymap` 554 vs 569. Our cleared copies were built from those, so on b3258 the hill's
  HD model never loaded and its DISTANCE model (LOD) sat there up close, with sky showing through the faces lod_cut had removed.
  Proof by A/B on the rig: same camera, resource OFF -> `HasModelLoaded(GetHashKey('ch2_04_land06'))` true and the hill crisp;
  ON -> false and the blurry LOD. Rule: a streamed ymap replaces the game's copy by name, so its entity list and parent/LOD links
  must be the build's own.
  How: `tools/site_rebuild/game_files.ps1` (dot-source it in every step that reads the game). It leaves out the Steam
  update.rpf / update2.rpf and reads the build's pair from FiveM's own store (`FiveM.app\data\game-storage\update+update.rpf_<hash>`,
  `update+update2.rpf_<hash>`). CodeWalker fails on those ("Error in RPF7 file entry") because NG decryption picks its key from
  the FILE NAME: hard-link them into a folder as `update.rpf` / `update2.rpf` (`mklink /H`, no copy) and open those. DLC packs
  are read only if the build mounts them: the build's own `update.rpf\common\data\dlclist.xml` (b3258: 89 packs, last
  mp2024_01 / patch2024_01); it has both forms, `dlcpacks:/mpheist/` and `platform:/dlcPacks/mpBeach/`. The client log is no
  substitute (it misses packs without a content.xml). Check after the extract: every source path is a pack in the list, none of
  mp2024_02 / mp2025* / patch2025*.
- **Other things that make LODs stick up close (Cfx forum, fivem#2752), to check next if the build-match is not it:** a map file
  that overrides newer map data; broken parent/child LOD links in an edited ymap; the archetype pool limit (65,535); distance
  scaling settings.

## Blurry / far-away version of the map showing up close: check in this order (2026-11-28)
Antonio's words for it: "the low resolution version streaming", "the distance version spawning in". It is the LOD / SLOD model
drawing where the HD model should be, or an HD model drawing without its textures. Fixed at the Vinewood Bowl by the first two
steps; verified on the rig after the rebuild (`ch2_04_land06` / `land07` / `land04` all `HasModelLoaded` true, hill crisp).
1. **Which game files did the edit come from?** Every ymap / ytyp / ydr we re-ship must come from the server's game build (b3258),
   read through `tools/site_rebuild/game_files.ps1`, never the Steam install (newer). Check each extracted file's source path: no
   Steam `update\update.rpf`, no pack missing from the build's dlclist (mp2024_02, mp2025*, patch2025*). A newer copy can be
   missing HD entities the build's LOD tree still points at, so only the LOD draws.
2. **Did a re-export strip embedded textures?** Re-saved Rockstar models must keep Sollumz's `embedded` flags. Smear / grey shards
   = a texture that lived inside the .ydr was dropped.
3. **Prove it with an A/B on the rig, same camera:** resource OFF, then ON. At each step read `HasModelLoaded(GetHashKey(name))`
   for the HD models in view (names from the ymap) and shoot the view. HD false only with the resource on = our file broke it.
4. Then the other causes (Cfx forum, fivem#2752): broken parentIndex / LOD links in an edited ymap, the archetype pool limit,
   distance-scaling settings, client streaming memory (texture budget note 2026-11-10).
- **PowerShell trap met on the way:** variable names ignore case, so a dot-sourced helper's loop `$m` overwrote the caller's `$M`
  (the project folder) and grass_cut died on "Join-Path ... empty string". A dot-sourced helper prefixes all its own variables
  (game_files.ps1 uses `$gf...`).

## Sky showing through at the site edge: ground that went with a removed model (Block Boyz at the Bowl, 2026-11-28)
Seen only in the client fly-through: a light-blue strip between the new lot and Marlowe Dr's sidewalk, both sides of the driveway
(sky, so it hides at night; GetWaterHeight said no water). Cause: site_clear removes every model of the area's own family that stands
on the site, WHOLE. The Bowl's entrance model `ch2_04_vbsign01` (47 x 128 m) stood on the site but also drew the verge outside it;
with it gone nothing drew there. Every offline gate passed (collision is still there: the verge's collision is in Rockstar's ybn).
- **Find it offline:** `tools/site_rebuild/orphan_ground.py`: the up-facing faces of every cleared model (entity position + rotation;
  ymap XML stores the INVERSE quaternion: conjugate it), outside the site, minus what every kept model near the site draws (ground
  models AND road models: the road model draws the sidewalk), minus the road collision mask. Here: 3 pieces, 542 m2 (vbsign01 434,
  fur_04/05, v00, bcarpark1). vanilla_models.py lists cleared.tsv (the area's own family that site_clear removes) and cover.tsv
  (kept models within 200 m) so vanilla_extract -Ydr pulls them.
- **Fix (Antonio's pick: our ground out to the road):** site_outline.py adds the pieces to SITE after the lot is measured (the lot
  keeps its size), grown only into the seam and never onto road cells; site_plan's 3 m road check exempts those strips but still
  fails any site on the road. Gate: `orphan_ground.py --gate` after site_plan in the build: nothing may be orphaned.
- **Pin a defect from a video frame to world coords:** rebuild the same scripted camera, cast rays down on a 1-2 m grid, and keep
  the hits whose `GetScreenCoordFromWorldCoord` lands on the defect's pixels.
- **Clear the chat before recording** (`TriggerEvent('chat:clear')` on the client): the join line stays on screen otherwise.

## Street wires, a moved pole, a new pole line, road pieces and a half-sunk planter (Block Boyz at the Bowl, 2026-11-28/29)
Antonio's list after the club moved onto the Bowl: a pole floating on the lot, spans hanging from removed poles, the drive and the
road end not meeting the lot, an L of planter wall floating. All fixed in the build and checked on the rig.
- **Where the street wires live:** the area's road wires (`ch2_rdprops_w_wire_pt*`) are in a WORLD-WIDE map (`ch2_roads_long_1`,
  extents over 3 km). A box extract that skips wide maps never sees them, so the spans to removed poles stay hanging.
  `tools/site_rebuild/vanilla_extract.ps1` reads a wide map only when one of its entities stands in the box.
- **Drawing a span like Rockstar's:** the cable shader, texture dictionary `ch2_rdprops_wire`, 11 points along the sag, each point
  twice (the ribbon): normal = the wire's direction, colour B = 255 * t, texcoord (+-0.03, sag). One drawable per span, origin at
  its middle, lodDist 183 like Rockstar's. Compile the XML with `tools/site_rebuild/cw_import.ps1` (CodeWalker XmlYdr) and load each
  back as the check. Example generator: `tools/site_rebuild/powerline_bowl_example.py`.
- **Moving a pole:** remove it (site_plan POLES_GONE), place the same model at the new spot on the grade, and rebuild its spans:
  kept ends exactly where Rockstar's were; the moved ends at the same insulators, Rockstar's offsets in the old pole's frame turned
  with the line (the old yaw = the entity's stored rotation, conjugated).
- **Service drop to the building:** pick the wall the drop can reach (DROP_MAX). When the club moved, the back wall ended up 55 m
  from the bank, so the drop went to the clubhouse end wall (31 m). The bank walk must prefer a spot that CAN drop (a greedy walk
  stepped right over the only drop window and ran off the end).
- **Models that must sink skip the reach filter:** a terrain model is listed by its ORIGIN. The planter `ch2_04_vbsign02` has its
  origin 70 m off the site but a wall arm over the lot, so `vanilla_models` dropped it by REACH and the arm floated.
  Anything in SINK bypasses REACH (`vanilla_models_bowl_example.py`); terrain.py cuts it along the outward site ring.
- **Road pieces where the lot meets Rockstar's street** (`roadworks_bowl_example.py`): closed solids whose top is the least
  concave profile (upper hull, per row, sampled every 2.5 cm) over the drawn road + our grade, + LIFT. LIFT 2 cm flickered against
  the sidewalk from 20 m: use at least 5 cm. Strip fills: remove tips thinner than ~0.9 m (buffer -0.45 then +0.45), or a spike
  pokes into the verge. A flat-colour concrete at 0.50 to 0.62 read cream / white in game next to Rockstar's sidewalk; about 0.36
  sits with it.
- **Rig helper:** the harness `t.sh srv` takes Lua, not console text: `ExecuteCommand("ensure x")`.

## A round road end that matches Rockstar's street (Block Boyz at the Bowl, 2026-11-29)

- **Show concept pictures before building a new shape.** Antonio wants to pick designs: draw 2-3 options as plan views over the real
  road data (asphalt grey, lot and grass) and ask, then build the one he picks.
- **Keep it plain: blacktop to the curve.** The first build carried Rockstar's curb (im_kerbs03), gutter strip (im_road_edge_001) and
  a grass verge round the end. Antonio: get rid of all of it, "Make it blacktop to curve. The grass is not necessary, nor is the
  concrete wall". What he wants: the road's own asphalt out to the curve, and the lot's blacktop running right up to it.
- **Use the road's own asphalt, not a flat colour.** A concrete fill over the cut read as "messy, jagged, not circular". The road's
  own texture (im_road_019, embedded in the road model) on its own mapping matches. Pull embedded textures with
  `tex_extract_bowl_example.ps1 -Names "x@model.ydr"`.
- **Rockstar mirrors road asphalt about the centre line**: u runs across and grows away from the centre on both halves. Fit one
  plane per half (tell them apart by the sign of du/dy), split the new asphalt along the mirror line, and the grain carries on across
  the seam. One plane over both halves gave a 0.6 residual.
- **The curve**: carry the cut curb line straight on, then one circle tangent to both curb lines (tangent where both lines are
  equally far from where they meet). A true circle reads as "round"; a free spline did not hold one radius.
- **Height past the cut**: carry the drawn height and slope on, easing the slope to level over ~4 m. Carried straight on, a 14 % arm
  climbed 0.8 m.
- **Grade under a new road piece**: hold EVERY lattice node within 1.5 m of it (more than a 1 m cell's diagonal) 5 cm under the road,
  including nodes just outside the site. Holding only the nodes under the asphalt left 1 m cells straddling the edge and the cut
  that rose through it as jagged grass patches. The lot's blacktop (3.5 cm over the grade) then meets the asphalt 1.5 cm under it.
- **Lot up to the curve**: in site_outline, join to the lot everything inside the site within 3 m of the road end, close the
  result (grow 3 m, shrink back) so the join with the lot's edge is rounded, clip to the site, and take the end itself out.
  Closing only the lot and the end left a cusp, and then a grass bite where the 3.4 m grass strip along the next street met the
  curve.
- **Meshing**: shapely's unconstrained `triangulate` drops outline edges (cracks); cut the plan into 0.25 m squares and run
  `shapely.constrained_delaunay_triangles` per piece, then check every edge is shared by two faces run opposite ways.
- **Lot edits go where the outline is measured** (site_outline), not in site_plan (Blender imports it without shapely). Re-run the
  measurement unchanged first and confirm the output is byte-identical before changing it.

## Open blacktop to the street: trim kept models, cut the curb, colour match (Block Boyz at the Bowl, 2026-11-29)

Antonio after the round road end: "There should be no grass. Let's just make it all the way open", delete the stone wall, a hedge
along the road (he picked one of two plan concepts), the road end's colour was off, and the driveway ramp (a slab) was wrong.
All fixed and checked on the rig (shots bb_fix/r8_*).
- **Vertex colour G is the artificial ambient: set it to 0 on outdoor pieces.** Rockstar's road has Colour0 = (255, 0, x, 255).
  Our kit wrote (1, 1, 1, 1), so our asphalt lit itself and read paler / browner than the same texture on the road beside it.
  Write Colour0 = (1, 0, 1, 1) on every outdoor piece (lot_build `export(vcol1=...)`). Check the road's own values with
  `tools/site_rebuild/vcol_stats.py`.
- **Trim kept vanilla models, don't sink them** (`trim_bowl_example.py`). Sinking a planter's walls under the new grade left pale,
  stretched cut ends. Instead copy the model (same name) and delete faces: walls by texture + where their centre lies (cut at a
  cross wall, so the wall that stays ends against something), ground faces bisected on the zone's edge first. Blender's Python has
  no shapely: use site_plan's pure-Python `inpoly` / `seg_dist`. When you remove something that was sunk, check what else that
  sinking was hiding: a cross wall standing over the lot floated once the lot was graded under it.
- **The drive mouth: cut the curb out of the road model, don't lay a slab over it.** A concrete slab capped over the curb read as
  a brown box with the curb edges poking through. Delete the road model's curb faces (im_kerbs03) inside the mouth, and run the
  lot's blacktop to the gutter's foot (the drawn road surface less curb and paint, traced per row) + 15 cm. Keep the gutter: the
  asphalt's own edge kinks round a drain, the gutter's foot does not.
- **"Open to the road" zones (FRONT):** a polygon where the lot runs out to the curb instead of 3 m off the road. Subtract the
  DRAWN road (every up-facing face, curb top included), not the 0.25 m collision cells: the cells leave stair steps, and once a
  kept model's grass under them is gone they show sky behind the curb. Grade a FRONT zone as a bank (blend from the lot's plane
  to the road's own height), not on the lot's plane: where the road falls 1.5 m along the frontage, the plane stood the blacktop
  0.9 m over the curb (the ground gate's EDGE_STEP caught it).
- **A hedge piece**: a closed chamfered box along a line on the grade, Rockstar's rsn_am_hedge_02 (+ _n, _s), BUSHES collision
  (`roadworks_bowl_example.py`). The side UV must run over the real profile height including the skirt, or the leaves streak.
  Run its end over the open end of the wall it continues.
- **Rig clock**: the client's NetworkOverrideClockTime loses to Renewed-Weathersync. Set the server's
  `GlobalState.currentTime = {hour = 13, minute = 0}` and `GlobalState.freezeTime = true`, then unfreeze when done.

### Then: the whole frontage one driveway, the planter cut at his line (same day, builds r18-r24)
Antonio circled the Marlowe Dr frontage ("make this whole thing into a driveway ... remove the arrows") and drew a line on a shot:
"end the bushes and the wall and everything ... right before the asphalt begins". Seen in game on r24.
- **Hold the ground to the DRAWN road along the street edge** (`site_outline.street`, held in grade.py). Graded on a plane or on the
  collision's heights, the blacktop ran 0.20 m over to 0.12 m under the gutter. Record (x, y, z) of the drawn surface every 0.25 m
  and hold every lattice node within 1.5 m to it; settle 5 m behind. Keep the hold off ground that is not yours: it sank the
  planter's soil bed 0.5 m, and near the round end (which lies lower than the curb) it lifts the ground over the road.
- **Lap over, not under.** Curb backs and kept grass sheets have no back face. Meeting them exactly leaves hairline sky gaps; tucking
  5 cm under shows sky from the lot side. Lap 6 cm over, 1 cm proud.
- **Cover what you trim.** trim.py deletes whole faces by centre, so it runs past the mouth's ends: compute the plan of the deleted
  faces and make the lot cover all of it (two sky holes otherwise).
- **Triangulate clipped cells** (constrained Delaunay, keep triangles inside the outline). A concave cell piece as one n-gon is
  split across the outline, some triangles upside down: dark shards over the curb. Check: no triangle centre outside the outline.
- **The layer under the lot's edge must not be grass** within 1.5 m of the street: it shows as a hem.
- **A gutter strip can look like a curb** (im_road_edge_002: 0.6 m, falls 3 cm). Trim it in the mouth with the curb.
- **Cutting a kept model at a drawn line:** fit the line to world coordinates from two things on the shot you know, bisect the faces
  crossing it, delete the far side, cap each cut wall / opaque hedge with the convex hull of its vertices on the plane. Give the cap
  UVs and vertex colours: a new face has neither and draws as one flat colour.
- **Probe with triangle cross-sections, not face centres in a box:** centres miss large triangles and say nothing about profile (it
  gave a false "15 cm lip" and a wasted build). Compare with the last round's shot before blaming streaming.
- **Read the build's own exit code.** build.py prints its own BUILD_PASS early in the log; TaskStop leaves build.sh's children alive.
- **EDGE_STEP samples the outline every 0.5 m from its start,** so any outline change shifts which spots are sampled: a step missing
  from one run is not proof it is fixed. Compare the heights at the spot itself.
- **Open on r24:** the gate still fails on 5 EDGE_STEP cells (one at the planter wall's foot (917.4, 536.6), 0.21 m; the rest away
  from the frontage); small slivers at the round end's corner and tip. Not driven over with a car (collision ray-measured on r20).

## Fitting concept lots onto a vanilla shelf (Tongva vineyard survey, 2026-11-29)
Marlowe Vineyards: the block is `ch1_09b` (base + `hei_`, one model `ch1_09b_vnyrdblg` holds every building). Natural shelf at z 139-143,
about 9,100 m2. Tool: `tools/survey/lot_fit/fit_concepts_example.py` (reads `site_scan.ps1` + `heightmap.py` output).
- Rockstar's buildings have no ground collision under them, so a shelf mask has holes there: fill them (`binary_fill_holes`) and give
  those cells the shelf's level before scoring, or the fit avoids the very spot you want to build on.
- A best-flatness fit alone turns the pool side to a rock face. Limit the headings to the view (and check the gate side by eye).
- The fit rectangle is only a first answer: compare it with the shelf's AREA. A wall that follows the shelf's outline holds far more.
- Fixed coordinates in other scripts (jobs, car boosting, delivery spots) can sit inside the new lot: grep the server for the area's
  x / y and ask the buyer to do the same.

## Drift track, reskinned prop, refilled doorway (Graveyard tow yard round 14, Nov 29 2026)
- **A whole track as ONE model** (`tools/drift_track/`): tyre wall pieces, cones, kerbs, lines and tyre marks joined into one drawable with
  three LODs and its collision embedded, so 60 props cost one entity. Plan in pure Python (circles, lane, entry, pieces) with a `check()`.
- **Prove a track with a driver, not an eye:** `drift_fit.py` sweeps real car rectangles held at a drift angle along each line (seconds,
  offline); `drift_rig.lua` + `.py` then drive it in game with `SetControlNormal` and log the gap to wall and kerb, drift angle and contacts.
  `SetVehicleReduceGrip` crawls at walking pace: use a drift tune by `SetVehicleHandlingFloat` on the spawned car only. Counter-steer = point
  the wheels at the line, led by the slip rate; hold the angle on the throttle. Search tunes at random, then narrow.
- **The harness cuts eval code at about 8000 characters**: send long Lua in pieces and `load()` it. `rig_lock.sh who` can read empty for a
  moment while it is refreshed: retry before deciding the rig is not yours.
- **Reskin a Rockstar prop** (`tools/custom_props/reskin_prop_example.py`): export to CodeWalker XML, draw the new texture on the model's UVs (dump the
  UV wireframe first), write DXT1 with mips, rename the drawable, import, own archetype. Rockstar's file is untouched. Black leather needs a
  base near 16 of 255: 34 reads as dark grey in game.
- **Refilling a doorway with a copy of the wall beside it:** cut the copy in its OWN bmesh and assert its area fills the hole; measure the
  edges to the mm and the wall's bend; split every edge and drop `custom_normal` so each sheet has its own flat normal (a shared sliver
  normal of 0, 0, 0 drew a dark triangle).
- **Glowing line along the foot of the walls at night:** the interior drawable's floor ran 2 - 4 cm past the outside wall face, level with the
  plinth. A building can stand half a degree off its axes: split the floor on the real wall planes and give the outer strip to the exterior.
- `prop_extract.ps1`: named props as .ydr plus their shaders, textures, LODs.

### Same shop, after the first look in game (Nov 29 2026)
- **Interior / exterior split by the REAL wall faces.** Corner posts, door jambs and floor past the wall's outer face belong to the
  exterior drawable; split everything that crosses the face there. A strip that is black by day and pale by night is interior-lit
  geometry outside. The floor itself runs on under the wall to that face: ending it exactly at the wall's foot leaves a 1 mm line of light.
- **Replacing a window with a door:** the window's inside trim stands proud of the wall, so the hole's box misses it. Delete it by material.
- **Cleanup by a face's centre leaves wedges:** test every vertex of a long slab piece, not its centre.
- **After moving faces between the two drawables, compare triangle sets and total area before and after:** the sum must hold.
- **Rig queue** (`tools/rig_queue/`): chats share one test rig through `rig_lock.sh run NAME "WHAT" -- bash test.sh`; the turn ends itself.
  From Python on Windows a bare `bash` can be WSL's: call Git Bash by path. Cleanup must put a player that a photo camera parked 30 m up
  on the ground before unfreezing: it fell and died, and the next pictures were all the death screen.

## Vineyard estate: buildings from a plan, site built into the hill (Nov 29 2026)
Tools: `tools/estate_kit/` (buildings) and `tools/estate_kit/site/` (ground). They are examples tied to one project's paths: copy and adapt.
- **Plan as data, one engine draws it** (`plan_kit` -> `kit_bld` -> `bld_meta`): rooms, blocks and openings are plain tuples; walls, portals,
  glazing, door leaves, skirting and furniture checks all read the same plan, so a moved door moves its portal too. `furn_kit` places by the
  prop's real bounding box (dumped from b3258 with `prop_dump.ps1`) and fails the build on overlap, blocked doors or wrong facing.
- **One MLO over two rotated buildings** (workshop + barn joined by a tunnel): the second building's rooms, portals and props go through one
  frame change (`plan_works.rel`), its collision ships as a second bound of the same interior.
- **Never put dark panes behind glass to hide far-off rooms.** A drawable with a one-speck near LOD and panes as its MEDIUM LOD (from 120 m)
  reads back correctly from the .ydr, and the game still drew the panes at every distance: every window went black, and it was called fixed
  twice from the file alone. The panes are out; only a picture in game, taken close, proves glass. Far off, see-through sky is the lesser fault.
- **A door leaf fills its frame:** leaf height = clear opening minus 1 cm (kit: 2.15 opening, 5 cm head, leaf 2.09). 2.05 left a 5 cm slot of
  light over every door. Look straight at a closed door in the picture run. Garage door panes are glass too, not dark boxes.
- **Bounding boxes do not show which side is the front:** `sf_prop_sf_dj_desk_02a` and `prop_tv_flat_01` were each turned the wrong way once. Check every one-sided prop in a picture.
- **Our lights at kit strength wash out white rooms by day and glare at night:** multiply the interior lights by about 0.62, and give black
  walls a spec near 0.03 (0.2 shows a white blob under every downlight).
- **Noise textures (64 px over 4 m) read as blurred smears** on carpet and plaster. Use a photo, and scale a 1 m photo to 1 m.
- **White render needs a bluish tint** (0.985, 0.995, 1.0 at 0.9) and slate a clear blue (0.94, 1.0, 1.12 at 0.19): neutral values turn cream / tan in the sun.
- **Over 16 MiB drawables:** `tex_slim -BudgetMiB 14` right after the Blender export (DXT5 without alpha becomes DXT1, no loss); 22 -> 12.5 MiB.
- **A yard slab outlives its building.** Rockstar's yard face ran on past the new outline and hung in the air once the walls under it were
  gone. The ground gate is blind there (outside the site). Look at the site from the hill side by eye, find the strip by crossing the rays of
  two pictures (works to about 0.3 m), and take it into the outline.
- **Tarmac polygons climb banks:** cut the court where the grade is above its own level before meshing.
- **Cut the ground by the building's real outline, never the rectangle round it.** The house steps back between its gables; the rectangle's
  cut left a 6 x 3 m hole before the front doors and another at the garden doors, and every ground check skipped "inside the house".
  `site_plan.outline` uses the plan's blocks; the ground gate's `HOLE_FLOOR` needs a built floor in every cell of a cut (it found both).
  The walk test's fall at the front door was this hole and was put down to slow loading: a ped that falls IS the finding, look there first.
- **A planted fault must really remove the thing:** dropping triangles by their centre left the big floor triangles in place. Drop every
  triangle over the spot.
- **Walk probes:** wait on `HasCollisionLoadedAroundEntity` before unfreezing.
  Poll for `"result":"true"`: the harness answer itself contains `"ok":true`.
- **Added water map cells did not float a ped at this inland height** (sea control did): the pool is drawn water, 1.1 m deep with steps.

## Light gaps inside a finished club (Block Boyz, Nov 29-30 2026)
Antonio saw them in the fly-through; nobody had checked. Every MLO gets a gap gate before its first pictures, and a fly-through is
looked at frame by frame before it is reported as fine. Tool: `tools/gap_audit/club_gap_example.py` (+ `.sh`: gate and planted faults).
- **The check that worked:** the plan's rooms, door throats and stair well are the AIR; a ray from a room must meet a face turned to it
  inside that air. Whole-drawable draw rules (own room; everything once an opening is near the ray). Aim at every seam and opening edge
  with 0-4 cm offsets, not only at random. A finding counts when 3 of 4 rays 0.4 mm aside find it too (rays along a shared edge slip).
  At an outline corner look a point up on BOTH runs.
- **Prove each planted fault from a room that can see it** (a partition face belongs to one room; tested from the other side it "passed").
- **Causes found:** floors ending at the linings' inner face, so every doorway had no floor through the wall (5 cm at each outside door,
  35 cm at the zone doorways): run floors to the outer wall's inner face, meet under inner walls, add a threshold piece through the wall.
  Leaf 2.05 m in a 2.11 m frame: 7 cm slot over every door (leaf now fills its frame, its collision kept 1 cm inside). Stair hole cut in
  a top-only floor and a one-face ceiling: no sides, you see between the floors: face the well. A curved ceiling with one long straight
  edge is linear along it while the roof curves: cut that edge (and the wall tops under it) every metre. Glass to the floor with no
  bottom rail: the floor's 1 cm edge shows from outside.

## Props in mid-air, door slits, a wall patch, a lamp with no lamp (Graveyard yard round 15, Nov 30 2026)
Antonio found all of these by walking it once. Each had a gate that could have found it; none was run on that build.
- **"What stands on it" moves with it.** A table moved in round 6; the drinks fridge on it (and its 16 cans and burgers) stayed in the corner,
  0.8 m up. When a prop is moved or removed, look up everything whose bottom is at its top, and move it in the same group.
- **A desk's bbMax is not its top.** The reception desk's 10 cm rim made the laptop hang 10 cm up. Read heights off the MESH at the spot.
  Gate: `tools/furnish/prop_rest_check.py` (real meshes, feet, nearest surface under each foot; +-4 mm). Not only the reported prop: every
  prop in the rooms.
- **A fragment's (yft) vertices can hang off a moved bone** (prop_watercooler reads 25 cm low): place it by its archetype's bbMin.
- **A door's leaf is its panel, not its bounding box.** Rocky's leaf: bbox 0.986 wide, panel 0.9635 (hinges 7 mm one side, latch bolt 15 mm the
  other). Openings sized round the bbox left 2.5 cm at the hinge, 8 cm over the head, 4.4 cm between a pair. Fit the DRAWN frame to the
  panel + 3 mm and keep the frame's COLLISION clear of hinges and bolt. Gate: `tools/doors/door_gap_example.py` (every leaf, all edges, three
  planes through its thickness, `--plant 0.01` must fail).
- **Bought shells: check the doors that came with it too.** Three of the shop's original doors stood 1.5 - 2.5 cm off centre in their own
  frames: overlap one side, a slit on the other. Centre the leaf.
- **A copied piece of wall keeps the texture position of where it came from.** Corrugated ribs stepped sideways along the patch's edge. Fill
  an opening with quads whose UVs CONTINUE the neighbouring face (fit u, v as a plane over y, z from that face and evaluate it), and assert
  that the far edge agrees with the wall there (`shop_edit.py fill_wall`: step < 0.004). If the shell maps the next piece mirrored, re-map it
  as far as the next real edge (a door jamb). Check: list every face of the wall with its fitted mapping: one mapping = no seam.
- **A lamp on the outside of an outer wall must be a map entity.** "Inside the building's box" took two wall lamps (8 cm inside the box's line)
  into the MLO. An MLO entity is drawn outside only while a portal shows its room, its light shines regardless: a glow at some angles with no
  fixture. Rule by kind, not by box: outside lamps, signs and pipes are never interior entities. And a lamp whose door is gone goes with it.
- **Glows on a glossy floor at the foot of a wall** are highlights of ceiling lights in the room behind it (game lights cast no shadow through
  walls): mirror the light through the floor and see whether the spot lies on the line to the camera before hunting a fixture.
- **Checks rot when a build is forked.** `hole_grid_offline.py` / `door_swing_check.py` still carried the original yard's MLO origin: they passed
  a place 120 m away. Import the origin and heading from the build script, never type them in a check.
- **Deleting a thing from the picture leaves its collision.** The porch window the front doors replaced lost its drawn frame; the frame's
  collision stood 3 cm proud of the wall, just outside the doorway's cut box: an invisible bar 1.15 m up, felt only on the way out (a walk test in
  one direction passed). Cut drawn and solid from one rule, walk every door BOTH ways, and gate the doorway's air: rays through, along and up the
  opening against the built collision (`tools/doors/door_swing_check_example.py`, proven on the bad build: 34 rays).
- **House doors:** floors that stop at the lining's inner face leave a groove under sliders (same finding as Block Boyz): run the finish through.
- Bash tool note: a long heredoc with many quotes can fail with "unexpected EOF": write the file with the editor tool instead.

## Block Boyz, 2026-11-30: a cleared hill that comes back from a distance, a real-prop layout, a road corner
(The draw-distance part is checked offline with planted faults. The in-game test was still to come when this was written.)
- **A site cleared and re-graded still shows the OLD hill from far inside the same lot.** Rockstar's land draws in detail only 120-250 m, then
  its LOD / SLOD copies take over, and those were never cut. Two halves, both needed: (1) raise the HD land's lodDist (600), the LOD children
  under its SLODs to match (800) and the SLOD's childLodDist with it, and grow each ymap's streaming extents by the same amount, in EVERY variant
  of the ymap; (2) bisect the LOD and SLOD meshes along the site outline, delete inside, put the cut edge on the new grade and assert that
  nothing is left over the site. A LOD list that filters "terrain" out by name hides exactly these. `tools/lod_range/` (`site_clear_example.py`
  `lod_range()`, `lod_list.py`, `lod_cut.py`, `test_site_clear.py` with four planted faults).
- **Plan with the real furniture.** `tools/plan_first/example_interior_stage2/`: `life_props.ps1` extracts the models, `propkit.py` makes contact
  sheets (read each model's front off the mesh: one booth faced +y, one urinal +x), `bb_dump.py` dumps the boxes, `life.py` is ONE list the
  drawings, the build and the checks read (door clearances, walls, clashes, aisles; `--plant` proves each check), `stage2.py` renders it,
  `sheet2.py` composes the sheet with floor plans and the "not confirmed" list. Sizes from memory were wrong by a factor of three once.
- A prop that only exists in an interior's ytyp needs that ytyp in the MLO's deps, and many have no collision: test on the rig before relying on it.
- **A height sampled next to a curb can be the curb's top.** It lifted the ground 13 cm through our blacktop at the round end. Sample the lane.
- **A trimmed model leaves slivers at the trim's edge** (one gutter triangle stood alone): list what is left within 1 m of the cut's ends.

### Vineyard estate, the owner's walk-through (Nov 30 2026): what the checks had missed
- **A paved terrace is not lattice.** Paving levels written onto a 1 m height grid sag inside every cell that crosses the edge, and the
  check compared the ground with the same sagged grid, so it passed. `grade.plate()`: inside a terrace polygon the ground IS its level, to the
  edge; the land nodes within 1.45 m outside lie level with it, and along a retaining wall the land carries the low side under the paving so
  the step is inside the wall. The land's overlap under paving stops at the wall's middle (it may stand higher than the terrace).
- **Run a terrace to its building's wall and to its retaining wall's middle.** A 0.3 to 0.7 m strip of land between them is grass sloping up
  through the steps. Two terraces that meet get one level and one pattern; the height difference goes into a step at the door.
- **"Faces near a building go" must also ask whether the face is on the site.** The cut deleted faces OUTSIDE the outline within 1.5 m of the
  gatehouse: sky through the ground. Gate `OUTSIDE_HOLE`: everything Rockstar drew within 4 m outside must still be drawn.
- **What is left of a removed building outside the outline:** its slab's stone edge stood along our line (`SLAB_LEFT`), its car park paint
  ("exit only", `PAINT_LEFT`) and its signs, and its second driveway ended at our wall. Look at every access the old place had: keep it or
  give it back to grass with a kerb (`site_plan.ROADKERB`: outline to 3 cm off the road's edge, verge 8 cm over it behind a 12 cm kerb).
- **A pack's wall pieces are modelled at their hanging height** (mirror z 1.03 to 1.87): placing them by the catalogue's w / d / h hangs them a
  metre high. `hp_bounds.py` reads the real boxes; the furniture check refuses a mirror nobody can see himself in.
- **A laptop's screen faces -Y** (heading 0 relative to the desk = toward the desk's front), like everything else in furn_kit.
- **Scaled vanilla TVs looked full size in an MLO and sank into their stand.** Do not scale one; build the stand to fit it (`furn_kit.media`).
- **Mirrors:** `furn_kit.mirror()` = frame + own panel entity + mirror portal. Flags 4 (no flag stops a window reflecting black: doc 02). Cheap test of portal flags: give each mirror of one build
  different flags and shoot them all in one rig run.

## Fly-through of a multi-building estate (Vineyard Compound, 2026-11-30)
- **campath with building-local keys** (`estate_kit/fly_route.py`): write the route in each building's own (u, v) frame and check every sample
  against the built room meshes (`tris_*.npy`), furniture boxes and site props. It passed after two edits, and the in-game probe was clean first time.
- **Doors by leaf:** `OPENS` takes a JSON of `{model, at, kind, amount, near}`. A swing leaf picks its side (away from the camera), sliders
  move along their own +x, roll-ups go through the door system. MLO ytyp entity rotations are stored inverted: true heading = minus the stored one.
- **Overlays in the take:** the chat's "joined the server" line stays up (`chat:clear`), FiveM's build text and the voice label hop between the top and bottom
  right (campath_cut.py crops them; `CLEAN=0` keeps the full frame), and the ped handed back showed at the end (black is held, the tail dropped).
- **A fill rule that skips what doesn't fit can skip everything.** A 0.5 m cash shelf (stacks 0.52+) and a 6-level wine wall (gap 0.36, bottles 0.39)
  shipped bare. `furn_kit.SHELF` now refuses a shelf with fewer pieces than levels. Watch the fly-through frames for empty furniture before zipping.

### Bowl site, the finish (Block Boyz, Nov 30 2026)
- **An edge step can come from the lattice, not the land.** The gate's last five steps at the outline were our own 1 m nodes: point samples on rock
  ledges, and a street hold kept level 1.5 m out over a falling road. Fix: `grade.edge_lattice` (`tools/site_rebuild/grade_bowl_example.py`): where
  the lattice parts from Rockstar's ground at the outline by more than 0.15 m, the cell and the 8 round it are cut into 0.25 m cells that stand on
  Rockstar's own height at the outline and run into the lattice 0.75 m in; grade, collision and drawn ground read the same cells. Simulate the gate
  from the height fields first (it named the same six cells as the real gate), sample phase shifted (0, 0.1, 0.25, 0.4): a 0.5 m walk along the outline
  misses things.
- **A wall's top is not ground.** "Lowest up-facing hit" on a removed building's thin wall is its top: the finer edge drew it as a grass fin 0.9 m
  high, with every check green; only the picture showed it. `ground_scan.thin_out` (grey opening, 3 x 0.25 m) + `OUTLINE_WALL` in the gate (a thin
  wall half in, half out of the outline; proven on the old outline). Take the whole wall into the site. **Shoot every spot a ground fix touched.**
- **Snapshot the build for its queued rig turn** (copy the resource when BUILD_EXIT appears, deploy from the copy): the next build may start
  before the turn comes, and the tested files are then exactly the zipped ones (`diff -rq` deployed / snapshot / zip).
- **The buyer README goes stale silently when a map moves.** Ours still described the first site after the move. Re-read README, area text and
  the conflict checker's area whenever the site changes; compute the area from the outline.
- **Furniture checks in game:** GetClosestObjectOfType misses many fixed MLO props that are plainly drawn: judge by picture. A STOP walk at something
  thin (a 1.4 m rope) arrives because the ped steers round it: log the distance off the line (`life_rig.py` `r`).
  `TaskGoStraightToCoord`'s timeout warps the ped to the goal: read before it or make it long.
- **Roll-ups as map doors (flags 1572864, attribute 5) opened by themselves** for a truck from 14 m out on all 7 doors, one truck stopped once (cause not found), every repeat clean; a car test needs
  `SetVehicleForwardSpeed` each frame (a keys script leaves the engine off: TaskVehicleDriveToCoord never moves).
- **The game shows about twice what the Cycles drawing showed** for dark matt walls: start at half the drawing's albedo for near-black clubs.
- **After a curb is trimmed, the round end follows the carriageway's own edge** (from the gone curb's foot the edge jogged in), and blacktop on a street is
  DRAPED on the drawn road (2 cm) with fine triangles: on the 1 m lattice its edge came and went.
