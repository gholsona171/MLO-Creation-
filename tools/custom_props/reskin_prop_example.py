"""The waiting room's benches in black (Antonio, Nov 29 2026: "reskin those purple chairs to be black, and maybe a texture that makes
sense too"): our own copy of Rockstar's v_ilev_ph_bench as jy_waiting_bench. Same mesh, metal frame and collision; the seats'
purple plastic texture is replaced by a black stitched leatherette drawn here (grain, channels, a double seam round each pad), laid
out for the model's UVs: one chair = the whole texture, u across 0.5 m, v down 1 m, backrest above, seat below.
Run: py -3 waiting_bench.py   Input ../vanilla/props/v_ilev_ph_bench.ydr (prop_extract.ps1)   Output ../site/bench/jy_waiting_bench.ydr,
bench_info.json, bench_tex.png (to look at; not shipped)"""
import io, json, shutil, struct, subprocess, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

T = Path(__file__).resolve().parent; M = T.parent; SRC = M / 'vanilla' / 'props' / 'v_ilev_ph_bench.ydr'; OUT = M / 'site' / 'bench'
NAME, TEX, OLDTEX = 'jy_waiting_bench', 'jy_bench_black', 'gz_v_plastchairblue'
W, H, S = 512, 1024, 2                                                # texture size; drawn at 2x
BACK = [(150, 62), (362, 62), (404, 392), (108, 392)]                 # px: the backrest pad, above the slot cut through the back (v 0.41..0.59)
SEAT = [(70, 690), (442, 690), (442, 975), (70, 975)]                 # px: the seat pad
CW = r'C:\Users\anton\Documents\Codex\2026-10-10\our-goal-is-to-build-machine\outputs\MLO-Workshop\tools\CodeWalker\CodeWalker.Core.dll'


def sc(pts): return [(x * S, y * S) for x, y in pts]


def drawn(draw, blur):
    im = Image.new('L', (W * S, H * S), 0); draw(ImageDraw.Draw(im)); im = im.resize((W, H), Image.LANCZOS)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, np.float32) / 255


def texture():
    rng = np.random.default_rng(14)
    n = Image.fromarray((rng.random((H, W)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))
    g = np.asarray(n, np.float32); g = (g - g.mean()) / g.std()       # leather grain: small pebbles
    big = np.asarray(Image.fromarray((rng.random((H // 32, W // 32)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255 - .5
    a = 16 + g * 1.5 + big * 3                                        # black (34 read as dark grey in game), never 0
    chan = []                                                         # channels across each pad
    for p, k in ((BACK, 4), (SEAT, 4)):
        for i in range(1, k):
            f = i / k
            chan.append(([p[0][j] + (p[3][j] - p[0][j]) * f for j in (0, 1)], [p[1][j] + (p[2][j] - p[1][j]) * f for j in (0, 1)]))

    def rim(w, dy=0):
        def go(d):
            for p in (BACK, SEAT):
                q = sc([(x, y + dy) for x, y in p]); d.line(q + [q[0], q[1]], fill=255, width=w * S, joint='curve')
        return go

    def across(w, dy=0):
        def go(d):
            for l, r in chan: d.line(sc([(l[0] + 10, l[1] + dy), (r[0] - 10, r[1] + dy)]), fill=255, width=w * S)
        return go

    def stitches(d):                                                  # the double seam: grey thread either side of the pad's edge
        for p in (BACK, SEAT):
            cx, cy = sum(x for x, _ in p) / 4, sum(y for _, y in p) / 4
            for k in (0.955, 1.035):
                q = [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in p]
                for (xa, ya), (xb, yb) in zip(q, q[1:] + q[:1]):
                    m = int(np.hypot(xb - xa, yb - ya) // 14)
                    for i in range(m):
                        f0, f1 = (i + .18) / m, (i + .80) / m
                        d.line(sc([(xa + (xb - xa) * f0, ya + (yb - ya) * f0), (xa + (xb - xa) * f1, ya + (yb - ya) * f1)]), fill=255, width=2 * S)

    a = a - 10 * drawn(rim(6), 2.2) + 7 * drawn(rim(5, 8), 4) - 11 * drawn(across(5), 1.8) + 8 * drawn(across(8, 11), 6) + 4 * drawn(across(8, -9), 6)
    sm = drawn(stitches, 0); a = np.clip(a, 3, 60) * (1 - sm) + 64 * sm
    return Image.fromarray(np.clip(np.stack([a, a, a], -1), 0, 255).astype(np.uint8), 'RGB')


def dds(im, path):
    """DXT1 with its mips (Pillow writes one level; the levels are joined under one header)."""
    data, w, h, n = b'', im.width, im.height, 0
    while min(w, h) >= 4:
        b = io.BytesIO(); im.resize((w, h), Image.LANCZOS).save(b, 'DDS', pixel_format='DXT1'); assert len(b.getvalue()) == 128 + w * h // 2
        data += b.getvalue()[128:]; w //= 2; h //= 2; n += 1
    hd = struct.pack('<4s7I44x', b'DDS ', 124, 0x000A1007, im.height, im.width, im.width * im.height // 2, 0, n)
    hd += struct.pack('<2I4s5I', 32, 4, b'DXT1', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0, 0, 0, 0); assert len(hd) == 128
    path.write_bytes(hd + data); return n


def ps(cmd):
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command',
                        f"$ErrorActionPreference='Stop';[void][Reflection.Assembly]::LoadFrom('{CW}');" + cmd], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-600:]
    return r.stdout


def main():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True); tmp = Path(tempfile.mkdtemp()); td = tmp / NAME
    ps(f"$y=New-Object CodeWalker.GameFiles.YdrFile;$y.Load([IO.File]::ReadAllBytes('{SRC}'));"
       f"[IO.File]::WriteAllText('{tmp}\\in.xml',[CodeWalker.GameFiles.YdrXml]::GetXml($y,'{td}'))")
    tree = ET.parse(tmp / 'in.xml'); r = tree.getroot(); r.find('Name').text = NAME + '.#dr'
    im = texture(); im.save(OUT / 'bench_tex.png'); mips = dds(im, td / f'{TEX}.dds'); (td / f'{OLDTEX}.dds').unlink()
    hit = 0
    for it in r.find('ShaderGroup/TextureDictionary'):
        if it.findtext('Name') == OLDTEX:
            it.find('Name').text = TEX; it.find('FileName').text = f'{TEX}.dds'; hit += 1
            for k, v in (('Width', W), ('Height', H), ('MipLevels', mips)): it.find(k).set('value', str(v))
    for it in r.iter('Item'):
        if it.get('type') == 'Texture' and it.findtext('Name') == OLDTEX: it.find('Name').text = TEX; hit += 1
    assert hit == 2, hit
    tree.write(tmp / f'{NAME}.ydr.xml', encoding='UTF-8', xml_declaration=True)
    ps(f"& '{T}\\ydr_from_xml.ps1' -In '{tmp}' -Out '{OUT}'")
    back = ps(f"$y=New-Object CodeWalker.GameFiles.YdrFile;$y.Load([IO.File]::ReadAllBytes('{OUT}\\{NAME}.ydr'));"
              "$y.Drawable.ShaderGroup.TextureDictionary.Textures.data_items | % { \"$($_.Name) $($_.Width)x$($_.Height) $($_.Levels) $($_.Format)\" };"
              "\"bound $($y.Drawable.Bound -ne $null)\"")
    assert TEX in back and OLDTEX not in back and 'bound True' in back, back
    v = lambda n: [float(r.find(n).get(k)) for k in 'xyz']
    json.dump({'bb_lo': v('BoundingBoxMin'), 'bb_hi': v('BoundingBoxMax')}, open(OUT / 'bench_info.json', 'w'))
    shutil.rmtree(tmp); print('WAITING_BENCH_PASS', back.split('\n')[:3])


if __name__ == '__main__': main()
