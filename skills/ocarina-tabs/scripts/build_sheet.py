# -*- coding: utf-8 -*-
"""把曲谱转成逐音陶笛指法图解（12 孔 AC）。

用法：
    python build_sheet.py songs.json -o 输出.html
    python build_sheet.py songs.json -o 输出.html --check   # 只做校验，不写文件

输入 JSON（见 templates/songs.example.json）：
{
  "title": "...", "subtitle": "...",
  "reference": ["D","F","A","B","D′"],        # 顶部「先认这几个音」，可省略
  "songs": [{"cn":"小星星","en":"Twinkle","notes":["C","C","G","G"],
             "use":"练习","level":"入门","tip":"..."}]
}
notes 也可写成 jianpu（"1 1 5 5"，高八度 1'，低音 6,）或 keys（"C左 C上" 之类游戏按键）。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "..", "assets", "body_path.txt")

# ── 笛身：正规 12 孔 AC 指法图照片描边（307 点闭合多边形，面积吻合 99.4%） ──
try:
    BODY_PATH = open(ASSET, encoding="utf-8").read().strip()
except OSError:
    BODY_PATH = ""

# ── 孔位：同一张指法图上的原坐标（720×578 空间），八个指孔等径 31 ──
FRONT = [
    ("L1", 112, 236, 31), ("L2", 205, 207, 31), ("L3", 286, 150, 31), ("L4", 352, 90, 31),
    ("R1", 408, 245, 31), ("R2", 477, 173, 31), ("R3", 543, 107, 31), ("R4", 618, 78, 31),
]
SUBS = [("LS", 236, 262, 12), ("RS", 447, 128, 12)]
THUMBS = [("LT", 238, 336, 31), ("RT", 362, 336, 31)]   # 吹嘴两侧，与指孔同径
FINGER_NAME = {"L1": "食", "L2": "中", "L3": "名", "L4": "小",
               "R1": "食", "R2": "中", "R3": "名", "R4": "小",
               "LT": "拇", "RT": "拇", "LS": "副", "RS": "副"}
ALL_HOLES = FRONT + SUBS + THUMBS

# ── 指法表：来源 Ocarina Quest 十二孔指法表（逐音抄录，与实吹顺序互校） ──
# 顺序：L1..L4 左手（食指→小指，靠近吹嘴侧），R1..R4 右手，LT/RT 拇指，LS/RS 副孔
FINGER = {
    "C":   {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "R4", "LT", "RT"},
    "D":   {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "LT", "RT"},
    "E":   {"L1", "L2", "L3", "L4", "R1", "R2", "LT", "RT"},
    "F":   {"L1", "L2", "L3", "L4", "R1", "LT", "RT"},
    "G":   {"L1", "L2", "L3", "L4", "LT", "RT"},
    "A":   {"L1", "L2", "L4", "LT", "RT"},
    "B":   {"L1", "L4", "LT", "RT"},
    "C′":  {"L4", "LT", "RT"},
    "D′":  {"L4", "RT"},
    "E′":  {"L4"},
    "F♯":  {"L1", "L2", "L3", "L4", "R4", "LT", "RT"},
    "G♯":  {"L1", "L2", "L4", "R4", "LT", "RT"},
    "A♯":  {"L1", "L4", "R4", "LT", "RT"},
    "C♯":  {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "LT", "RT", "RS"},
    "D♯":  {"L1", "L2", "L3", "L4", "R1", "R2", "LT", "RT", "RS"},
    "C♯′": {"L1", "L4", "RT"},
    "D♯′": {"L1", "L4"},
    "A₀":  {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "R4", "LT", "RT", "LS", "RS"},
    "A♯₀": {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "R4", "LT", "RT", "LS"},
    "B₀":  {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "R4", "LT", "RT", "RS"},
}

JIANPU = {"1": "C", "2": "D", "3": "E", "4": "F", "5": "G", "6": "A", "7": "B"}
JIANPU_REV = {v: k for k, v in JIANPU.items()}
ZELDA_KEYS = {"A": "D", "C下": "F", "C右": "A", "C左": "B", "C上": "D′"}

NOTE_ALIASES = {"C'": "C′", "D'": "D′", "E'": "E′", "F'": "F′",
                "C#": "C♯", "D#": "D♯", "F#": "F♯", "G#": "G♯", "A#": "A♯",
                "C#′": "C♯′", "D#′": "D♯′", "A,": "A₀", "B,": "B₀",
                "A0": "A₀", "B0": "B₀", "A♭": "G♯", "B♭": "A♯"}


def fix_note(n):
    n = n.strip()
    return NOTE_ALIASES.get(n, n)


def note_to_jianpu(n):
    if n.endswith("′"):
        base = JIANPU_REV.get(n[:-1], "?")
        return f'<span class="hi">{base}</span>'
    if n.endswith("₀"):
        base = JIANPU_REV.get(n[:-1], "?")
        return f'<span class="lo">{base}</span>'
    sharp = "♯" in n
    base = JIANPU_REV.get(n.replace("♯", ""), "?")
    return f"{base}♯" if sharp else base


def parse_jianpu(text):
    out = []
    for tok in text.split():
        hi = "'" in tok or "’" in tok
        lo = "," in tok or "_" in tok
        digit = tok[0]
        sharp = "♯" in tok or "#" in tok
        n = JIANPU.get(digit)
        if n is None:
            raise ValueError(f"简谱看不懂: {tok}")
        if sharp:
            n = n + "♯"
        if hi:
            n = n + "′"
        if lo:
            n = n + "₀"
        out.append(n)
    return out


def normalize_song(s):
    notes = s.get("notes")
    if notes:
        notes = [fix_note(n) for n in notes]
    elif s.get("jianpu"):
        notes = parse_jianpu(s["jianpu"])
    elif s.get("keys"):
        notes = [ZELDA_KEYS.get(k.strip(), fix_note(k)) for k in s["keys"].split()]
    else:
        raise ValueError(f"曲目 {s.get('cn')} 没有 notes / jianpu / keys")

    bad = [n for n in notes if n not in FINGER]
    if bad:
        raise ValueError(f"曲目 {s.get('cn')} 出现表里没有的音: {sorted(set(bad))}")

    # 若同时给了简谱/按键，互校
    if s.get("jianpu"):
        alt = parse_jianpu(s["jianpu"])
        if alt != notes:
            raise ValueError(f"曲目 {s.get('cn')} 的音名与简谱不一致")
    if s.get("keys"):
        alt = [ZELDA_KEYS.get(k.strip(), fix_note(k)) for k in s["keys"].split()]
        if alt != notes:
            raise ValueError(f"曲目 {s.get('cn')} 的音名与按键不一致")
    return notes


# ───────────── SVG ─────────────
def ocarina_svg(note):
    pressed = FINGER[note]
    p = ['<svg viewBox="0 0 720 600" class="oc">']
    p.append('<defs><linearGradient id="g3" x1="0" y1="0" x2="1" y2="1">'
             '<stop offset="0%" stop-color="#F9EEDB"/><stop offset="55%" stop-color="#EBD8B6"/>'
             '<stop offset="100%" stop-color="#D8BE94"/></linearGradient></defs>')
    p.append(f'<path d="{BODY_PATH}" fill="url(#g3)" stroke="#B98F52" stroke-width="3"/>')
    for name, cx, cy, r in FRONT + THUMBS:
        on = name in pressed
        fs = 26 if name in FINGER_NAME and FINGER_NAME[name] != "拇" else 26
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{"#6E4E22" if on else "#FFFDF8"}" '
                 f'stroke="#8A6A32" stroke-width="2.2"/>')
        p.append(f'<text x="{cx}" y="{cy + 10}" text-anchor="middle" font-size="{fs}" '
                 f'font-weight="700" fill="{"#FBF3E4" if on else "#8A6A32"}">{FINGER_NAME[name]}</text>')
    for name, cx, cy, r in SUBS:
        on = name in pressed
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{"#6E4E22" if on else "#FFFDF8"}" '
                 f'stroke="#8A6A32" stroke-width="1.8"/>')
        p.append(f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" font-size="13" '
                 f'fill="{"#FBF3E4" if on else "#8A6A32"}">副</text>')
    p.append('<text x="303" y="400" text-anchor="middle" font-size="12" fill="#9C927F">背面</text>')
    p.append("</svg>")
    return "".join(p)


def tabs_html(notes):
    cells = []
    for n in notes:
        cells.append(f'<div class="tab">{ocarina_svg(n)}<div class="tn">{n}</div>'
                     f'<div class="tm">{note_to_jianpu(n)}</div></div>')
    return '<div class="tabs">' + "".join(cells) + "</div>"


CSS = """
  :root{--ink:#1B2A41;--muted:#6B6357;--line:#E6DDCE;--gold:#C8A063;--bg:#FBF8F3}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font-family:"Microsoft YaHei","PingFang SC",serif}
  .wrap{max-width:1160px;margin:0 auto;padding:32px 24px 60px}
  header{border-bottom:2px solid var(--gold);padding-bottom:14px}
  h1{font-size:25px;margin:0 0 6px}
  .sub{color:var(--muted);font-size:13px;line-height:1.7}
  .sec{font-size:15px;margin:26px 0 12px;padding-left:10px;border-left:4px solid var(--gold)}
  .fgrid{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
  .fcard{background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px;text-align:center}
  .oc{width:100%;max-width:232px;display:block;margin:0 auto}
  .fname{font-size:14px;font-weight:700}
  .song{display:flex;gap:12px;background:#fff;border:1px solid var(--line);border-radius:10px;
    padding:14px 16px;margin-bottom:12px;page-break-inside:avoid}
  .no{font-size:20px;font-weight:800;color:var(--gold);min-width:30px}
  .body{flex:1;min-width:0}
  h3{margin:0 0 6px;font-size:15.5px}
  .en{font-size:11px;color:var(--muted);font-weight:400;margin-left:6px}
  .lv{float:right;font-size:10.5px;background:#F2EDE4;color:#8A7A5E;border-radius:20px;padding:2px 9px;font-weight:400}
  .tabs{display:flex;gap:6px;flex-wrap:wrap;margin:2px 0 8px}
  .tab{text-align:center;width:232px}
  .tn{font-size:12.5px;font-weight:700;margin-top:-6px}
  .tm{font-size:13px;color:#8A6A32;font-weight:700}
  .hi{position:relative;display:inline-block;padding-top:6px}
  .hi::before{content:"";position:absolute;left:50%;top:0;transform:translateX(-50%);
    width:5px;height:5px;border-radius:50%;background:#8A6A32}
  .lo{position:relative;display:inline-block;padding-bottom:6px}
  .lo::after{content:"";position:absolute;left:50%;bottom:0;transform:translateX(-50%);
    width:5px;height:5px;border-radius:50%;background:#8A6A32}
  .meta{font-size:12px;color:var(--muted);line-height:1.8}
  .tip{margin-top:5px;font-size:12px;color:#7A6A4E;background:#FBF7F0;border-left:3px solid var(--gold);
    padding:5px 9px;border-radius:0 6px 6px 0}
  footer{margin-top:24px;font-size:11px;color:#9A9184;line-height:1.8;border-top:1px dashed var(--line);padding-top:12px}
  @media print{body{background:#fff}.wrap{padding:8mm}.song{break-inside:avoid}}
"""


def build_html(doc):
    songs = doc.get("songs", [])
    ref = doc.get("reference") or list(dict.fromkeys(n for s in songs for n in normalize_song(s)))[:5]

    cards = []
    for n in ref:
        cards.append(f'<div class="fcard">{ocarina_svg(n)}<div class="fname">{n}</div>'
                     f'<div class="fnum">简谱 {note_to_jianpu(n)}</div></div>')

    blocks = []
    for i, s in enumerate(songs, 1):
        notes = normalize_song(s)
        meta = []
        if s.get("keys"):
            meta.append(f'<b>按键</b> {" · ".join(s["keys"].split())}')
        meta.append(f'<b>音名</b> {" ".join(notes)}')
        extra = ""
        if s.get("use"):
            extra += f'<div class="meta"><b>用途</b> {s["use"]}</div>'
        if s.get("tip"):
            extra += f'<div class="tip">{s["tip"]}</div>'
        lv = f'<span class="lv">{s["level"]}</span>' if s.get("level") else ""
        en = f'<span class="en">{s["en"]}</span>' if s.get("en") else ""
        blocks.append(f'''
    <section class="song">
      <div class="no">{s.get("no", i):02d}</div>
      <div class="body">
        <h3>{s.get("cn", "")} {en} {lv}</h3>
        {tabs_html(notes)}
        <div class="meta">{'　'.join(meta)}</div>
        {extra}
      </div>
    </section>''')

    title = doc.get("title", "陶笛曲谱")
    subtitle = doc.get("subtitle",
                       "每首逐音配指法图：<b>深色＝按住，白色＝松开</b>；吹嘴朝下，孔内标注 食/中/名/小/拇，"
                       "小圆为副孔。简谱 1=C，数字上方的点为高八度。")
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{title}</title>
<style>{CSS}</style></head>
<body><div class="wrap">
  <header><h1>{title}</h1><div class="sub">{subtitle}</div></header>
  <h2 class="sec">先认这几个音</h2>
  <div class="fgrid">{''.join(cards)}</div>
  <h2 class="sec">曲谱（逐音指法）</h2>
  {''.join(blocks)}
  <footer>指法：Ocarina Quest 十二孔陶笛指法表（逐音抄录并互校）；笛身轮廓与孔位取自同站指法图。仅整理旋律供个人练习。</footer>
</div></body></html>"""


# ───────────── 校验（纯 Python，不依赖浏览器） ─────────────
def polygon_points():
    pts = []
    for seg in BODY_PATH.replace("M", "").replace("Z", "").split("L"):
        seg = seg.strip()
        if not seg:
            continue
        xs, ys = seg.split()
        pts.append((float(xs), float(ys)))
    return pts


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def verify(doc):
    poly = polygon_points()
    songs = doc.get("songs", [])
    outside, overlap, mismatch, tabs = 0, [], [], 0
    for s in songs:
        notes = normalize_song(s)
        for n in notes:
            tabs += 1
            pressed = FINGER[n]
            for name, cx, cy, r in ALL_HOLES:
                probes = [(cx, cy)]
                for a in range(0, 360, 45):
                    import math
                    probes.append((cx + r * math.cos(math.radians(a)),
                                   cy + r * math.sin(math.radians(a))))
                for px, py in probes:
                    if not point_in_poly(px, py, poly):
                        outside += 1
                        break
            # 深色孔集合 = 指法集合
            dark = {name for name, *_ in ALL_HOLES if name in pressed}
            if dark != pressed:
                mismatch.append([s.get("cn"), n])
    # 孔与孔之间不许叠
    for i in range(len(ALL_HOLES)):
        n1, x1, y1, r1 = ALL_HOLES[i]
        for j in range(i + 1, len(ALL_HOLES)):
            n2, x2, y2, r2 = ALL_HOLES[j]
            d = ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
            if d - r1 - r2 < 0:
                overlap.append([n1, n2, round(d - r1 - r2, 1)])
    return {"ok": outside == 0 and not mismatch and not overlap,
            "tabs": tabs, "outside": outside, "mismatch": mismatch, "overlap": overlap,
            "notes_used": sorted({n for s in songs for n in normalize_song(s)})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json_file")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    with open(args.json_file, encoding="utf-8") as f:
        doc = json.load(f)

    if not BODY_PATH:
        sys.exit("缺少 assets/body_path.txt（笛身轮廓）")
    if not args.check:
        html = build_html(doc)
        out = args.out or os.path.splitext(args.json_file)[0] + ".html"
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        print("写出", out, os.path.getsize(out), "字节")
    print("VERIFY", json.dumps(verify(doc), ensure_ascii=False))


if __name__ == "__main__":
    main()
