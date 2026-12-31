# -*- coding: utf-8 -*-
"""抓网电：全院表 + 整形科室口径 + 4 板块 Level2，输出 net_data_raw.json。"""
import json
import os
from net_lib import C, fetch, parse, GUID, OUT
from gd_dates import report_window, range_meta


if __name__ == '__main__':
    # ---- 全院 ----
    window = report_window(C["ym"], today=C["as_of"])
    period = range_meta(window)
    # 本次按指定月份直接取全院表，不复用无法确认日期的旧 net_whole.json。
    main, left = fetch("netConsultant.rpx", "netConsultant_arg.rpx")
    whole = parse(main, left)
    json.dump({"main": main, "left": left, "range": period},
              open(os.path.join(OUT, "net_whole.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"网电全院：{len(whole)} 人")
    tot = {"visits": 0, "deals": 0, "revenue": 0}
    for n, d in whole.items():
        if d["total"]:
            tot["visits"] += d["total"]["visits"]
            tot["deals"] += d["total"]["deals"]
            tot["revenue"] += d["total"]["revenue"]
    print(f"逐人相加：{tot['visits']} / {tot['deals']} / {tot['revenue']:,.0f}")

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

    json.dump({"range": period, "take_date": str(C["as_of"]), "whole": whole, "dept": dept, "proj": proj}, open(os.path.join(OUT, "net_data_raw.json"), "w",
              encoding="utf-8"), ensure_ascii=False)
    print("\n已存 net_data_raw.json")
