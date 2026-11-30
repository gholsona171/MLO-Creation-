"""rig_queue.py: who is on the C9Test rig (local test server + game client) and who is next (Antonio, 2026-11-29: "the moment is done with
its pictures and everything, they should send an end signal and the next session should take over"). Called through rig_lock.sh.

A turn = one test (restart, join, shots, probes). First ready, first served: join the line only when the build is finished.
  run NAME "WHAT" -- CMD...   THE WAY TO TEST: waits for the turn, runs CMD, and ends the turn when CMD ends, fails or dies (the end signal)
  take NAME "WHAT"            waits for the turn and takes it (run it in the background; its exit is the go signal). End it with `done`
  try NAME "WHAT"             the turn only if it is free and nobody is ahead (RIG_TAKEN exit 0, RIG_BUSY exit 1)
  done NAME  (= drop)         the end signal: cleans the rig (camera off, clock running) and the next in line goes
  mine NAME                   exit 0 if it is NAME's turn and hands are not off; also marks NAME as active. Guard every rig step with it
  who / line                  holder (first line: its name or 'free'), then the line, then hands off
  front NAME                  Antonio said "put NAME first"        leave NAME      out of the line
  hands-off "HIS WORDS"       Antonio needs the PC: no turn starts, a running `run` is stopped. Any chat he says it to runs this
  all-clear "HIS WORDS"       he is done
Nobody is asked: on its turn a chat may close the game and restart the local server. A turn is bound to its `run` process; a `take` turn
whose chat shows no rig activity (mine / t.sh) for IDLE seconds while others wait has forgotten its end signal and is ended for it."""
import json, os, subprocess, sys, time
from pathlib import Path

HOME = Path(os.environ.get('RIG_HOME', r'C:\C9Test')); D = HOME / 'rig_queue'; STATE, MUTEX = D / 'state.json', D / 'mutex'
LOG = HOME / 'logs' / 'rig_lock.log'; ACT = HOME / 'rig.activity'       # (t.sh touches rig.activity on every call to the game)
POLL, GONE, IDLE = float(os.environ.get('RIG_POLL', 5)), float(os.environ.get('RIG_GONE', 60)), float(os.environ.get('RIG_IDLE', 600))
EMPTY = {'holder': None, 'line': [], 'hands_off': None}


def log(s):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f: f.write(time.strftime('%F %T ') + s + '\n')


def alive(pid):
    import ctypes
    k = ctypes.windll.kernel32; h = k.OpenProcess(0x1000, False, int(pid))
    if not h: return False
    c = ctypes.c_ulong(); k.GetExitCodeProcess(h, ctypes.byref(c)); k.CloseHandle(h); return c.value == 259


class Locked:
    """the state, read and written by one process at a time."""
    def __enter__(self):
        D.mkdir(parents=True, exist_ok=True); t0 = time.time()
        while True:
            try: os.mkdir(MUTEX); break
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - os.stat(MUTEX).st_mtime > 20: os.rmdir(MUTEX)      # its process died inside
                except OSError: pass
                if time.time() - t0 > 60: raise SystemExit('RIG_QUEUE_STUCK')
                time.sleep(0.05)
        try: self.s = {**EMPTY, **json.loads(STATE.read_text(encoding='utf-8'))}
        except FileNotFoundError: self.s = json.loads(json.dumps(EMPTY))
        tidy(self.s); return self.s

    def __exit__(self, *a):
        tmp = STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(self.s, indent=1), encoding='utf-8'); os.replace(tmp, STATE)
        try: os.rmdir(MUTEX)
        except OSError: pass


def tidy(s):
    now = time.time(); live = []
    for e in s['line']:
        if now - e['beat'] > GONE: log(f"{e['name']} left the line (its waiter stopped)")
        else: live.append(e)
    s['line'] = live; h = s['holder']
    if not h: return
    if h.get('pid') and not alive(h['pid']): log(f"end {h['name']}: its run process is gone"); s['holder'] = None
    elif not h.get('pid') and s['line']:
        act = max(h['beat'], ACT.stat().st_mtime if ACT.exists() else 0)
        if now - act > IDLE: log(f"end {h['name']}: no rig activity for {IDLE:.0f} s, no end signal"); s['holder'] = None


def queue(s, name, what):
    for e in s['line']:
        if e['name'] == name: e['beat'] = time.time(); e['what'] = what; return
    s['line'].append({'name': name, 'what': what, 'at': time.strftime('%H:%M:%S'), 'beat': time.time()}); log(f'line {name}: {what}')


def grab(name, what, pid=None, join=True):
    """True when the turn is now NAME's."""
    with Locked() as s:
        h = s['holder']
        if h and h['name'] == name and not pid: h['beat'] = time.time(); return True
        if join: queue(s, name, what)
        first = s['line'][0]['name'] if s['line'] else name
        if h or s['hands_off'] or first != name: return False
        s['line'] = [e for e in s['line'] if e['name'] != name]
        s['holder'] = {'name': name, 'what': what, 'since': time.strftime('%F %T'), 'beat': time.time(), 'pid': pid}
        log(f'take {name}: {what}'); return True


def clean():
    """the rig as the next test expects it (best effort): no scripted camera, the player free and visible, the clock running."""
    if os.environ.get('RIG_HOME') or not (HOME / 't.sh').exists(): return
    def t(*a):
        try: return subprocess.run([r'C:\Program Files\Git\bin\bash.exe', 't.sh', *a], cwd=HOME, capture_output=True, text=True, timeout=25, stdin=subprocess.DEVNULL).stdout
        except Exception: return ''
    try: ids = json.loads(t('srv', "GlobalState.freezeTime=false return table.concat(GetPlayers(),',')"))['result'].split(',')
    except Exception: return
    for i in filter(None, ids):
        t('cl', i, "_G.__camrun=-1 if _G.__tccam then DestroyCam(_G.__tccam,false) _G.__tccam=nil end RenderScriptCams(false,false,0,true,true) ClearFocus() "
          "if _G.__drift_veh then DeleteEntity(_G.__drift_veh) _G.__drift_veh=nil end local p=PlayerPedId() local c=GetEntityCoords(p) local ok,z=GetGroundZFor_3dCoord(c.x,c.y,c.z+1.0,false) "
          "if ok and c.z-z>2.5 and not IsPedInAnyVehicle(p,false) then SetEntityCoords(p,c.x,c.y,z,false,false,false,false) end "   # (bbcam parks it 30 m up: it fell and died)
          "FreezeEntityPosition(p,false) SetEntityVisible(p,true) "
          "SetEntityCollision(p,true,true) SetEntityInvincible(p,false) DisplayRadar(true) return 1", '5')


def end(name):
    with Locked() as s:
        h = s['holder']
        if not h or h['name'] != name: print(f"RIG_NOT_YOURS (held by: {h['name'] if h else 'nobody'})"); return 1
    clean()
    with Locked() as s:
        if s['holder'] and s['holder']['name'] == name: s['holder'] = None
        nxt = s['line'][0]['name'] if s['line'] else 'nobody'
    log(f'end {name}'); print(f'RIG_DROPPED, next: {nxt}'); return 0


def wait(name, what, pid=None):
    told = False
    while not grab(name, what, pid):
        if not told: show(); told = True
        time.sleep(POLL)
    print(f'RIG_TAKEN by {name}', flush=True)


def run(name, what, cmd):
    wait(name, what, os.getpid()); rc = 1
    if cmd[0] == 'bash': cmd = ['C:/Program Files/Git/bin/bash.exe', *cmd[1:]]           # (a bare bash from Python can be WSL's)
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL)
    try:
        while p.poll() is None:
            time.sleep(1)
            with Locked() as s: stop = s['hands_off'] or not s['holder'] or s['holder']['name'] != name
            if stop: print('RIG_STOPPED: hands off'); subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True); break
        rc = p.wait()
    finally:
        if p.poll() is None: subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        end(name)
    return rc


def show():
    with Locked() as s:
        h = s['holder']
        print('\n'.join((h['name'], h['since'], h['what'])) if h else 'free')
        for k, e in enumerate(s['line'], 1): print(f"  next {k}: {e['name']} since {e['at']}: {e['what']}")
        if s['hands_off']: print(f"  HANDS OFF since {s['hands_off']['at']}: {s['hands_off']['words']}")


def main(a):
    c, n = (a + [''])[0], a[1] if len(a) > 1 else ''; what = a[2] if len(a) > 2 else ''
    if c in ('who', 'line'): show(); return 0
    if c == 'all-clear':
        with Locked() as s: s['hands_off'] = None
        log(f'all clear: {n}'); print('ALL_CLEAR'); return 0
    if not n: print(__doc__); return 2
    if c == 'run' and '--' in a and a.index('--') < len(a) - 1: return run(n, what if what != '--' else '', a[a.index('--') + 1:])
    if c == 'take': wait(n, what); return 0
    if c == 'try':
        if grab(n, what, join=False): print(f'RIG_TAKEN by {n}'); return 0
        print('RIG_BUSY'); show(); return 1
    if c in ('done', 'drop'): return end(n)
    if c == 'mine':
        with Locked() as s:
            ok = bool(s['holder']) and s['holder']['name'] == n and not s['hands_off']
            if ok: s['holder']['beat'] = time.time()
        if not ok: print('RIG_NOT_YOURS')
        return 0 if ok else 1
    if c in ('front', 'leave'):
        with Locked() as s:
            e = [x for x in s['line'] if x['name'] == n]; s['line'] = (e if c == 'front' else []) + [x for x in s['line'] if x['name'] != n]
        log(f'{c} {n}'); show(); return 0 if e else 1
    if c == 'hands-off':
        with Locked() as s: s['hands_off'] = {'words': n, 'at': time.strftime('%H:%M:%S')}
        log(f'hands off: {n}'); show(); return 0
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
