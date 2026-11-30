# 15 · Plan first: how every new build is researched and planned

Antonio, 2026-11-29, about the vineyard estate chat: "That was phenomenal. We need to make sure that that is how everything is done
and planned moving forward." This is what that chat did, written as the standard. He picked every rule marked **(Antonio)** himself.

**Applies to (Antonio):** every new MLO, map, interior, room, feature and script. On builds already in progress: only new parts and
redesigns. **Fixes with no design choice go straight through.** A new look or shape inside a fix still gets 2-3 concept pictures first.

**Two stops for his OK (Antonio):** (1) he or the client picks the concept, (2) he OKs the design drawn on the real land. After the
second OK the chat builds and tests to the end without asking again, and asks before anything goes to a client.

Files for each step: `tools/plan_first/` (question lists, contract and helper templates, the estate's own planning scripts).

## The steps for an MLO or map
1. **Read before asking.** `git pull`, this doc, the docs for the job, the code of the closest finished build. Never ask what they answer.
2. **Ask.** Cards to Antonio: what, where, which server, must-haves, reference pictures. For a client: `CLIENT_QUESTIONS_MLO.txt`, ready
   to paste. Antonio sends it, not the chat.
3. **Research.** Four searches at least: the type of place, its special rooms, the client's style, the best creators of that type. Then
   open the release threads and LOOK at the interior pictures; listing text is not enough. A page behind a bot check is skipped.
   Write down what makes them feel alive, as rules to build by. For the estate: slatted ceilings, LED strips and one statement light per
   main room; outdoor rooms, not empty lawn; things left out (fruit, knives, set tables, objects on shelves); one focal point per room;
   extra spaces (cinema, studio, gym, spa). Ideas are fair to borrow, never another creator's layout or files. Report what was seen in
   pictures and what only in listing text, with links.
4. **Three concepts**, truly different from each other (estate: house round a pool / two levels on a slope / three buildings in a wall).
   Each is DATA first (`data.py`: blocks, rooms, doors per floor) with a check that no rooms overlap and every room has a door and can
   be reached on foot, then rendered by day, dusk and from the street, then a floor plan of every level with furniture. Look at every
   render and fix it before sending. Each sheet says what it needs: land, cars, where the hidden rooms are. Name a recommendation.
   **Concepts come before the fit to the land (Antonio: same order as that chat).** Say on the sheet that the site is not known yet, what
   each concept needs from it, and that the fit can change the recommendation (there it did: C was recommended, A fitted best).
5. **STOP 1: the pick.** He shows the client; the chat sends nothing.
6. **Survey the real land, read-only** (doc 12): every game file of the block from the server's build (3258), heights off the collision,
   roads, trees, what must go, which copy is live (ask the game), other maps sold for that spot, scripts that use it. The survey can run
   before the pick when the place is known. Nobody has to own the place yet: reading is free, building waits for the owner's OK.
7. **Fit every concept to the land with numbers** (`site_fit.py`, doc 12): every heading, small steps; deepest dig, highest fill, what it
   covers. Draw them on the real ground in one picture. If the recommendation no longer holds, say so.
8. **Design it INTO the land.** "I don't want that fake on top of the ground feel build it into the location." No flat plate, no skirt
   wall. One script is the only source of the layout (`site_design.py`): each building at its own natural level, dug into the hill or
   stepped with the slope; one graded surface; old driveways and car parks reused; walls that follow the ground and end in the rock. It
   checks itself: nothing touches, nothing on the road, cut and fill in m3, deepest cut, highest fill.
   A rejected version is deleted, script and pictures, and drawn again from the land up (no patchwork).
9. **Draw it**: three or more views from where a player stands, plus **cut-through sections** showing the ground before and after. List
   what changed from the concept that was picked and **what is not confirmed yet** (owner's OK, swimmable pool, live copy).
10. **STOP 2: OK on those drawings.** Then build to the end.

## Building and testing after the second OK (Antonio: part of the standard)
11. **Test first what could change the design** on the rig: live copies, site pictures, and anything risky (there: a swimmable pool
    failed, so it became a wade pool before anything was modelled).
12. **Write the contract** (`DESIGN_CONTRACT_TEMPLATE.md`): what the approval fixed, the facts found, which part owns which files, the one
    place heights come from.
13. **Helpers only with that contract (Antonio).** Each one gets the files it owns, the checks its work must pass, the rules (no patchwork,
    read the playbook, no rig) and what to report: `HELPER_BRIEF_TEMPLATE.md`. The chat reruns their checks itself; a helper's report is
    not proof. One writer per file. Without a contract, the chat builds it all.
14. **Rooms as data** (`tools/estate_kit/`): the plan feeds the walls, portals, furniture and checks, so they cannot disagree. Furniture
    is checked against the game build's own list of models: exists, fits, blocks no door, overlaps nothing.
15. **Checks that must pass, and checks that are proven.** Every check is proven on planted faults. If a check has to change, run the
    planted faults again before trusting it (the estate's ground check was changed after a failure; its 12 planted faults were all still
    caught). Never loosen a check just to get a pass.
16. **One rig turn through the queue**: a picture of every room and the grounds (the estate: 53), walk test through doors, stairs and
    hidden ways. Look at all of them, list every fault, fix each **at its source**, rebuild from the top, shoot again.
17. **Ship** per doc 10. Lessons and new tools go into this repo the same day.

## The same steps for a script (Antonio)
The feature-list rule in the global CLAUDE.md stays; this adds the questions and the second stop.
1. Read the playbook and the server it goes on: framework, inventory, target, dispatch, doors, MLOs, what it replaces.
2. Ask: cards to Antonio, `CLIENT_QUESTIONS_SCRIPT.txt` for a client.
3. Research every notable script for that job. Look at their videos and screens, not just the text. Ideas only; we write our own code.
4. Feature list with empty Pick boxes. **STOP 1: his picks.**
5. Design it on the real server: screens as pictures, each step a player takes, where each part ties into what the server runs, what is
   not confirmed. Anything risky is tried on the rig first. **STOP 2: OK on that.**
6. Contract, build only what was picked, proven checks, test on the rig as a player would use it, fix at source, ship.

## What went wrong there, so it is not repeated
- **Prices were made up** (full builds from $750, then $300) with payment terms nobody gave. Ask Antonio for his price first; never invent
  terms.
- **The first site version was a flat plate** laid over the hill. Step 8 exists because of it.
- **The first survey read the Steam game files**; the server runs build 3258. Read 3258 from the start.
- **Too many question cards tire him**; he closed some. Ask what only he can answer, all at once, then work.
- **Offline passes did not see** wrong colours, see-through far windows, a TV facing away or tarmac climbing a bank. Only the pictures did.
