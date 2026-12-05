# -*- coding: utf-8 -*-
"""抓 9/10 月网电全院合计 + 客群，输出 net_hist.json。"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_lib as nb
from gd_config import cfg, params
C = cfg()

BASE = C["report_base"] + "/showReport.jsp"
OUT = C["out"]
G4 = ["新客首次", "新客二次", "新客", "老客"]


def fetch_month(ym, eday):
    params = (nb.PARAMS.replace("2026-11-01", f"{ym}-01")
              .replace("2026-11-30", f"{ym}-{eday}")
              .replace("ym=2026-11", f"ym={ym}")
              .replace("years=2026", "years=" + ym[:4]))
    url = f"{BASE}?rpx=netConsultant.rpx&form=netConsultant_arg.rpx{params}"
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                                 timeout=120).read()
    p = nb.T()
    p.feed(raw.decode("utf-8", errors="replace"))
    return ([[("" if v is None else v) for v in r] for r in p.tab["main"] if r],
            [[("" if v is None else v) for v in r] for r in p.tab["left"] if r])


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


res = {}
for ym, ed in (("2026-09", "30"), ("2026-10", "31")):
    t, g = summarize(*fetch_month(ym, ed))
    res[ym] = {"total": t, "groups": g}
    print(ym, t, "| 客群", {k: v["revenue"] for k, v in g.items()})

# 11 月：直接复用已抓的 net_whole.json（含 left）
nw = json.load(open(os.path.join(OUT, "net_whole.json"), encoding="utf-8"))
t11, g11 = summarize(nw["main"], nw["left"])
res["2026-11"] = {"total": t11, "groups": g11}
print("2026-11", t11, "| 客群", {k: v["revenue"] for k, v in g11.items()})

out = {"months": ["2026-09", "2026-10", "2026-11"],
       "total": [res[m]["total"] for m in ["2026-09", "2026-10", "2026-11"]],
       "groups": {m: res[m]["groups"] for m in res}}
json.dump(out, open(os.path.join(OUT, "net_hist.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("已存 net_hist.json")
