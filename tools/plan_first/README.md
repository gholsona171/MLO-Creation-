# Plan first: the files for docs/15-plan-first.md

| File | Step | What it is |
|---|---|---|
| `CLIENT_QUESTIONS_MLO.txt` | 2 | Question list for a client's property, ready to paste (Antonio sends it) |
| `CLIENT_QUESTIONS_SCRIPT.txt` | 2 (script) | The same for a script |
| `DESIGN_CONTRACT_TEMPLATE.md` | 12 | What the approval fixed, facts, who owns which files |
| `HELPER_BRIEF_TEMPLATE.md` | 13 | What a helper is given and must give back |
| `example_vineyard/` | 4, 6-9, 12 | The estate's own planning scripts. Copy and change; every number in them is that site |

`example_interior_life/`: the same step for dressing a finished shell (Block Boyz): three furnishing concepts as checked data (doors, lanes, lifts kept
clear), rendered inside the BUILT .blend with Cycles, phone sheet with both floors. Run data.py, render.py, plans.py.

## `example_vineyard/` (run order; in the project they sat in `concepts/` and `tools/`, beside `survey/`)
| Script | In the project | What it does |
|---|---|---|
| `data.py` | concepts/ | Three concepts as data + check (overlap, doors, every room reachable): `CONCEPT_PASS` |
| `render.py` | concepts/ | Blender: one concept, day / dusk / front |
| `plans.py` | concepts/ | Floor plans with furniture + one phone sheet per concept |
| `site_plot.py` | tools/ | Draws the surveyed ground (`survey/heightmap_1m.npz` from `tools/survey/lot_fit/heightmap.py`) |
| `site_fit.py`, then `tools/survey/lot_fit/fit_concepts_example.py` | tools/ | Every concept on the land, every heading, with dig and fill |
| `fit_c.py` | tools/ | The picked concept moved as one piece (this was the flat version's fit: a start, not the design) |
| `site_design.py` | tools/ | **The only source of the layout**: pieces at their own levels, one graded ground, self-check: `SITE_DESIGN_PASS` |
| `site_paint.py`, `site_render.py` | tools/ | The ground painted and the design rendered into it, from the gate, the vines, the east |
| `site_sections.py` | tools/ | Cut-through sections, ground before and after |
| `design_contract.md` | docs/ | The estate's contract, as an example of the template |

Building from the plan: `tools/estate_kit/` (rooms as data, furniture checks, rig views, walk test).
