# -*- coding: utf-8 -*-
"""《塞尔达传说 时之笛》12 首陶笛曲谱（AC 12 孔），逐音配指法图。

陶笛外形与孔位直接照正规 12 孔陶笛指法图的轮廓（body_path.txt 是从该图 alpha 通道
取出来的轮廓，孔位也是那张图的坐标），不自己摆位置。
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

FINGER = {
    "D":  {"L1", "L2", "L3", "L4", "R1", "R2", "R3", "LT", "RT"},
    "F":  {"L1", "L2", "L3", "L4", "R1", "LT", "RT"},
    "A":  {"L1", "L2", "L4", "LT", "RT"},
    "B":  {"L1", "L4", "LT", "RT"},
    "D′": {"L4", "RT"},
}

# 孔位 = 正规 12 孔 AC 陶笛指法图上的坐标（720×578 画布），八个指孔统一半径
FRONT = [
    ("L1", 112, 236, 31), ("L2", 205, 207, 31), ("L3", 286, 150, 31), ("L4", 352, 90, 31),
    ("R1", 408, 245, 31), ("R2", 477, 173, 31), ("R3", 543, 107, 31), ("R4", 618, 78, 31),
]
SUBS = [("LS", 236, 262, 12), ("RS", 447, 128, 12)]
FINGER_NAME = {"L1": "食", "L2": "中", "L3": "名", "L4": "小",
               "R1": "食", "R2": "中", "R3": "名", "R4": "小"}

BODY_PATH = "M615.6 1.2 L621.6 1.2 L627.6 1.2 L633.6 1.2 L639.6 1.2 L645.6 2.4 L651.6 2.4 L657.6 3.6 L663.6 3.6 L669.6 4.8 L675.6 6.0 L681.6 7.2 L687.6 8.4 L693.6 12.0 L699.6 15.6 L705.6 20.4 L710.4 26.4 L714.0 32.4 L715.2 38.4 L717.6 44.4 L716.4 50.4 L716.4 56.4 L714.0 62.4 L711.6 68.4 L709.2 74.4 L704.4 80.4 L700.8 86.4 L697.2 92.4 L692.4 98.4 L687.6 104.4 L682.8 109.2 L676.8 115.2 L672.0 121.2 L666.0 127.2 L661.2 132.0 L655.2 136.8 L650.4 142.8 L644.4 147.6 L638.4 152.4 L633.6 157.2 L628.8 162.0 L622.8 166.8 L616.8 171.6 L610.8 177.6 L604.8 182.4 L598.8 187.2 L592.8 193.2 L586.8 198.0 L580.8 202.8 L574.8 208.8 L568.8 212.4 L562.8 217.2 L556.8 222.0 L550.8 226.8 L544.8 231.6 L538.8 236.4 L532.8 241.2 L526.8 246.0 L520.8 250.8 L514.8 255.6 L508.8 260.4 L502.8 265.2 L496.8 268.8 L490.8 273.6 L484.8 277.2 L478.8 283.2 L472.8 286.8 L466.8 291.6 L460.8 296.4 L454.8 300.0 L448.8 304.8 L442.8 309.6 L436.8 314.4 L430.8 319.2 L424.8 324.0 L418.8 328.8 L412.8 333.6 L406.8 339.6 L402.0 344.4 L396.0 350.4 L391.2 356.4 L387.6 362.4 L384.0 368.4 L380.4 374.4 L379.2 380.4 L376.8 386.4 L375.6 392.4 L374.4 398.4 L373.2 404.4 L373.2 410.4 L372.0 416.4 L372.0 422.4 L372.0 428.4 L370.8 434.4 L370.8 440.4 L370.8 446.4 L370.8 452.4 L369.6 458.4 L369.6 464.4 L369.6 470.4 L368.4 476.4 L368.4 482.4 L368.4 488.4 L368.4 494.4 L368.4 500.4 L368.4 506.4 L368.4 512.4 L368.4 518.4 L368.4 524.4 L368.4 530.4 L368.4 536.4 L368.4 542.4 L367.2 548.4 L364.8 554.4 L362.4 560.4 L356.4 565.2 L350.4 567.6 L344.4 568.8 L338.4 571.2 L332.4 572.4 L326.4 573.6 L320.4 573.6 L314.4 574.8 L308.4 574.8 L302.4 574.8 L296.4 573.6 L290.4 572.4 L285.6 567.6 L282.0 561.6 L278.4 555.6 L277.2 549.6 L276.0 543.6 L273.6 537.6 L272.4 531.6 L270.0 525.6 L268.8 519.6 L267.6 513.6 L265.2 507.6 L264.0 501.6 L261.6 495.6 L260.4 489.6 L259.2 483.6 L258.0 477.6 L255.6 471.6 L253.2 465.6 L250.8 459.6 L249.6 453.6 L247.2 447.6 L246.0 441.6 L243.6 435.6 L240.0 429.6 L237.6 423.6 L234.0 417.6 L230.4 411.6 L224.4 405.6 L218.4 400.8 L212.4 398.4 L206.4 396.0 L200.4 393.6 L194.4 392.4 L188.4 390.0 L182.4 388.8 L176.4 387.6 L170.4 387.6 L164.4 386.4 L158.4 385.2 L152.4 385.2 L146.4 384.0 L140.4 382.8 L134.4 381.6 L128.4 380.4 L122.4 380.4 L116.4 379.2 L110.4 378.0 L104.4 375.6 L98.4 374.4 L92.4 373.2 L86.4 370.8 L80.4 368.4 L74.4 366.0 L68.4 364.8 L62.4 361.2 L56.4 358.8 L50.4 355.2 L44.4 351.6 L38.4 348.0 L32.4 343.2 L26.4 338.4 L21.6 332.4 L16.8 326.4 L12.0 320.4 L9.6 314.4 L6.0 308.4 L4.8 302.4 L3.6 296.4 L2.4 290.4 L1.2 284.4 L1.2 278.4 L1.2 272.4 L2.4 266.4 L3.6 260.4 L4.8 254.4 L8.4 248.4 L10.8 242.4 L13.2 236.4 L16.8 230.4 L20.4 224.4 L24.0 218.4 L28.8 212.4 L32.4 206.4 L38.4 200.4 L43.2 194.4 L48.0 188.4 L54.0 182.4 L60.0 177.6 L66.0 171.6 L72.0 166.8 L78.0 162.0 L84.0 157.2 L90.0 152.4 L96.0 147.6 L102.0 144.0 L108.0 139.2 L114.0 134.4 L120.0 130.8 L126.0 127.2 L132.0 124.8 L138.0 121.2 L144.0 116.4 L150.0 112.8 L156.0 110.4 L162.0 106.8 L168.0 103.2 L174.0 100.8 L180.0 98.4 L186.0 96.0 L192.0 92.4 L198.0 90.0 L204.0 87.6 L210.0 85.2 L216.0 82.8 L222.0 79.2 L228.0 76.8 L234.0 75.6 L240.0 72.0 L246.0 70.8 L252.0 68.4 L258.0 67.2 L264.0 64.8 L270.0 63.6 L276.0 61.2 L282.0 58.8 L288.0 57.6 L294.0 55.2 L300.0 54.0 L306.0 52.8 L312.0 50.4 L318.0 49.2 L324.0 48.0 L330.0 46.8 L336.0 45.6 L342.0 43.2 L348.0 42.0 L354.0 40.8 L360.0 39.6 L366.0 38.4 L372.0 36.0 L378.0 34.8 L384.0 33.6 L390.0 32.4 L396.0 31.2 L402.0 30.0 L408.0 28.8 L414.0 27.6 L420.0 26.4 L426.0 25.2 L432.0 24.0 L438.0 22.8 L444.0 21.6 L450.0 20.4 L456.0 20.4 L462.0 19.2 L468.0 18.0 L474.0 16.8 L480.0 15.6 L486.0 14.4 L492.0 14.4 L498.0 13.2 L504.0 12.0 L510.0 12.0 L516.0 10.8 L522.0 9.6 L528.0 8.4 L534.0 8.4 L540.0 7.2 L546.0 7.2 L552.0 6.0 L558.0 6.0 L564.0 4.8 L570.0 4.8 L576.0 3.6 L582.0 3.6 L588.0 2.4 L594.0 2.4 L600.0 2.4 L606.0 2.4 L612.0 2.4 Z"


def note_num(note):
    if note.endswith("′"):
        return f'<span class="hi">{HIGH}</span>'
    return NUM[note]


def ocarina_svg(note, cls="oc"):
    """外形直接取自正规 12 孔 AC 陶笛指法图的照片轮廓（alpha 通道描边，面积比 0.994），
    吹嘴在下方，八个指孔与两个副孔用那张图上的原坐标，拇指孔画在吹嘴管里。"""
    pressed = FINGER[note]
    w, h = 720, 600
    p = [f'<svg viewBox="0 0 {w} {h}" class="{cls}">']
    p.append('<defs><linearGradient id="g3" x1="0" y1="0" x2="1" y2="1">'
             '<stop offset="0%" stop-color="#F9EEDB"/><stop offset="55%" stop-color="#EBD8B6"/>'
             '<stop offset="100%" stop-color="#D8BE94"/></linearGradient></defs>')
    p.append(f'<path d="{BODY_PATH}" fill="url(#g3)" stroke="#B98F52" stroke-width="3"/>')
    for name, cx, cy, r in FRONT:
        on = name in pressed
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{"#6E4E22" if on else "#FFFDF8"}" '
                 f'stroke="#8A6A32" stroke-width="2.2"/>')
        p.append(f'<text x="{cx}" y="{cy + 10}" text-anchor="middle" font-size="26" font-weight="700" '
                 f'fill="{"#FBF3E4" if on else "#8A6A32"}">{FINGER_NAME[name]}</text>')
    for name, cx, cy, r in SUBS:
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#FFFDF8" stroke="#8A6A32" stroke-width="1.8"/>')
        p.append(f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" font-size="14" fill="#8A6A32">副</text>')
    for name, x in (("LT", 238), ("RT", 368)):
        on = name in pressed
        p.append(f'<circle cx="{x}" cy="338" r="31" fill="{"#6E4E22" if on else "#FFFDF8"}" '
                 f'stroke="#8A6A32" stroke-width="2.2"/>')
        p.append(f'<text x="{x}" y="348" text-anchor="middle" font-size="26" font-weight="700" '
                 f'fill="{"#FBF3E4" if on else "#8A6A32"}">拇</text>')
    p.append('<text x="303" y="400" text-anchor="middle" font-size="12" fill="#9C927F">背面</text>')
    p.append("</svg>")
    return "".join(p)


def song_tabs(notes):
    cells = []
    for n in notes:
        cells.append(f'''<div class="tab">{ocarina_svg(n)}<div class="tn">{n}</div>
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

    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>塞尔达传说 时之笛 · 陶笛曲谱（12 首 · 逐音指法）</title>
<style>
  :root{{--ink:#1B2A41;--muted:#6B6357;--line:#E6DDCE;--gold:#C8A063;--bg:#FBF8F3}}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Microsoft YaHei","PingFang SC",serif}}
  .wrap{{max-width:1160px;margin:0 auto;padding:32px 24px 60px}}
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
  .tabs{{display:flex;gap:6px;flex-wrap:wrap;margin:2px 0 8px}}
  .tab{{text-align:center;width:232px}}
  .oc{{max-width:232px}}
  .tn{{font-size:12.5px;font-weight:700;margin-top:-6px}}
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
    <div class="sub">12 首游戏内陶笛曲，12 孔中音 C 调（AC）适用。每首逐个音配指法图：<b>深色＝按住，白色＝松开</b>；
    笛嘴朝下，孔内标注 食/中/名/小，两个小圆是副孔，吹嘴管里两个孔是背面拇指。简谱 1=C，带点的 2 为高八度。</div>
  </header>
  <h2 class="sec">先认这五个音</h2>
  <div class="fgrid">{ref}</div>
  <h2 class="sec">12 首曲子（逐音指法）</h2>
  {''.join(cards)}
  <footer>
    指法：Ocarina Quest 12 孔 AC 指法表（逐音核对）；外形与孔位取自同站正规指法图；按键：N64／3DS 原版游戏。
    《塞尔达传说》《时之笛》为任天堂商标，本页仅整理游戏内短曲序列供个人练习。
  </footer>
</div></body></html>"""


if __name__ == "__main__":
    out = r"D:\DSH\塞尔达时之笛_陶笛曲谱_12首.html"
    html = build()
    open(out, "w", encoding="utf-8").write(html)
    print("写出", out, os.path.getsize(out), "字节")
