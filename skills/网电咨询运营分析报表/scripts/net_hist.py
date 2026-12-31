# -*- coding: utf-8 -*-
"""动态抓网电整月趋势或上月同期 + 客群，输出 net_hist.json。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_lib as nb
from gd_dates import trend_windows, range_meta
C = nb.C

OUT = C["out"]
G4 = ["新客首次", "新客二次", "新客", "老客"]


def fetch_month(ym, eday):
    return nb.fetch("netConsultant.rpx", "netConsultant_arg.rpx", ym=ym, end_day=int(eday))


def summarize(m, l):
    tot, groups = None, {}
    for i in range(len(m)):
        lab = [x for x in (l[i] if i < len(l) else []) if x]
        if len(lab) < 2 or lab[0] != "合计":
            continue
        g = lab[-1]
        v = [nb.num(x) for x in m[i][:5]]
        rec = {"visits": int(v[0]), "deals": int(v[1]), "rate": v[2], "revenue": v[3], "avg": v[4]}
        if g == "合计":
            tot = rec
        elif g in G4:
            groups[g] = rec
    return tot, groups



def main():
    windows = trend_windows(C["ym"], today=C["as_of"])
    res = {}
    ranges = []
    for window in windows:
        start, end = window
        ym = start.isoformat()[:7]
        t, g = summarize(*fetch_month(ym, end.day))
        if t is None:
            raise SystemExit(f"{start}~{end} 未返回合计行，停止生成历史趋势")
        ranges.append(range_meta(window))
        res[ym] = {"total": t, "groups": g}
        print(f"{start}~{end}", t, "| 客群", {k: v["revenue"] for k, v in g.items()})
    out = {"months": list(res), "ranges": ranges,
           "total": [x["total"] for x in res.values()],
           "groups": {m: res[m]["groups"] for m in res}}
    json.dump(out, open(os.path.join(OUT, "net_hist.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("已存 net_hist.json")


if __name__ == "__main__":
    main()
