# -*- coding: utf-8 -*-
"""网电「本月至今」速览：抓当月 1 日~昨天，并抓上月同期做对比，出一页 HTML。

月度看板要整月数据才算得准（环比、三月趋势），月中想看进度用这个。
用法：
    python net_mtd.py --ym 2026-12 --ed 2026-12-05
"""
import argparse
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_lib as nb
from gd_config import cfg

TPL = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>网电咨询 · {ym_cn}至今</title>
<style>
:root{{--navy:#16324F;--navy2:#2A5478;--gold:#B8894A;--red:#A63D4E;--green:#2E7355;
--ink:#1E2C38;--muted:#6C7C8A;--bg:#F3F1ED;--card:#fff;--line:#E2DCD3}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif;background:var(--bg);color:var(--ink);font-size:14px}}
main{{max-width:1180px;margin:0 auto;padding:34px 28px 70px}}
h1{{font-size:24px;color:var(--navy);font-weight:800}}
.sub{{font-size:13px;color:var(--muted);margin-top:8px}}
.rule{{width:52px;height:3px;background:var(--gold);margin:14px 0 22px}}
.kpis{{display:grid;grid-template-columns:repeat(5,1fr);gap:14px}}
.kpi{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 18px}}
.kpi .k{{font-size:12px;color:var(--muted);margin-bottom:8px}}
.kpi .v{{font-size:28px;font-weight:800;color:var(--navy)}}
.kpi .v small{{font-size:13px;color:var(--muted);font-weight:600}}
.kpi .d{{font-size:11.5px;margin-top:6px;font-weight:700}}
.up{{color:var(--green)}} .down{{color:var(--red)}} .mut{{color:#9AA5AF}}
.card{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin-top:16px}}
.card h3{{font-size:15px;color:var(--navy);margin-bottom:4px}}
.card .s{{font-size:12px;color:var(--muted);margin-bottom:12px}}
table{{width:100%;border-collapse:collapse;font-size:12.5px}}
th{{background:#F5F2EC;color:var(--navy);font-weight:700;padding:9px 10px;text-align:right;border-bottom:1px solid var(--line)}}
td{{padding:8px 10px;text-align:right;border-bottom:1px solid #F1ECE3;font-variant-numeric:tabular-nums}}
th:first-child,td:first-child{{text-align:left}}
tr:hover td{{background:#FBF7F0}}
.rate{{font-weight:700}} .hi{{color:#1F6B4C}} .mid{{color:#8A6A2E}} .lo{{color:#A63D4E}}
.notes{{font-size:12px;color:#41525F;line-height:1.9;padding-left:18px}}
.tag{{display:inline-block;font-size:11px;background:#F1E7D6;color:#8A6A2E;border-radius:20px;padding:2px 9px;margin-left:8px}}
</style></head><body><main>
<h1>网电咨询 · {ym_cn}至今 <span class="tag">{days} 天</span></h1>
<div class="sub">统计区间 {start} ~ {end}｜全院口径｜对比：上月同期 {pstart} ~ {pend}</div>
<div class="rule"></div>
<div class="kpis">{kpis}</div>

<div class="card"><h3>客群结构</h3><div class="s">新客拆首次/二次；三个成交率分开看</div>
<table><thead><tr><th>客群</th><th>来院</th><th>成交</th><th>成交率</th><th>成交额</th><th>人均</th></tr></thead>
<tbody>{cohort}</tbody></table></div>

<div class="card"><h3>咨询师榜</h3><div class="s">按成交额排序，共 {n_people} 人（含零业绩）</div>
<table><thead><tr><th>咨询师</th><th>来院</th><th>成交</th><th>成交率</th><th>成交额</th><th>人均</th></tr></thead>
<tbody>{people}</tbody></table></div>

<div class="card"><h3>口径说明</h3>
<ul class="notes">
<li>数据源：CRM <b>netConsultant.rpx</b>（网电全院），按人去重；区间 {start} ~ {end}，共 {days} 天。</li>
<li><b>这是「本月至今」速览，不是月度看板</b>：不做三月趋势、不做全月环比；与上月对比用的是<b>同期</b>（{pstart} ~ {pend}）。</li>
<li>逐人相加 {visits} 来院 / {deals} 成交 / {revenue} 元，与报表合计通常差几百元（归属与四舍五入）。</li>
<li>月末出正式月度看板（含三因子归因、媒介 × 咨询师矩阵、二级来源下钻）。</li>
</ul></div>
</main></body></html>"""


def total(rows):
    t = {"visits": 0, "deals": 0, "revenue": 0.0}
    for d in rows.values():
        g = d.get("total") or {}
        t["visits"] += g.get("visits", 0)
        t["deals"] += g.get("deals", 0)
        t["revenue"] += g.get("revenue", 0)
    t["rate"] = t["deals"] / t["visits"] * 100 if t["visits"] else 0
    t["avg"] = t["revenue"] / t["deals"] if t["deals"] else 0
    return t


ORIG = nb.PARAMS          # 原始参数（2026-11 区间），每次都从这里改，避免二次替换失效


def fetch(ym, sday, eday):
    nb.PARAMS = (ORIG.replace("2026-11-01", f"{ym}-{sday:02d}")
                     .replace("2026-11-30", f"{ym}-{eday:02d}")
                     .replace("ym=2026-11", f"ym={ym}")
                     .replace("years=2026", "years=" + ym[:4]))
    main, left = nb.fetch("netConsultant.rpx", "netConsultant_arg.rpx", "")
    nb.PARAMS = ORIG
    return nb.parse(main, left)


def money(v):
    return f"{round(v):,}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ym", required=True)
    ap.add_argument("--ed", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    ym = a.ym
    y, m = map(int, ym.split("-"))
    if a.ed:
        end = dt.date.fromisoformat(a.ed)
    else:
        end = dt.date.today() - dt.timedelta(days=1)
    start = dt.date(y, m, 1)
    days = (end - start).days + 1

    # 上月同期
    pm_y, pm_m = (y, m - 1) if m > 1 else (y - 1, 12)
    pstart = dt.date(pm_y, pm_m, 1)
    last_day = (dt.date(pm_y + (pm_m == 12), (pm_m % 12) + 1, 1) - dt.timedelta(days=1)).day
    pend = dt.date(pm_y, pm_m, min(end.day, last_day))

    cur = fetch(ym, 1, end.day)
    prev = fetch(f"{pm_y}-{pm_m:02d}", 1, pend.day)
    T, P = total(cur), total(prev)

    def dl(c, p, unit="%"):
        if not p:
            return '<span class="mut">—</span>'
        d = (c - p) if unit == "pt" else (c - p) / abs(p) * 100
        cls = "up" if d >= 0 else "down"
        return f'<span class="{cls}">{"▲" if d>=0 else "▼"} {abs(d):.1f}{unit} 同期</span>'

    kpis = "".join(f"""<div class="kpi"><div class="k">{k}</div>
      <div class="v">{v}</div><div class="d">{dl(c, p, u)}</div></div>"""
                   for k, v, c, p, u in [
                       ("来院量", f"{T['visits']} <small>人次</small>", T["visits"], P["visits"], "%"),
                       ("成交", f"{T['deals']} <small>单</small>", T["deals"], P["deals"], "%"),
                       ("成交率", f"{T['rate']:.2f}%", T["rate"], P["rate"], "pt"),
                       ("业绩", f"¥{money(T['revenue'])}", T["revenue"], P["revenue"], "%"),
                       ("人均", f"¥{money(T['avg'])}", T["avg"], P["avg"], "%"),
                   ])

    agg = {k: {"visits": 0, "deals": 0, "revenue": 0.0} for k in ("新客首次", "新客二次", "新客", "老客")}
    for d in cur.values():
        for k in agg:
            g = (d.get("groups") or {}).get(k) or {}
            agg[k]["visits"] += g.get("visits", 0)
            agg[k]["deals"] += g.get("deals", 0)
            agg[k]["revenue"] += g.get("revenue", 0)

    def row(name, v, dd, am):
        r = dd / v * 100 if v else 0
        cls = "hi" if r >= 60 else "mid" if r >= 30 else "lo"
        return (f"<tr><td><b>{name}</b></td><td>{v}</td><td>{dd}</td>"
                f'<td class="rate {cls}">{r:.1f}%</td><td>{money(am)}</td>'
                f"<td>{money(am/dd) if dd else '—'}</td></tr>")

    cohort = "".join(row(k, v["visits"], v["deals"], v["revenue"]) for k, v in agg.items())

    people = []
    for n, d in cur.items():
        t = d.get("total") or {}
        if (t.get("visits") or 0) == 0 and (t.get("revenue") or 0) == 0:
            continue
        people.append((n, t))
    people.sort(key=lambda x: -(x[1].get("revenue") or 0))
    prow = "".join(row(n.replace("(", "<small>(").replace(")", ")</small>"),
                        t.get("visits", 0), t.get("deals", 0), t.get("revenue", 0))
                 for n, t in people)

    html = TPL.format(
        ym_cn=f"{y}年{m}月", days=days, start=start, end=end,
        pstart=pstart, pend=pend, kpis=kpis, cohort=cohort,
        people=prow, n_people=len(people),
        visits=T["visits"], deals=T["deals"], revenue=money(T["revenue"]),
    )

    out = a.out or cfg()["out"]
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, f"网电咨询_{y}-{m:02d}_至今.html")
    open(p, "w", encoding="utf-8").write(html)
    print("写出", p, os.path.getsize(p), "字节")
    print(f"{start}~{end}（{days} 天）：来院 {T['visits']} / 成交 {T['deals']} / {T['rate']:.2f}% / {T['revenue']:,.0f} / 人均 {T['avg']:,.0f}")


if __name__ == "__main__":
    main()
