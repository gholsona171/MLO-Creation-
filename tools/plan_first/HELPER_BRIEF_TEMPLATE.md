You are the "<part>" in <path to the contract>. Read it and the playbook docs it names first.

- **Build:** <scope, item by item>.
- **Your files:** <paths>. Edit nothing else; report a needed change to <shared file> instead of making it.
- **Start from:** <the finished build's scripts to port>. Game files: build 3258 only.
- **Rules:** No patchwork: redo = delete what was built for it and rebuild it clean from source; never layer fixes. Do not touch the rig,
  git, or anything outside the project. Ask before deleting anything you did not make.
- **Checks you must pass:** <list, with their PASS lines>, proven on planted faults. Never loosen a check to get a pass. Render it and
  look at it.
- **Machine:** at most <n> Blender runs at once; anything over 2 minutes in the background.
- **Give back:** what passes (numbers), what does not, what you changed that others should know, what is left, files written.
