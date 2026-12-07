# -*- coding: utf-8 -*-
"""《塞尔达传说 时之笛》12 首陶笛曲谱（AC 12 孔），每首逐音配指法图。

按键→音名（Ocarina Quest 的 12 孔 AC 对应）：
    A 键 = D    C下 = F    C右 = A    C左 = B    C上 = 高音 D
按孔状态取自同一份指法表（逐音核过）。
"""
import os

SONGS = [
    (1, "塞尔达摇篮曲", "Zelda's Lullaby", ["C左", "C上", "C右"] * 2,
     ["B", "D′", "A", "B", "D′", "A"], "证明林克是王室信使；开王家纹章机关；召唤大妖精",
     "入门", "三个长音，先找准高音 D，气要轻，每个音吹足"),
    (2, "艾波娜之歌", "Epona's Song", ["C上", "C左", "C右"] * 2,
     ["D′", "B", "A", "D′", "B", "A"], "召唤马 Epona；对着牛吹可得隆隆牛奶",
     "入门", "从高音 D 起，落回 A 时别掉气"),
    (3, "萨莉亚之歌", "Saria's Song", ["C下", "C右", "C左"] * 2,
     ["F", "A", "B", "F", "A", "B"], "随时和萨莉亚对话；让达鲁尼亚开心",
     "入门", "三个音都在中音区，适合当第一首练"),
    (4, "太阳之歌", "Sun's Song", ["C右", "C下", "C上"] * 2,
     ["A", "F", "D′", "A", "F", "D′"], "昼夜切换；定住部分怪物",
     "入门", "中音 A 跳到高音 D，跨度大，注意气息别冲"),
    (5, "时之歌", "Song of Time", ["C右", "A", "C下"] * 2,
     ["A", "D", "F", "A", "D", "F"], "开时之门；移动时间方块",
     "入门", "三音上行再重复，节奏均匀即可"),
    (6, "风暴之歌", "Song of Storms", ["A", "C下", "C上"] * 2,
     ["D", "F", "D′", "D", "F", "D′"], "下雨；开隐藏洞窟；抽干卡卡利科村水井",
     "入门", "结尾高音 D 容易吹炸，气收细"),
    (7, "森之小步舞曲", "Minuet of Forest", ["A", "C上", "C左", "C右", "C左", "C右"],
     ["D", "D′", "B", "A", "B", "A"], "传送到森之神殿（Sacred Forest Meadow）",
     "进阶", "D 与高音 D 相邻两个八度，换指要干净"),
    (8, "火之波莱罗", "Bolero of Fire", ["C下", "A", "C下", "A", "C右", "C下", "C右", "C下"],
     ["F", "D", "F", "D", "A", "F", "A", "F"], "传送到死亡火山口",
     "进阶", "8 个音，F 与 D 来回跳，先慢练成肌肉记忆"),
    (9, "水之小夜曲", "Serenade of Water", ["A", "C下", "C右", "C右", "C左"],
     ["D", "F", "A", "A", "B"], "传送到海利亚湖",
     "进阶", "5 个音，两个 A 要连住不断气"),
    (10, "魂之安魂曲", "Requiem of Spirit", ["A", "C下", "A", "C右", "C下", "A"],
     ["D", "F", "D", "A", "F", "D"], "传送到沙漠巨像",
     "进阶", "D-F-D 三连要连贯，别一个音一个停顿"),
    (11, "暗之夜曲", "Nocturne of Shadow", ["C左", "C右", "C右", "A", "C左", "C右", "C下"],
     ["B", "A", "A", "D", "B", "A", "F"], "传送到卡卡利科墓地",
     "进阶", "7 个音，两次 A 连吹，B 到 A 的半音关系要听出来"),
    (12, "光之前奏曲", "Prelude of Light", ["C上", "C右", "C上", "C右", "C左", "C上"],
     ["D′", "A", "D′", "A", "B", "D′"], "传送到时之神殿",
     "进阶", "高音 D 出现 3 次，是最考验高音稳定性的一首"),
]

NUM = {"D": "2", "F": "4", "A": "6", "B": "7"}
HIGH = "2"

# 每个音按住的孔（12 孔 AC）
FINGER = {
    "D":  {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "LT", "RT"},
    "F":  {"L1", "L2", "L3", "L4", "R1", "LT", "RT"},
    "A":  {"L1", "L2", "L4", "LT", "RT"},
    "B":  {"L1", "L4", "LT", "RT"},
    "D′": {"L4", "RT"},
}

# 正面孔位：左手 4 个（左上）、右手 4 个（右下）、两个副孔在中间
# 孔位相对坐标来自真实 12 孔陶笛俯视指法图（720×620 画布）：
# 左手四个孔沿左下到右上的弧线，右手四个孔在另一条弧线，两串不对称。
FRONT = [
    ("L1", 188, 300, 22), ("L2", 268, 266, 22), ("L3", 348, 232, 22), ("L4", 424, 198, 22),
    ("R1", 474, 244, 22), ("R2", 546, 208, 22), ("R3", 614, 172, 22), ("R4", 672, 138, 22),
]
# 两个小副孔（中指旁），这 5 个音全程松开，但真实乐器上有，必须画出来
SUBS = [("LS", 236, 322, 12), ("RS", 506, 172, 12)]
FINGER_NAME = {"L1": "食", "L2": "中", "L3": "名", "L4": "小",
               "R1": "食", "R2": "中", "R3": "名", "R4": "小",
               "LT": "拇", "RT": "拇", "LS": "副", "RS": "副"}

THUMB = [("LT", 170, 40), ("RT", 210, 40)]


def note_num(note):
    if note.endswith("′"):
        return f'<span class="hi">{HIGH}</span>'
    return NUM[note]


def ocarina_svg(note, cls="oc", show_thumb=True):
    """完整陶笛俯视图：笛尾尖在右上、笛头圆在左下、吹嘴朝下；孔位沿两条弧线（非对称）。"""
    pressed = FINGER[note]
    w, h = 720, 600
    p = [f'<svg viewBox="0 0 {w} {h}" class="{cls}">']
    p.append('<defs><linearGradient id="g3" x1="0" y1="0" x2="1" y2="1">'
             '<stop offset="0%" stop-color="#F7EAD4"/><stop offset="60%" stop-color="#EBD8B6"/>'
             '<stop offset="100%" stop-color="#DBC29A"/></linearGradient></defs>')
    # 吹嘴（朝下，从笛身左下伸出）
    p.append('<path d="M300 340 L284 440 Q280 466 310 466 L386 466 Q416 466 412 440 L396 340 Z" '
             'fill="#E7D3AE" stroke="#B98F52" stroke-width="3"/>')
    p.append('<path d="M338 360 L356 374 L374 360 Z" fill="#7A5A2A" opacity=".45"/>')
    # 笛身：左下圆钝、右上收尖
    p.append('<path d="M690 62 C 604 14 446 34 322 78 C 190 124 84 190 56 276 '
             'C 32 350 108 406 210 392 C 320 377 414 344 496 302 '
             'C 584 258 660 182 690 62 Z" '
             'fill="url(#g3)" stroke="#B98F52" stroke-width="3.2"/>')
    for name, cx, cy, r in FRONT:
        on = name in pressed
        p.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{r}" ry="{r * 0.92}" '
                 f'fill="{"#6E4E22" if on else "#FFFDF8"}" stroke="#8A6A32" stroke-width="2.2"/>')
        p.append(f'<text x="{cx}" y="{cy + 9}" text-anchor="middle" font-size="26" font-weight="700" '
                 f'fill="{"#FBF3E4" if on else "#8A6A32"}">{FINGER_NAME[name]}</text>')
    for name, cx, cy, r in SUBS:
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#FFFDF8" stroke="#8A6A32" stroke-width="1.8"/>')
        p.append(f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" font-size="18" fill="#8A6A32">副</text>')
    if show_thumb:
        # 背面拇指：放在笛嘴下方、单独一块，留足空白避免压到音名
        p.append('<rect x="252" y="482" width="196" height="82" rx="14" fill="#FBF7F0" '
                 'stroke="#D9C9AE" stroke-dasharray="5 4"/>')
        p.append('<text x="350" y="506" text-anchor="middle" font-size="15" fill="#B3AA9C">背面拇指</text>')
        for name, x in (("LT", 312), ("RT", 388)):
            on = name in pressed
            p.append(f'<circle cx="{x}" cy="534" r="17" fill="{"#6E4E22" if on else "#FFFDF8"}" '
                     f'stroke="#8A6A32" stroke-width="2.2"/>')
            p.append(f'<text x="{x}" y="544" text-anchor="middle" font-size="26" font-weight="700" '
                     f'fill="{"#FBF3E4" if on else "#8A6A32"}">拇</text>')
    p.append("</svg>")
    return "".join(p)


def song_tabs(notes):
    cells = []
    for n in notes:
        cells.append(f'''<div class="tab">
        {ocarina_svg(n, "oc mini", show_thumb=True)}
        <div class="tn">{n.replace("′", "′")}</div>
        <div class="tm">{note_num(n)}</div></div>''')
    return '<div class="tabs">' + "".join(cells) + '</div>'


def build():
    cards = []
    for no, cn, en, keys, notes, use, level, tip in SONGS:
        cards.append(f"""
    <section class="song">
      <div class="no">{no:02d}</div>
      <div class="body">
        <h3>{cn} <span class="en">{en}</span> <span class="lv">{level}</span></h3>
        {song_tabs(notes)}
        <div class="meta"><b>音名</b> {" ".join(notes)}　<b>按键</b> {" · ".join(keys)}</div>
        <div class="meta"><b>游戏内</b> {use}</div>
        <div class="tip">{tip}</div>
      </div>
    </section>""")

    ref = "".join(
        f'''<div class="fcard">{ocarina_svg(n)}<div class="fname">{lab}</div>
        <div class="fnum">简谱 {note_num(n)} · 按键 {k}</div></div>'''
        for n, lab, k in [("D", "D", "A 键"), ("F", "F", "C 下"), ("A", "A", "C 右"),
                          ("B", "B", "C 左"), ("D′", "高音 D", "C 上")])

    html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>塞尔达传说 时之笛 · 陶笛曲谱（12 首 · 逐音指法）</title>
<style>
  :root{{--ink:#1B2A41;--muted:#6B6357;--line:#E6DDCE;--gold:#C8A063;--bg:#FBF8F3}}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Microsoft YaHei","PingFang SC",serif}}
  .wrap{{max-width:1000px;margin:0 auto;padding:34px 26px 60px}}
  header{{border-bottom:2px solid var(--gold);padding-bottom:14px}}
  h1{{font-size:25px;margin:0 0 6px}}
  .sub{{color:var(--muted);font-size:13px;line-height:1.7}}
  .sec{{font-size:15px;margin:26px 0 12px;padding-left:10px;border-left:4px solid var(--gold)}}
  .fgrid{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}}
  .fcard{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px;text-align:center}}
  .oc{{width:100%;max-width:190px;display:block;margin:0 auto}}
  .fname{{font-size:14px;font-weight:700}}
  .fnum{{font-size:10.5px;color:var(--muted);margin-top:2px}}
  .song{{display:flex;gap:12px;background:#fff;border:1px solid var(--line);border-radius:10px;
    padding:14px 16px;margin-bottom:12px;page-break-inside:avoid}}
  .no{{font-size:20px;font-weight:800;color:var(--gold);min-width:30px}}
  .body{{flex:1;min-width:0}}
  h3{{margin:0 0 6px;font-size:15.5px}}
  .en{{font-size:11px;color:var(--muted);font-weight:400;margin-left:6px}}
  .lv{{float:right;font-size:10.5px;background:#F2EDE4;color:#8A7A5E;border-radius:20px;padding:2px 9px;font-weight:400}}
  .tabs{{display:flex;gap:4px;flex-wrap:wrap;margin:2px 0 8px}}
  .tab{{text-align:center;width:196px}}
  .oc.mini{{max-width:188px}}
  .tn{{font-size:12px;font-weight:700;margin-top:-4px}}
  .tm{{font-size:13px;color:#8A6A32;font-weight:700}}
  .hi{{position:relative;display:inline-block;padding-top:6px}}
  .hi::before{{content:"";position:absolute;left:50%;top:0;transform:translateX(-50%);
    width:5px;height:5px;border-radius:50%;background:#8A6A32}}
  .meta{{font-size:12px;color:var(--muted);line-height:1.8}}
  .meta b{{color:var(--ink);font-weight:600;margin-right:3px}}
  .tip{{margin-top:5px;font-size:12px;color:#7A6A4E;background:#FBF7F0;border-left:3px solid var(--gold);
    padding:5px 9px;border-radius:0 6px 6px 0}}
  footer{{margin-top:24px;font-size:11px;color:#9A9184;line-height:1.8;border-top:1px dashed var(--line);padding-top:12px}}
  @media print{{body{{background:#fff}} .wrap{{padding:8mm}} .song{{break-inside:avoid}}}}
</style></head>
<body><div class="wrap">
  <header>
    <h1>塞尔达传说 时之笛 · 陶笛曲谱</h1>
    <div class="sub">12 首游戏内陶笛曲，12 孔中音 C 调（AC）适用。每首逐个音配了指法图：<b>实心孔＝按住，空心＝松开</b>；
    上方虚线框是背面两个拇指孔。这 12 首曲子都不用按副孔（两个小副孔始终松开），图上未画。简谱按 1=C 记，带点的 2 是高八度。</div>
  </header>
  <h2 class="sec">先认这五个音</h2>
  <div class="fgrid">{ref}</div>
  <h2 class="sec">12 首曲子（逐音指法）</h2>
  {''.join(cards)}
  <footer>
    指法：Ocarina Quest 12 孔 AC 指法表（逐音核对）；按键：N64／3DS 原版游戏。这 5 个音都不使用副孔。
    《塞尔达传说》《时之笛》为任天堂商标，本页仅整理游戏内短曲序列供个人练习。
  </footer>
</div></body></html>"""
    return html


if __name__ == "__main__":
    out = r"D:\DSH\塞尔达时之笛_陶笛曲谱_12首.html"
    html = build()
    open(out, "w", encoding="utf-8").write(html)
    print("写出", out, os.path.getsize(out), "字节")
