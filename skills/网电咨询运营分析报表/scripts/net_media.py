# -*- coding: utf-8 -*-
"""解析网电媒介/渠道表 → 结构化 JSON。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_lib as nb
from gd_dates import range_meta, report_window
C = nb.C

OUT = C["out"]
period = range_meta(report_window(C["ym"], today=C["as_of"]))
m, l = nb.fetch("netConsultantMediaChannel.rpx", "netConsultantMediaChannel_arg.rpx")

# 列: 0建档 1预约 2预约率 3一级预约 4来院首 5来院次 6来院新 7来院老 8来院总 9首诊率
#     10成交首 11成交次 12成交新 13成交老 14成交总 15成交率
#     16额首 17额次 18额新 19额老 20总额 21人均
def row(rec):
    v = [nb.num(x) for x in rec[:22]]
    while len(v) < 22:
        v.append(0)
    return {"apply": int(v[0]), "appoint": int(v[1]), "appoint_rate": v[2], "first_appoint": int(v[3]),
            "visits_first": int(v[4]), "visits_second": int(v[5]), "visits_new": int(v[6]),
            "visits_old": int(v[7]), "visits": int(v[8]), "first_visit_rate": v[9],
            "deals_first": int(v[10]), "deals_second": int(v[11]), "deals_new": int(v[12]),
            "deals_old": int(v[13]), "deals": int(v[14]), "rate": v[15],
            "rev_first": v[16], "rev_second": v[17], "rev_new": v[18], "rev_old": v[19],
            "revenue": v[20], "avg": v[21]}


def lab(i):
    return [x for x in (l[i] if i < len(l) else []) if x]


types, sources, people = [], [], []
grand = None
for i in range(len(m)):
    p = lab(i)
    if len(p) < 4:
        continue
    t1, t2, grp, who = p[0], p[1], p[2], p[3]
    if t1 == "报表说明：":
        continue
    r = row(m[i])
    r.update({"type": t1, "source": t2, "group": grp, "name": who})
    if t1.startswith("汇总") and t2.startswith("汇总"):
        grand = r
    elif t2.startswith("汇总") and who.startswith("汇总"):
        types.append(r)
    elif who.startswith("汇总") and grp.startswith("汇总"):
        sources.append(r)
    elif not who.startswith("小计"):
        people.append(r)

print(f"一级媒介 {len(types)} 个 / 二级 {len(sources)} 个 / 咨询师行 {len(people)}")
print(f"全表合计 来院 {grand['visits']} 成交 {grand['deals']} 金额 {grand['revenue']:,.0f} 率 {grand['rate']:.2f}%")
print(f"一级相加   来院 {sum(t['visits'] for t in types)} 成交 {sum(t['deals'] for t in types)} 金额 {sum(t['revenue'] for t in types):,.0f}")
print(f"二级相加   来院 {sum(s['visits'] for s in sources)} 成交 {sum(s['deals'] for s in sources)} 金额 {sum(s['revenue'] for s in sources):,.0f}")
print("\n一级明细：")
for t in sorted(types, key=lambda x: -x["revenue"]):
    kids = [s for s in sources if s["type"] == t["type"]]
    print(f"  {t['type'][:16]:<18} 来院{t['visits']:>5} 成交{t['deals']:>4} {t['rate']:>6.2f}% {t['revenue']:>12,.0f} 二级{len(kids)}个")

json.dump({"range": period, "types": types, "sources": sources, "people": people, "grand": grand},
          open(os.path.join(OUT, "net_media.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("\n已存 net_media.json")
