# -*- coding: utf-8 -*-
"""把风险清单与结论按当期数据生成 HTML，写进 dashboard_data.json。

模板里原来是写死的 11 月文案，这里改成数据驱动，换月份不用改模板。
"""
import argparse
import json
import os

GROUPS = ["新客首次", "新客二次", "新客", "老客"]
CODE_NAME = {"PLASTIC": "整形", "NONINVASIVE": "无创", "SKIN": "皮肤", "STOMATOLOGY": "口腔", "CNMED": "中医"}


def money(v):
    return f"{round(v):,}"


def pct(a, b):
    return (a - b) / b * 100 if b else 0.0


def sgn(v):
    return f"{v:+.1f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    p = os.path.join(a.out, "dashboard_data.json")
    d = json.load(open(p, encoding="utf-8"))

    H = d["whole_hist"]
    months = H["months"]
    cur, prev = H["total"][-1], H["total"][-2]
    curM, prevM = months[-1], months[-2]
    cons = d["consultants"]
    dept_hist = H.get("dept") or {}
    CH = d.get("whole_cohort_hist") or {}

    # ---- 风险清单 ----
    R = []
    stom = dept_hist.get("STOMATOLOGY") or []
    if stom and all(x["deals"] == 0 for x in stom):
        R.append(["h", f"口腔 {len(stom)} 个月零成交",
                  f"{' / '.join(str(x['visits']) for x in stom)} 人来院，成交 <b>0</b> 单。要么项目未开单，要么系统没归到科室，需当场核对。", "待查"])

    d_avg = pct(cur["avg"], prev["avg"])
    if d_avg < 0:
        R.append(["h", "客单价是本月下滑主因",
                  f"人均 <b>{money(cur['avg'])} 元</b>，环比 <b style=\"color:#B4552D\">{sgn(d_avg)}</b>，"
                  f"单这一项少掉 <b>{money((prev['avg'] - cur['avg']) * cur['deals'])} 元</b>。", "已量化"])
    else:
        R.append(["l", "客单价在涨，不是拖累项",
                  f"人均 <b>{money(cur['avg'])} 元</b>，环比 <b style=\"color:#2E7D5B\">{sgn(d_avg)}</b>；"
                  f"业绩增长里 {money((cur['avg'] - prev['avg']) * cur['deals'])} 元来自客单价。", "已量化"])

    if curM in CH and prevM in CH:
        nk, ok = CH[curM].get("新客") or {}, CH[curM].get("老客") or {}
        nk0, ok0 = CH[prevM].get("新客") or {}, CH[prevM].get("老客") or {}
        dn, do = pct(nk.get("revenue", 0), nk0.get("revenue", 0)), pct(ok.get("revenue", 0), ok0.get("revenue", 0))
        R.append(["m", "新客与老客的贡献结构",
                  f"新客业绩 <b>{money(nk.get('revenue', 0))}</b>（<b style=\"color:{'#2E7D5B' if dn >= 0 else '#B4552D'}\">{sgn(dn)}</b>）；"
                  f"老客 <b>{money(ok.get('revenue', 0))}</b>（<b style=\"color:{'#2E7D5B' if do >= 0 else '#B4552D'}\">{sgn(do)}</b>）。"
                  f"新客占 <b>{(nk.get('revenue', 0) / cur['revenue'] * 100 if cur['revenue'] else 0):.1f}%</b>。", "结构"])

    zero = [c for c in cons if (c.get("whole") or {}).get("revenue", 0) <= 0 and c.get("isReal")]
    if zero:
        R.append(["m", f"{len(zero)} 人零 / 负业绩",
                  "、".join(f"<b>{c['name']}</b> {money((c.get('whole') or {}).get('revenue', 0))}" for c in zero) +
                  "；负数为退费冲账。", "人效"])

    high = sorted(cons, key=lambda c: -((c.get("whole") or {}).get("rate") or 0))[:2]
    if high:
        R.append(["m", "两人成交率显著偏高",
                  "、".join(f"<b>{c['name']}</b> {((c.get('whole') or {}).get('rate') or 0):.2f}%"
                           f"（{(c.get('whole') or {}).get('visits', 0)} 人 / {(c.get('whole') or {}).get('deals', 0)} 单）" for c in high) +
                  f"，是团队均值 {cur['rate']:.2f}% 的 <b>{(((high[0].get('whole') or {}).get('rate') or 0) / cur['rate'] if cur['rate'] else 0):.1f} 倍</b>，需确认真实性或口径。", "待查"])

    neg_media = [m for m in d.get("media_l2") or [] if m.get("revenue", 0) < 0]
    if neg_media:
        top = sorted(neg_media, key=lambda m: m["revenue"])[0]
        R.append(["l", "有媒介为负值",
                  f"<b>{top.get('l1', '')} / {top['name']}</b> {top['revenue']:,.0f} 元"
                  f"（{top.get('visits', 0)} 人来院 {top.get('deals', 0)} 成交），疑为退费冲账或重复归因。", "低"])

    risk_html = "".join(
        f'<div class="risk"><div class="lv {r[0]}">{ {"h": "!", "m": "·", "l": "i"}[r[0]] }</div>'
        f'<div><b>{r[1]}</b> <span class="tag">{r[3]}</span><br>{r[2]}</div></div>' for r in R)

    # ---- 结论 ----
    dv, dd, dr = pct(cur["visits"], prev["visits"]), pct(cur["deals"], prev["deals"]), pct(cur["revenue"], prev["revenue"])
    if dr >= 0 and dv >= 0 and dd >= 0:
        title = "量价齐升"
    elif dr >= 0 and dv < 0:
        title = "靠转化拉业绩"
    elif dr < 0 and dv >= 0:
        title = "客流在涨、业绩未跟上"
    else:
        title = "量与价同降"

    rank = sorted(cons, key=lambda c: -((c.get("whole") or {}).get("revenue") or 0))
    top4 = sum((c.get("whole") or {}).get("revenue", 0) for c in rank[:4])
    plast = (dept_hist.get("PLASTIC") or [None, None])
    plast_share = (plast[-1]["revenue"] / cur["revenue"] * 100) if plast and plast[-1] and cur["revenue"] else 0

    ins = [
        f'<div class="ins"><b>{title}</b><p>来院 <span class="hl">{sgn(dv)}</span>、成交 <span class="hl">{sgn(dd)}</span>、'
        f'业绩 <span class="hl">{sgn(dr)}</span>。人均 <b>{money(cur["avg"])} 元</b>' +
        (f'（环比 {sgn(d_avg)}）。</p></div>' if d_avg else '。</p></div>'),
        f'<div class="ins"><b>客群结构</b><p>新客 <span class="hl">{money((CH.get(curM, {}).get("新客") or {}).get("revenue", 0))}</span>、'
        f'老客 <span class="hl">{money((CH.get(curM, {}).get("老客") or {}).get("revenue", 0))}</span>；'
        f'占业绩 <b>{(CH.get(curM, {}).get("新客") or {}).get("revenue", 0) / cur["revenue"] * 100 if cur["revenue"] else 0:.1f}%</b> / '
        f'<b>{(CH.get(curM, {}).get("老客") or {}).get("revenue", 0) / cur["revenue"] * 100 if cur["revenue"] else 0:.1f}%</b>。</p></div>',
        f'<div class="ins"><b>集中度</b><p>前 4 人贡献 <span class="hl">{top4 / cur["revenue"] * 100 if cur["revenue"] else 0:.1f}%</span>；'
        f'整形占全院 <span class="hl">{plast_share:.1f}%</span>；'
        f'{len([c for c in cons if (c.get("whole") or {}).get("revenue", 0) <= 0])} 人零/负业绩。</p></div>',
    ]

    acts = []
    if stom and all(x["deals"] == 0 for x in stom):
        acts.append("先核<b>口腔 0 成交</b>是未开单还是未归类")
    acts.append(f"盯<b>人均 {money(cur['avg'])} 元</b>的构成：大项目占比是否被小项目替换")
    if rank:
        acts.append(f"复制<b>{rank[0]['name']}</b>的打法（业绩 {money((rank[0].get('whole') or {}).get('revenue', 0))}，成交率 {((rank[0].get('whole') or {}).get('rate') or 0):.1f}%）")
    acts.append(f"把成交率从 {cur['rate']:.2f}% 往 {cur['rate'] + 3:.0f}% 定目标，按人拆到周")
    ins.append('<div class="ins" style="grid-column:1/-1;background:#FBF8F3;border-left-color:#C8A063"><b>本月四条动作</b><p>' +
               "；".join(f"{'①②③④'[i]} {t}" for i, t in enumerate(acts[:4])) + "。</p></div>")

    d["risk_html"] = risk_html
    d["insights_html"] = "".join(ins)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    print("风险", len(R), "条；结论", len(ins), "张")


if __name__ == "__main__":
    main()
