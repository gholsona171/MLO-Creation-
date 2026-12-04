# Test rig helpers (C:\C9Test)

The scripts every build's rig test calls. The working copies live in `C:\C9Test` (and `C:\C9Test\tools` for
`mirror_cleveland.py`); these are the saved copies. When one changes there, copy it here in the same turn.

| File | What it does |
|---|---|
| `c9_testharness/` | The rig-only server resource behind `t.sh` (`[localtest]` on the rig). HTTP eval / console / screenshot endpoints on 127.0.0.1 |
| `t.sh` | `srv '<lua>'`, `cl <player> '<lua>'`, `cmd`, `con`, `shot`, `players`: talk to the running game through the harness |
| `gshot.sh` | Screenshot of the game window to a PNG |
| `bbcam.sh` | Scripted camera still: `bash bbcam.sh name cx cy cz lx ly lz [fov]` (HR=hour, WAIT=seconds) |
| `rec.sh` | `start <name> [cl2]` / `stop`: record the FiveM window with ffmpeg |
| `restart-all.sh`, `Start-C9Test.ps1`, `Stop-C9Test.ps1`, `connect-both.sh`, `login-chars.sh` | Full restart of the local server and both clients (log in by clicking PLAY on the rig) |
| `mirror_cleveland.py` | Make the rig match the Cleveland-RP repo (copy, server.local.cfg without live secrets, SQL import). `--no-pull` after a local commit |

The rig queue that every test goes through is `../rig_queue/`.
