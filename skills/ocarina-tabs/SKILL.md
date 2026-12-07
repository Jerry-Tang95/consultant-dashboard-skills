---
name: ocarina-tabs
description: 把任意曲谱转成逐音陶笛指法图解（12 孔 AC）。
version: 2.0.0
author: Hermes Agent + TJL
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [ocarina, sheet-music, fingering, html, png, zelda]
    category: creative
---

# 陶笛曲谱 → 逐音指法图解

## When to Use

- 用户给一段旋律（音名 / 简谱数字 / 游戏按键），要「做成图解」。
- 已有图解 HTML 要按首导出 PNG。
- 不适用：找乐谱源文件、转 MIDI → `music-scores`。

输入一段旋律（音名 / 简谱 / 游戏按键），输出一个 HTML：每个音一张完整陶笛的指法图，可再按首拆成 PNG。

## 何时用

- 用户给一段曲谱（音名、简谱数字、或某游戏按键），要「做成图解」。
- 已有图解 HTML 要按首导出图片。

## 输入

写一份 JSON（照抄 `templates/songs.demo.json` 改）：

```json
{"title": "曲谱集", "reference": ["C","D","E","F","G"],
 "songs": [{"cn": "小星星", "en": "Twinkle",
            "notes": ["C","C","G","G","A","A","G"],
            "use": "练习", "level": "入门", "tip": "每句收气"}]}
```

- `notes` 用音名：`C D E F G A B`、高八度 `C′ D′ E′`、升号 `C♯ D♯ F♯ G♯ A♯`、低音 `A₀ B₀`。
- 或者给 `jianpu`（`"1 1 5 5 6 6 5"`，高八度 `1'`，低音 `6,`）或 `keys`（`"C左 C上 C右"`，塞尔达按键）。
- 三种同时给会互校，任一处不一致直接报错——这是防手误用的。

## 一条命令

```bash
python scripts/build_sheet.py songs.json -o 图解.html
```

末尾打印 `VERIFY {...}`，**`ok: true` 才算通过**：

- `tabs`：总图数，应等于所有曲目的音数之和
- `outside`：越界的孔（中心 + 每 45° 的边缘点做点在多边形内判断），必须 0
- `mismatch`：指法不符的音，必须空
- `overlap`：互相重叠的孔，必须空

## 不能改的四件事

1. **笛身用 `assets/body_path.txt`**：它是从正规 12 孔指法图照片的 alpha 通道描出的 307 点闭合轮廓（面积吻合 99.4%）。它不是圆、不是蛋、不能手画——用户三次说「又变成圆的了」「吹嘴都不见了」都出在手画轮廓上。
2. **吹嘴朝下**：轮廓本身已含朝下的锥形短管，不用另画。
3. **两个拇指孔在吹嘴两侧，半径与八个指孔相同（31）**：用户明确要求过「孔的大小跟其他的孔一样大，现在太小了」。缩小、塞进管里、或挪到笛身外都会被退回。
4. **指法只查表**：`references/fingering-12hole-ac.md`，来源 Ocarina Quest 十二孔指法表，21 个音逐条抄录并互校。不凭记忆、不按常识推。

## 出图（按首拆 PNG）

浏览器打开 HTML，视口宽度设 1200，逐个 `.song` 截：

```python
rects = js("[...document.querySelectorAll('.song')].map(e=>{const r=e.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,w:r.width,h:r.height}})")
for i, r in enumerate(rects, 1):
    res = cdp('Page.captureScreenshot', format='png', captureBeyondViewport=True,
              clip={'x': r['x']-6, 'y': r['y']-6, 'width': r['w']+12, 'height': r['h']+12, 'scale': 1.6})
    open(f"out/{i:02d}.png", "wb").write(base64.b64decode(res['data']))
```

clip 用元素实际尺寸，音多的曲子换行也不会被裁。

## 交付前

- 放大看一张图：孔里应是 食/中/名/小/拇，深色＝按住。
- 把 `VERIFY` 的 `tabs / outside / mismatch` 三个数报给用户。
- 顺手抽查两个最容易错的音：**B**（只亮左手最上和最下两个孔 + 双拇）、**高音 D**（只亮左上小 + 右拇）。

## 踩过的坑

- **手画笛身** ⇒ 越画越像圆盘，用户一眼看出「没有陶笛的样子」。用资产里的轮廓。
- **按行取 alpha 左右极值当轮廓** ⇒ 多边形自交，`isPointInFill` 恒 false，误报「孔全在笛外」。要用逐点边界跟踪。
- **`svg.querySelector('path')` 取到吹嘴** ⇒ 孔位校验全假失败。筛 `fill` 含渐变的那个 path。
- **只测孔心不测边缘** ⇒ 半个圆露在笛身外看不见；四边 + 斜向都要测。
- **拇指孔画小/画进管里** ⇒ 用户看不清，退回重做。同径、放在吹嘴两侧。
- **简谱高八度画成下划线** ⇒ 那是减时线，会让人按错节奏；用数字上方的点。
