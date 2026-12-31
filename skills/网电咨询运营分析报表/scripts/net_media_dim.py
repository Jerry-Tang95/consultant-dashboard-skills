# -*- coding: utf-8 -*-
"""解析 v4：状态机识别 类型/来源/咨询师。"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_lib as nb
from gd_dates import range_meta, report_window, validate_range
C = nb.C

OUT = C["out"]
ap = argparse.ArgumentParser()
ap.add_argument("--source-start", help="手工抓取 net_media_med.json 时实际使用的 sdate")
ap.add_argument("--source-end", help="手工抓取时实际使用的 edate")
a = ap.parse_args()
d = json.load(open(os.path.join(OUT, "net_media_med.json"), encoding="utf-8"))
try:
    if bool(a.source_start) != bool(a.source_end):
        raise ValueError("必须同时指定 --source-start 和 --source-end")
    period = {"sdate": a.source_start, "edate": a.source_end} if a.source_start else d["range"]
    validate_range(period, today=C["as_of"])
    if d.get("range") and d["range"] != period:
        raise ValueError("声明的源区间和 JSON 元数据不一致")
    if period != range_meta(report_window(C["ym"], today=C["as_of"])):
        raise ValueError("媒介数据实际统计区间与当期区间不一致")
except (KeyError, TypeError, ValueError) as exc:
    ap.error(f"媒介源区间校验失败: {exc}；请重新抓取并注明实际 sdate/edate")
L, M = d["left"], d["main"]
PERSON = re.compile(r"^(.*?)\s*\((\d+)\)$")
SKIP = ("小计：", "汇总：")

KNOWN = set()
for _i in range(len(M)):
    _r = L[_i] if _i < len(L) else []
    if len(_r) >= 3 and PERSON.match(_r[2] or ""):
        KNOWN.add(_r[0])
print("已知类型", len(KNOWN), sorted(KNOWN))

rows = []
cur_type, cur_src = "", ""
for i in range(len(M)):
    raw = L[i] if i < len(L) else []
    if not raw or str(raw[0]).startswith("报表说明"):
        continue
    raw = [x for x in raw]
    who = None
    if len(raw) >= 3 and PERSON.match(raw[2] or ""):
        cur_type, cur_src, who = raw[0], raw[1], raw[2]
    elif len(raw) >= 2 and PERSON.match(raw[1] or ""):
        who = raw[1]
        if raw[0] not in SKIP:
            if raw[0] in KNOWN:
                cur_type = raw[0]
            else:
                cur_src = raw[0]
    elif PERSON.match(raw[0] or ""):
        who = raw[0]
        if len(raw) >= 2 and raw[1] not in SKIP and not PERSON.match(raw[1] or ""):
            cur_src = raw[1]
    if not who:
        continue
    name, emp = PERSON.match(who).groups()
    v = [nb.num(x) for x in M[i][:22]] + [0] * 22
    rows.append({
        "type": cur_type, "source": (cur_src or "").strip() or "未填写", "name": name, "emp": emp,
        "apply": int(v[0]), "appoint": int(v[1]), "first_appoint": int(v[3]),
        "visits_first": int(v[4]), "visits_second": int(v[5]), "visits_new": int(v[6]),
        "visits_old": int(v[7]), "visits": int(v[8]),
        "deals_first": int(v[10]), "deals_second": int(v[11]), "deals_new": int(v[12]),
        "deals_old": int(v[13]), "deals_total": int(v[14]),
        "rev_first": v[16], "rev_second": v[17], "rev_new": v[18], "rev_old": v[19],
        "revenue": v[20], "avg": v[21],
    })

tv = sum(r["visits"] for r in rows)
td = sum(r["deals_new"] + r["deals_old"] for r in rows)
trv = sum(r["revenue"] for r in rows)
print(f"咨询师行 {len(rows)} ｜ 来院 {tv} 成交 {td} 金额 {trv:,.0f}（报表 616 / 376 / 4,646,918）")

bys = defaultdict(lambda: {"visits": 0, "deals": 0, "revenue": 0, "apply": 0})
bysrc = defaultdict(lambda: {"visits": 0, "deals": 0, "revenue": 0})
for r in rows:
    b = bys[r["type"]]
    b["visits"] += r["visits"]; b["deals"] += r["deals_new"] + r["deals_old"]
    b["revenue"] += r["revenue"]; b["apply"] += r["apply"]
    s = bysrc[(r["type"], r["source"])]
    s["visits"] += r["visits"]; s["deals"] += r["deals_new"] + r["deals_old"]; s["revenue"] += r["revenue"]

print(f"\n类型 {len(bys)} / 二级 {len(bysrc)}")
for k, v in sorted(bys.items(), key=lambda x: -x[1]["revenue"]):
    print(f"  {k[:14]:<16} 建档{v['apply']:>5} 来院{v['visits']:>4} 成交{v['deals']:>4} "
          f"{v['deals']/max(v['visits'],1)*100:>6.2f}% {v['revenue']:>12,.0f}")

json.dump({"range": period, "rows": rows}, open(os.path.join(OUT, "net_media_people.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("已存 net_media_people.json")
