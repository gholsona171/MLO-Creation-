"""The real bounding boxes of our furniture pack's models, read from the .ydr files: wall pieces (mirrors, cabinets, racks) are modelled at their
hanging height, so the catalogue's width / depth / height alone put them a metre too high. Run: py hp_bounds.py -> survey/hp_bounds.json"""
import glob, json, os, re, subprocess, tempfile
from pathlib import Path
T = Path(__file__).resolve().parent; SRC = Path(r'C:\C9Test\cloud9\scripts\C9_HousingProps\stream')
C9 = json.load(open(r'C:\Users\anton\Documents\Codex\graveyard_towyard\survey\c9hp_catalog.json')); out = {}
with tempfile.TemporaryDirectory() as td:
    fs = [SRC / f'{m}.ydr' for m in C9 if (SRC / f'{m}.ydr').exists()]
    for i in range(0, len(fs), 60):
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', "& '%s' -OutDir '%s' -Files %s" % (T / 'cw_xml.ps1', td, ','.join("'%s'" % f for f in fs[i:i + 60]))], capture_output=True, check=True)
    for f in fs:
        s = Path(td, f.name + '.xml').read_text(encoding='utf-8')
        g = lambda t: [round(float(x), 4) for x in re.search('<%s x="([^"]+)" y="([^"]+)" z="([^"]+)"' % t, s).groups()]
        out[f.stem[5:]] = g('BoundingBoxMin') + g('BoundingBoxMax')
json.dump(out, open(T.parent / 'survey' / 'hp_bounds.json', 'w')); print('HP_BOUNDS_PASS', len(out), 'of', len(C9))
