"""campath_cut.py <ffmpeg.exe> <raw.mkv> <out.mp4> : turns a campath.sh recording into the finished video. The raw take has a few
seconds of black before each shot (the next shot streaming in); every black stretch is cut down to a short dip (DIP s), the
start and end get a gentle fade, and the result is encoded 1080p H.264 for sharing (no audio)."""
import re, subprocess, sys

import os
DIP, PAD = 0.45, 0.25
CROP = 'crop=1776:999:72:40,' if os.environ.get('CLEAN', '1') == '1' else ''   # cuts FiveM's build text and the voice label off: it hops between the top and bottom right corners (a 1080p window)
ff, raw, out = sys.argv[1:4]
probe = subprocess.run([ff, '-hide_banner', '-i', raw, '-vf', 'blackdetect=d=0.3:pix_th=0.05:pic_th=0.97', '-an', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
blacks = [(float(a), float(b)) for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', probe)]
m = re.findall(r'time=(\d+):(\d+):([\d.]+)', probe)[-1]            # (the take is cut off by killing the recorder: its header has no
dur = int(m[0]) * 3600 + int(m[1]) * 60 + float(m[2])               #  duration, so it's read off the decoding pass's last timestamp)
keep, t = [], None
for a, b in blacks:                                     # keep the picture between black stretches, plus a short dip each side;
    if t is not None and a - t > 0.5: keep.append((max(0.0, t - PAD), min(dur, a + DIP / 2)))   # (what's before the first black is the
    t = b                                                                                         #  game screen before the run: dropped)
# (what's after the last black is the game handed back: dropped)
if os.environ.get('TAIL') == '1' and t is not None and dur - t > 1.0: keep.append((max(0.0, t - PAD), dur - 0.1))   # TAIL=1: a take cut off inside its last shot (no closing black)
assert keep, 'nothing but black in the recording'
parts = ''.join(f'[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}];' for i, (a, b) in enumerate(keep))
total = sum(b - a for a, b in keep)
fc = parts + ''.join(f'[v{i}]' for i in range(len(keep))) + f'concat=n={len(keep)}:v=1:a=0,{CROP}scale=1920:-2,fade=t=in:d=0.6,fade=t=out:st={total - 0.8:.2f}:d=0.8[o]'
subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-y', '-i', raw, '-filter_complex', fc, '-map', '[o]', '-r', '30',
                '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
print('CAMPATH_CUT_PASS', out, f'{total:.1f} s from {len(keep)} pieces (raw {dur:.1f} s, {len(blacks)} black stretches)')
