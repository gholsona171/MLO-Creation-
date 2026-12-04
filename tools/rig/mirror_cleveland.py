# Makes the test rig (C:\C9Test\live) match the Cleveland RP server (repo gholsona171/Cleveland-RP, clone
# C:\C9Test\export\Cleveland-RP). Antonio, Nov 8 2026: "Our local test server should reflect the Cleveland server at all times."
#
#   py -3 C:\C9Test\tools\mirror_cleveland.py            pull the repo, copy it onto the rig, rebuild server.local.cfg, import the SQL
#   py -3 C:\C9Test\tools\mirror_cleveland.py --no-pull  same, from the clone as it is (use right after a local commit)
#
# What it does:
# 1. git pull --ff-only in the clone (unless --no-pull).
# 2. Copies every repo file under resources/ plus the root cfg files and logo onto the rig. A rig file that is about to be
#    overwritten with different content is first saved to C:\C9Test\backups\mirror-<time>\.
# 2b. Deletes from the rig only the files this tool copied last time that are gone from the clone now. The list of last run's
#    files is mirror_cleveland.files.txt next to this script; before it exists (first run), only deletions not yet committed
#    in the clone count. Removed files are saved to the same backup folder first. Files the tool never copied (VPS-only game
#    files, [maps], the rig's own test resources) are never touched. Nov 9 2026: a client file removed from r14-evidence stayed
#    on the rig and kept loading.
# 2c. Lays C:\C9Test\rig_overrides\ (same layout as the repo) over the rig: rig-only copies of tracked files that must differ
#    from what the VPS gets. Today: the merged map files the 17mov car wash shares with justice_center, which runs on the rig
#    but is OFF on Cleveland (the repo holds the production merge without it). README.txt there lists each file and why.
# 3. Rebuilds server.local.cfg from the repo's server.cfg: 127.0.0.1 only, not listed, the rig's own key (license.local.cfg),
#    the local database c9test, every token / key / secret line (except RIG_KEEP) and secrets.cfg removed, then the LOCAL block below.
# 4. Imports sql/clevelandrp.sql into c9test (CREATE IF NOT EXISTS + INSERT IGNORE, safe to run again).
# It never restarts the server: take the rig lock and restart yourself. It prints counts only, never values.
import argparse, datetime, filecmp, re, shutil, subprocess, sys
from pathlib import Path

REPO = Path(r"C:\C9Test\export\Cleveland-RP")
RIG = Path(r"C:\C9Test\live")
BACKUPS = Path(r"C:\C9Test\backups")
MARIADB = Path(r"C:\C9Test\db\mariadb-11.4.4-winx64\bin\mariadb.exe")
ROOT_FILES = ["ox.cfg", "permissions.cfg", "voice.cfg", "misc.cfg", "logo.png"]
SKIP_DIRS = {".git"}
# Resources the rig builds itself (newer than the repo copy): never copied from or deleted by the mirror.
# Nov 12 2026: the repo's Nov 8 justice_center (OFF on Cleveland) overwrote the rig's fresh build (24 rooms instead of 30).
RIG_BUILT = []   # Nov 12 2026: emptied, justice_center is ON at Cleveland and the repo copy is the current build


def rig_built(parts):
    return any(tuple(parts[:len(r)]) == r for r in RIG_BUILT)
STATE = Path(__file__).with_name("mirror_cleveland.files.txt")
OVERRIDES = Path(r"C:\C9Test\rig_overrides")
MYSQL_LOCAL = 'set mysql_connection_string "mysql://root@127.0.0.1:3306/c9test?charset=utf8mb4"'

# Rig-only lines, appended after the server's own cfg.
LOCAL = """# [local test] operator harness (127.0.0.1 only)
ensure c9_minigames   # [local test] not on the Cleveland server
ensure c9_testharness
ensure c9_animscan
ensure c9_testctl
ensure brnx_bridge      # [local test] Antonio 2026-11-11: live reference for the Justice Center courthouse interior ONLY. Never in the repo / VPS (crashed outside it)
ensure brnx_courthouse  # [local test] same: BrunX Courthouse kept on the rig as the reference while the Justice Center interior is built
add_ace resource.c9_testctl command allow
add_ace resource.c9_testharness command allow
# Antonio (this PC's FiveM license) is C9_Admin superadmin on the test rig only (noclip, spawn cars, etc.)
add_ace identifier.license:99354805ea758e0f8a64edacf3fbe2751a2d695c c9_admin.superadmin allow
ensure tc_tv               # [local test] Antonio 2026-11-29: the rig runs the LATEST Senora yard (graveyard_towyard + its TVs, from the
ensure graveyard_towyard   #   Graveyard Drive zip, kept in resources/[localtest], not in the repo) instead of the archived rocky_shop8_junkyard
"""
# Server cfg resources the rig does NOT start (RIG_OFF, name -> why): commented out in server.local.cfg.
RIG_OFF = {"rocky_shop8_junkyard": "archived old Senora yard; the rig runs graveyard_towyard (LOCAL block), Antonio 2026-11-29"}

SECRET = re.compile(r"^\s*(set[rs]?\s+)?(sv_playersToken|steam_webApiKey|sv_tebexSecret|vote_token|SCREENSHOT_TOKEN|"
                    r"FIVEMANAGE_\w+|fivemanage:key|yseriesApiKey\w*|c9_admin_discord_token|"
                    r"\S*(token|apikey|api_key|secret|webhook)\S*)\s", re.I)
# Antonio, Nov 16 2026: "add the keys to the test server". Keys the rig keeps from the repo server.cfg. Never sv_tebexSecret
# (the rig would claim store purchases meant for live) or sv_playersToken (the live server's listing).
RIG_KEEP = {"FIVEMANAGE_MEDIA_API_KEY", "vote_token"}


def pull():
    r = subprocess.run(["git", "-C", str(REPO), "pull", "--ff-only", "-q"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("git pull failed:\n" + r.stderr.strip())
    head = subprocess.run(["git", "-C", str(REPO), "log", "-1", "--format=%h %s"], capture_output=True, text=True).stdout.strip()
    print(f"repo at {head[:100]}")


def repo_files():
    for p in (REPO / "resources").rglob("*"):
        if p.is_file() and not SKIP_DIRS.intersection(p.relative_to(REPO).parts) and not rig_built(p.relative_to(REPO).parts):
            yield p
    for name in ROOT_FILES:
        if (REPO / name).is_file():
            yield REPO / name


def uncommitted_deletions():
    r = subprocess.run(["git", "-C", str(REPO), "-c", "core.quotepath=off", "diff", "--name-only", "--diff-filter=D", "HEAD"],
                       capture_output=True, text=True, encoding="utf-8")
    return {l.strip() for l in r.stdout.splitlines() if l.strip()}


def mirrored_path(rel):
    parts = Path(rel).parts
    return bool(parts) and (parts[0] == "resources" or rel in ROOT_FILES) and not SKIP_DIRS.intersection(parts) and not rig_built(parts)


def delete_removed(current, backup):
    before = set(STATE.read_text(encoding="utf-8").splitlines()) if STATE.is_file() else uncommitted_deletions()
    gone = 0
    for rel in sorted(before - current):
        dst = RIG / rel
        if mirrored_path(rel) and dst.is_file():
            keep = backup / rel
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), str(keep))
            gone += 1
    STATE.write_text("\n".join(sorted(current)), encoding="utf-8")
    print(f"files removed from the rig (gone from the clone): {gone}" + (f", saved in {backup}" if gone else ""))


def copy_onto_rig():
    backup = BACKUPS / ("mirror-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    new = changed = same = 0
    current = set()
    for src in repo_files():
        current.add(src.relative_to(REPO).as_posix())
        rel = src.relative_to(REPO)
        dst = RIG / rel
        if dst.is_file():
            if dst.stat().st_size == src.stat().st_size and filecmp.cmp(src, dst, shallow=False):
                same += 1
                continue
            keep = backup / rel
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst, keep)
            changed += 1
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            new += 1
        shutil.copy2(src, dst)
    print(f"files: {new} new, {changed} updated (old copies in {backup if changed else 'none'}), {same} already the same")
    delete_removed(current, backup)
    apply_overrides()


def apply_overrides():
    n = 0
    if OVERRIDES.is_dir():
        for src in OVERRIDES.rglob("*"):
            if src.is_file() and src.name != "README.txt":
                dst = RIG / src.relative_to(OVERRIDES)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                n += 1
    print(f"rig overrides applied: {n} (from {OVERRIDES})")


def build_local_cfg():
    src = (REPO / "server.cfg").read_text(encoding="utf-8-sig").splitlines()
    out = ["# LOCAL TEST COPY generated by C:\\C9Test\\tools\\mirror_cleveland.py from the Cleveland-RP server.cfg.",
           "# Never used on the VPS, never pushed. Edit server.cfg in the repo, then run the tool again.",
           'sv_master1 ""', 'sv_endpoints "127.0.0.1:30120"']
    removed = kept = 0
    for line in src:
        s = line.strip()
        if s.startswith("endpoint_add_tcp"): out.append('endpoint_add_tcp "127.0.0.1:30120"'); continue
        if s.startswith("endpoint_add_udp"): out.append('endpoint_add_udp "127.0.0.1:30120"'); continue
        if s.startswith("sv_maxclients"): out.append("sv_maxclients 4"); continue
        if s.startswith("sv_licenseKey"): out.append("exec license.local.cfg"); removed += 1; continue
        if s.startswith("sv_hostname"): out.append('sv_hostname "C9 LOCAL TEST (not public)"'); continue
        if s.startswith("sv_master1"): continue
        if re.match(r"sets\s+(banner_\w+|activitypubFeed)\b", s): out.append("# [local test] sets line removed"); continue
        if s.startswith("set mysql_connection_string"): out.append(MYSQL_LOCAL); continue
        if re.match(r"exec\s+secrets\.cfg", s): out.append("# [local test] exec line removed"); continue
        if re.match(r"ensure\s+cfx-vote-plugin", s): out.append("# [local test] ensure line removed"); continue
        m = re.match(r"ensure\s+(\S+)", s)
        if m and m.group(1) in RIG_OFF: out.append(f"# [local test] off: {line.strip()}   ({RIG_OFF[m.group(1)]})"); continue
        if re.match(r"set\s+ox:logger\b", s): out.append('set ox:logger ""'); continue
        m = SECRET.match(line)
        if m and not s.startswith("#") and m.group(2) in RIG_KEEP:
            out.append(line); kept += 1; continue
        if m and not s.startswith("#"):
            out.append(f"# [local test] secret removed: {m.group(2)}"); removed += 1; continue
        out.append(line)
    if not any(l.startswith("exec license.local.cfg") for l in out):
        out.insert(4, "exec license.local.cfg")
    out += ["", LOCAL]
    (RIG / "server.local.cfg").write_text("\n".join(out), encoding="utf-8")
    print(f"server.local.cfg: {len(out)} lines, {removed} key/secret lines replaced, {kept} kept for the rig")


def import_sql():
    sql = REPO / "sql" / "clevelandrp.sql"
    with sql.open("rb") as f:
        r = subprocess.run([str(MARIADB), "-u", "root", "-h", "127.0.0.1", "-P", "3306", "c9test"], stdin=f,
                           capture_output=True)
    if r.returncode != 0:
        sys.exit("SQL import failed:\n" + r.stderr.decode(errors="replace")[:600])
    n = subprocess.run([str(MARIADB), "-u", "root", "-h", "127.0.0.1", "-P", "3306", "-N", "-e",
                        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='c9test'"],
                       capture_output=True, text=True).stdout.strip()
    print(f"database c9test: import ok, {n} tables")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pull", action="store_true")
    a = ap.parse_args()
    if not a.no_pull:
        pull()
    copy_onto_rig()
    build_local_cfg()
    import_sql()
    print("done. Restart the rig (rig lock first) to load it.")
