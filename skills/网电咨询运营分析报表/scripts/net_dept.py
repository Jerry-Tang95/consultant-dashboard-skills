# -*- coding: utf-8 -*-
"""网电 Level1/Level2 解析（姓名内嵌在首列）。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_lib as nb
from gd_dates import range_meta, report_window
C = nb.C

OUT = C["out"]
GUID = {"颌面整形": "3EA1105732D74ED8A0E990622F5A8C22",
        "正颌整形": "575D824EA39847328BDAAA0900AB17C3",
        "正畸项目": "64B0983DFF2649FB9854AFCA00BA689A"}
GROUPS = ["新客首次", "新客二次", "新客", "老客"]


def parse2(main):
    out, cur = {}, None
    for row in main:
        if len(row) < 6:
            continue
        name, g = row[0].strip(), row[1].strip()
        if g not in GROUPS + ["合计"]:
            continue
        v = [nb.num(x) for x in row[2:7]]
        rec = {"visits": int(v[0]), "deals": int(v[1]), "rate": v[2], "revenue": v[3], "avg": v[4]}
        if name in ("", "汇总", "合计"):
            out.setdefault("__total__", rec)
            continue
        if name not in out:
            out[name] = {"groups": {}, "total": None}
        if g == "合计":
            out[name]["total"] = rec
        else:
            out[name]["groups"][g] = rec
    return out


period = range_meta(report_window(C["ym"], today=C["as_of"]))
m, _ = nb.fetch("netConsultantLevel1.rpx", "netConsultantLevel1_arg.rpx", "&section=PLASTIC")
dept = parse2(m)
print(f"整形 · 网电：{len([k for k in dept if k != '__total__'])} 人")
t = dept.get("__total__")
print(f"科室合计：{t['visits']} / {t['deals']} / {t['rate']}% / {t['revenue']:,.0f} / 人均 {t['avg']:,.0f}")
s = sum((d['total'] or {}).get('revenue', 0) for k, d in dept.items() if k != '__total__')
print(f"逐人相加业绩：{s:,.0f}")

proj = {}
for pname, g in GUID.items():
    m2, _ = nb.fetch("netConsultantLevel2.rpx", "netConsultantLevel2_arg.rpx",
                     f"&section=PLASTIC&typename={g}")
    pr = parse2(m2)
    proj[pname] = pr
    tt = pr.get("__total__", {})
    print(f"  {pname}: {len([k for k in pr if k != '__total__'])} 人 / {tt.get('visits')} / "
          f"{tt.get('deals')} / {tt.get('revenue', 0):,.0f}")

json.dump({"range": period, "dept": dept, "proj": proj}, open(os.path.join(OUT, "net_dept.json"), "w", encoding="utf-8"),
          ensure_ascii=False)
print("已存 net_dept.json")
