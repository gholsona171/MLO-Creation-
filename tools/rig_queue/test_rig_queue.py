"""Tests of rig_queue.py in a scratch folder (never the real rig). Run: py -3 test_rig_queue.py"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

H = tempfile.mkdtemp(); Q = str(Path(__file__).with_name('rig_queue.py'))
ENV = {**os.environ, 'RIG_HOME': H, 'RIG_POLL': '0.2', 'RIG_GONE': '3', 'RIG_IDLE': '3'}
def q(*a): return subprocess.run([sys.executable, Q, *a], env=ENV, capture_output=True, text=True, timeout=40)
def bg(*a): return subprocess.Popen([sys.executable, Q, *a], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
def who(): return q('who').stdout.split('\n')[0]
def until(f, s=10):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(.1)
    return False
PY = sys.executable

assert who() == 'free'
assert q('try', 'a', 'x').returncode == 0 and who() == 'a' and q('mine', 'a').returncode == 0 and q('mine', 'b').returncode == 1
assert q('try', 'b', 'x').returncode == 1 and q('drop', 'b').returncode == 1
b = bg('take', 'b', 'second'); assert until(lambda: 'next 1: b' in q('who').stdout)
c = bg('take', 'c', 'third'); assert until(lambda: 'next 2: c' in q('who').stdout)
q('mine', 'a'); assert q('done', 'a').stdout.startswith('RIG_DROPPED, next: b'); assert b.wait(5) == 0 and who() == 'b'          # the end signal -> next goes
assert q('try', 'd', 'jump').returncode == 1
q('done', 'b'); assert c.wait(5) == 0 and who() == 'c'; q('done', 'c'); print('order ok')

r = bg('run', 'a', 'shots', '--', PY, '-c', 'import time;time.sleep(1)'); assert until(lambda: who() == 'a')
b = bg('take', 'b', 'after'); assert r.wait(8) == 0 and b.wait(5) == 0 and who() == 'b'; q('done', 'b'); print('run ends itself ok')
r = bg('run', 'a', 'fails', '--', PY, '-c', 'raise SystemExit(3)'); assert r.wait(8) == 3 and who() == 'free'; print('failed run ends itself ok')
r = bg('run', 'a', 'git bash', '--', 'bash', '-c', 'uname -o; echo "two words"'); o = r.communicate(timeout=20)[0]; assert 'Msys' in o and 'two words' in o, o; print('git bash ok')
r = bg('run', 'a', 'dies', '--', PY, '-c', 'import time;time.sleep(30)'); assert until(lambda: who() == 'a'); r.kill(); r.wait(); assert until(lambda: who() == 'free'); print('killed run ends itself ok')

q('try', 'a', 'forgets'); b = bg('take', 'b', 'waits'); assert b.wait(9) == 0 and who() == 'b'; q('done', 'b'); print('forgotten end signal ok')
q('try', 'a', 'busy'); b = bg('take', 'b', 'waits')
for _ in range(5): time.sleep(1); q('mine', 'a')
assert who() == 'a'; q('done', 'a'); assert b.wait(5) == 0; q('done', 'b'); print('a working holder is never cut off ok')
q('try', 'a', 'alone'); time.sleep(4); assert who() == 'a'; q('done', 'a'); print('no limit when nobody waits ok')

q('try', 'a', 'x'); b = bg('take', 'b', '1'); assert until(lambda: 'next 1: b' in q('who').stdout); c = bg('take', 'c', '2'); assert until(lambda: 'next 2: c' in q('who').stdout)
q('front', 'c'); q('mine', 'a'); q('done', 'a'); assert c.wait(5) == 0 and who() == 'c'; b.kill(); b.wait(); time.sleep(4); assert 'next' not in q('who').stdout; q('done', 'c'); print('put first + dead waiter ok')

assert q('hands-off', 'I need the PC').returncode == 0 and 'HANDS OFF' in q('who').stdout and q('try', 'a', 'x').returncode == 1
b = bg('take', 'b', 'held'); time.sleep(1); assert b.poll() is None; q('all-clear', 'ok'); assert b.wait(5) == 0; q('done', 'b')
mk = Path(H, 'mark'); r = bg('run', 'a', 'long', '--', PY, '-c', f'import time;time.sleep(5);open(r"{mk}","w")'); assert until(lambda: who() == 'a')
q('hands-off', 'now'); assert q('mine', 'a').returncode == 1; r.wait(8); time.sleep(5); assert not mk.exists() and who() == 'free'; q('all-clear', ''); print('hands off ok')

ps = [bg('try', f'n{i}', 'race') for i in range(8)]; assert sum(p.wait(20) == 0 for p in ps) == 1; print('race ok')
print('RIG_QUEUE_TEST_PASS')
