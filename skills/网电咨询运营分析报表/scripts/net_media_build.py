# -*- coding: utf-8 -*-
"""生成 媒介×咨询师 数据并写入看板数据。"""
import json
import os
from collections import defaultdict
from gd_config import cfg, params
C = cfg()

OUT = C["out"]
d = json.load(open(os.path.join(OUT, "net_media_people.json"), encoding="utf-8"))
rows = d["rows"]

types = defaultdict(lambda: {"visits": 0, "deals": 0, "revenue": 0, "apply": 0, "sources": set()})
srcs = defaultdict(lambda: {"visits": 0, "deals": 0, "revenue": 0})
mat = defaultdict(lambda: defaultdict(lambda: {"v": 0, "d": 0, "r": 0}))
grp = defaultdict(lambda: {g: {"v": 0, "d": 0, "r": 0} for g in ("新客首次", "新客二次", "新客", "老客")})

for r in rows:
    t, s, n = r["type"], r["source"], r["name"]
    dl = r.get("deals_total", 0)
    T = types[t]
    T["visits"] += r["visits"]; T["deals"] += dl; T["revenue"] += r["revenue"]; T["apply"] += r["apply"]
    T["sources"].add(s)
    S = srcs[(t, s)]
    S["visits"] += r["visits"]; S["deals"] += dl; S["revenue"] += r["revenue"]
    M = mat[n][t]
    M["v"] += r["visits"]; M["d"] += dl; M["r"] += r["revenue"]
    for g, k in (("新客首次", "first"), ("新客二次", "second"), ("新客", "new"), ("老客", "old")):
        grp[t][g]["v"] += r[f"visits_{k}"]
        grp[t][g]["d"] += r[f"deals_{k}"]
        grp[t][g]["r"] += r[f"rev_{k}"]

type_list = []
for k, v in sorted(types.items(), key=lambda x: -x[1]["revenue"]):
    type_list.append({"type": k, "visits": v["visits"], "deals": v["deals"], "revenue": v["revenue"],
                      "apply": v["apply"], "rate": round(v["deals"] / max(v["visits"], 1) * 100, 2),
                      "avg": round(v["revenue"] / v["deals"]) if v["deals"] else 0,
                      "sources": len(v["sources"])})

src_list = []
for (t, s), v in sorted(srcs.items(), key=lambda x: -x[1]["revenue"]):
    src_list.append({"type": t, "source": s, "visits": v["visits"], "deals": v["deals"],
                     "revenue": v["revenue"], "rate": round(v["deals"] / max(v["visits"], 1) * 100, 2)})

p = json.load(open(os.path.join(OUT, "net_dashboard_data.json"), encoding="utf-8"))
if not d.get("range") or d["range"] != (p.get("meta") or {}).get("range"):
    raise SystemExit("媒介数据统计区间与网电看板不一致，请重新抓取、解析再生成")
p["net_media2"] = {
    "types": type_list,
    "sources": src_list,
    "people": rows,
    "matrix": {n: {t: mat[n][t] for t in mat[n]} for n in mat},
    "groups": {t: grp[t] for t in grp},
}
json.dump(p, open(os.path.join(OUT, "net_dashboard_data.json"), "w", encoding="utf-8"), ensure_ascii=False)

print(f"类型 {len(type_list)} / 二级 {len(src_list)} / 咨询师 {len(mat)}")
print(f"合计 来院 {sum(t['visits'] for t in type_list)} / 成交 {sum(t['deals'] for t in type_list)} / "
      f"金额 {sum(t['revenue'] for t in type_list):,.0f}")
for t in type_list:
    print(f"  {t['type'][:12]:<14} {t['visits']:>4} {t['deals']:>4} {t['rate']:>6.2f}% {t['revenue']:>11,.0f} 二级{t['sources']}")
