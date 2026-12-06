# -*- coding: utf-8 -*-
"""抓网电：全院表 + 整形科室口径 + 4 板块 Level2，输出 net_data_raw.json。"""
import json
import os
import urllib.request
from html.parser import HTMLParser
from gd_config import cfg, params
C = cfg()

UID = C["userid"]
BASE = C["report_base"] + "/showReport.jsp"
PARAMS = ("&scale=100&w=1906&needQuery=1&sdate=2026-11-01&edate=2026-11-30"
          "&orgid=100&isadmin=NORMAL&userid=" + UID +
          "&group=&emptype=&custlevel=&isOlap=&foldOnBegin=&deptempid=&grouporg="
          "&company=&ismtype=&datetype=&datatype=&ym=2026-11&years=2026"
          "&needFunctionBar=0&border=border%3A1px+solid+blue")
OUT = C["out"]
GUID = {"颌面整形": "3EA1105732D74ED8A0E990622F5A8C22",
        "正颌整形": "575D824EA39847328BDAAA0900AB17C3",
        "正畸项目": "64B0983DFF2649FB9854AFCA00BA689A"}


from net_lib import T, fetch, num, parse, PARAMS, GUID, OUT


if __name__ == '__main__':
    # ---- 全院 ----
    nw = json.load(open(os.path.join(OUT, "net_whole.json"), encoding="utf-8"))
    whole = parse(nw["main"], nw["left"])
    print(f"网电全院：{len(whole)} 人")
    tot = {"visits": 0, "deals": 0, "revenue": 0}
    for n, d in whole.items():
        if d["total"]:
            tot["visits"] += d["total"]["visits"]
            tot["deals"] += d["total"]["deals"]
            tot["revenue"] += d["total"]["revenue"]
    print(f"逐人相加：{tot['visits']} / {tot['deals']} / {tot['revenue']:,.0f}  （报表合计 616/378/4,646,918）")

    # ---- 整形科室口径 ----
    m, l = fetch("netConsultantLevel1.rpx", "netConsultantLevel1_arg.rpx", "&section=PLASTIC")
    dept = parse(m, l)
    print(f"\n整形科室口径：{len(dept)} 人")
    for n, d in list(dept.items())[:5]:
        t = d["total"]
        print(f"  {n:<10} {t['visits']:>4} {t['deals']:>4} {t['rate']:>6.2f}% {t['revenue']:>10,.0f}")

    # ---- 4 板块 Level2 ----
    proj = {}
    for pname, g in GUID.items():
        try:
            m2, l2 = fetch("netConsultantLevel2.rpx", "netConsultantLevel2_arg.rpx",
                           f"&section=PLASTIC&typename={g}")
            proj[pname] = parse(m2, l2)
            s = sum((d["total"] or {}).get("revenue", 0) for d in proj[pname].values())
            print(f"  {pname}: {len(proj[pname])} 人 / 合计 {s:,.0f}")
        except Exception as e:
            print(f"  {pname} 失败: {type(e).__name__} {e}")

    json.dump({"whole": whole, "dept": dept, "proj": proj}, open(os.path.join(OUT, "net_data_raw.json"), "w",
              encoding="utf-8"), ensure_ascii=False)
    print("\n已存 net_data_raw.json")
