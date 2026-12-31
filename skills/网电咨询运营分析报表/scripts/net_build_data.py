# -*- coding: utf-8 -*-
"""生成网电看板数据（v2，含双线对照）。"""
import json
import os
from gd_config import cfg, params
from gd_dates import validate_range, range_meta, validate_trend
C = cfg()

OUT = C["out"]
RAW = json.load(open(os.path.join(OUT, "net_data_raw.json"), encoding="utf-8"))
WHOLE = RAW["whole"]
DEPT = json.load(open(os.path.join(OUT, "net_dept.json"), encoding="utf-8"))
try:
    SHI = json.load(open(os.path.join(OUT, "dashboard_data.json"), encoding="utf-8"))
except FileNotFoundError:
    SHI = {}   # 没跑过现场时，双线对照相关字段为空
HIST = json.load(open(os.path.join(OUT, "net_hist.json"), encoding="utf-8"))

# 防止跨月或跨日复用上次的 JSON（包括手工生成的旧版历史文件）。
try:
    window = validate_range(RAW["range"], today=C["as_of"])
    period = range_meta(window)
    if window[0].isoformat()[:7] != C["ym"] or DEPT["range"] != period:
        raise ValueError("全院、科室和配置月份的统计区间不一致")
    # 以已抓取的截止日为准，而非以打开/组装当天倒推。
    validate_trend(HIST, window)
except (KeyError, TypeError, ValueError) as exc:
    raise SystemExit(f"网电数据区间校验失败：{exc}；请重跑 net_dept、net_fetch、net_hist") from exc

# 现场双线必须同窗；没有日期元数据或区间不吻合时不展示比较。
if SHI and any((SHI.get("range") or {}).get(k) != v for k, v in period.items()):
    print("现场数据统计区间不一致或缺失，隐藏网电 vs 现场对照")
    SHI = {}


G4 = ["新客首次", "新客二次", "新客", "老客"]
BOARDS = ["颌面整形", "正颌整形", "正畸项目", "整形其他"]
DEPTS3 = ("颌面整形", "正颌整形", "正畸项目")
dept, proj = DEPT["dept"], DEPT["proj"]
dept_tot = dict(dept.get("__total__", {}))
proj_tot = {k: dict(v.get("__total__") or {}) for k, v in proj.items()}

oth = {"visits": dept_tot["visits"] - sum(proj_tot[k]["visits"] for k in DEPTS3),
       "deals": dept_tot["deals"] - sum(proj_tot[k]["deals"] for k in DEPTS3),
       "revenue": dept_tot["revenue"] - sum(proj_tot[k]["revenue"] for k in DEPTS3)}
oth["rate"] = round(oth["deals"] / oth["visits"] * 100, 2) if oth["visits"] else 0
oth["avg"] = round(oth["revenue"] / oth["deals"]) if oth["deals"] else 0
proj_tot["整形其他"] = oth

NON_REAL = {"网电公账", "知医", "单人来院"}
Z = {"visits": 0, "deals": 0, "rate": 0, "revenue": 0, "avg": 0}


def mk(v):
    return {"visits": v.get("visits", 0), "deals": v.get("deals", 0), "rate": v.get("rate", 0),
            "revenue": v.get("revenue", 0), "avg": v.get("avg", 0)}


cons = []
for name, w in WHOLE.items():
    wt, wg = w["total"] or {}, w["groups"] or {}
    d = dept.get(name) if isinstance(dept.get(name), dict) else {}
    dt, dg = (d or {}).get("total") or {}, (d or {}).get("groups") or {}
    pj = {}
    for b in DEPTS3:
        pj[b] = mk(((proj.get(b) or {}).get(name) or {}).get("total") or Z)
    o = {"visits": dt.get("visits", 0) - sum(pj[b]["visits"] for b in DEPTS3),
         "deals": dt.get("deals", 0) - sum(pj[b]["deals"] for b in DEPTS3),
         "revenue": dt.get("revenue", 0) - sum(pj[b]["revenue"] for b in DEPTS3)}
    o["rate"] = round(o["deals"] / o["visits"] * 100, 2) if o["visits"] else 0
    o["avg"] = round(o["revenue"] / o["deals"]) if o["deals"] else 0
    pj["整形其他"] = o

    cons.append({"name": name, "isReal": name not in NON_REAL and "市场部" not in name,
                 "visits": dt.get("visits", 0), "deals": dt.get("deals", 0), "rate": dt.get("rate", 0),
                 "revenue": dt.get("revenue", 0), "avg": dt.get("avg", 0),
                 "groups": {g: mk(dg.get(g) or Z) for g in G4},
                 "whole": mk(wt),
                 "whole_groups": {g: mk(wg.get(g) or Z) for g in G4},
                 "projects": pj})

cons.sort(key=lambda c: -c["whole"]["revenue"])

# 科室客群
dept_groups = {}
for g in G4:
    v = sum((dd.get("groups", {}).get(g) or {}).get("visits", 0) for k, dd in dept.items() if k != "__total__")
    q = sum((dd.get("groups", {}).get(g) or {}).get("deals", 0) for k, dd in dept.items() if k != "__total__")
    r = sum((dd.get("groups", {}).get(g) or {}).get("revenue", 0) for k, dd in dept.items() if k != "__total__")
    dept_groups[g] = {"visits": v, "deals": q, "rate": round(q / v * 100, 2) if v else 0,
                      "revenue": r, "avg": round(r / q) if q else 0}

# 项目 × 客群
project_groups = {}
for b in BOARDS:
    project_groups[b] = {}
    for g in G4:
        if b == "整形其他":
            v = dept_groups[g]["visits"] - sum(project_groups[x][g]["visits"] for x in DEPTS3)
            q = dept_groups[g]["deals"] - sum(project_groups[x][g]["deals"] for x in DEPTS3)
            r = dept_groups[g]["revenue"] - sum(project_groups[x][g]["revenue"] for x in DEPTS3)
        else:
            v = sum(((proj[b].get(n) or {}).get("groups", {}).get(g) or {}).get("visits", 0)
                    for n in proj[b] if n != "__total__")
            q = sum(((proj[b].get(n) or {}).get("groups", {}).get(g) or {}).get("deals", 0)
                    for n in proj[b] if n != "__total__")
            r = sum(((proj[b].get(n) or {}).get("groups", {}).get(g) or {}).get("revenue", 0)
                    for n in proj[b] if n != "__total__")
        project_groups[b][g] = {"visits": v, "deals": q, "rate": round(q / v * 100, 2) if v else 0,
                                "revenue": r, "avg": round(r / q) if q else 0}

# 咨询师 × 项目 × 客群
cpg = {}
for c in cons:
    one = {}
    for b in BOARDS:
        if b == "整形其他":
            one[b] = {}
            for g in G4:
                src = c["groups"][g]
                v = src["visits"] - sum(((proj[x].get(c["name"]) or {}).get("groups", {}).get(g) or {}).get("visits", 0) for x in DEPTS3)
                q = src["deals"] - sum(((proj[x].get(c["name"]) or {}).get("groups", {}).get(g) or {}).get("deals", 0) for x in DEPTS3)
                r = src["revenue"] - sum(((proj[x].get(c["name"]) or {}).get("groups", {}).get(g) or {}).get("revenue", 0) for x in DEPTS3)
                one[b][g] = {"visits": v, "deals": q, "rate": round(q / v * 100, 2) if v else 0,
                             "revenue": r, "avg": round(r / q) if q else 0}
        else:
            one[b] = {g: mk(((proj[b].get(c["name"]) or {}).get("groups", {}).get(g)) or Z) for g in G4}
    cpg[c["name"]] = one

wt_all = {k: sum((c["whole"] or {}).get(k, 0) for c in cons) for k in ("visits", "deals", "revenue")}
wt_all["rate"] = round(wt_all["deals"] / wt_all["visits"] * 100, 2) if wt_all["visits"] else 0
wt_all["avg"] = round(wt_all["revenue"] / wt_all["deals"]) if wt_all["deals"] else 0

net_cohort = {}
for g in G4:
    v = sum(c["whole_groups"][g]["visits"] for c in cons)
    q = sum(c["whole_groups"][g]["deals"] for c in cons)
    r = sum(c["whole_groups"][g]["revenue"] for c in cons)
    net_cohort[g] = {"visits": v, "deals": q, "rate": round(q / v * 100, 2) if v else 0,
                     "revenue": r, "avg": round(r / q) if q else 0}

data = {
    "meta": {"month": C["ym"], "line": "网电", "range": period, "take_date": RAW["take_date"]},
    "consultants": cons, "dept": dept_tot, "dept_groups": dept_groups,
    "project_totals": proj_tot, "project_groups": project_groups,
    "consultant_project_groups": cpg, "whole_total": wt_all,
    "whole_hist": {"months": HIST["months"], "total": HIST["total"], "ranges": HIST["ranges"]},
    "net_cohort": net_cohort,
    "shi_total": ({k: SHI["whole_total"][k] for k in ("visits", "deals", "rate", "revenue", "avg")}
                  if SHI else {}),
    "shi_cohort": SHI.get("whole_cohort_hist", {}).get(C["ym"], {}),
    "shi_people": ({c["name"]: c["whole"] for c in SHI["consultants"]} if SHI else {}),
}

json.dump(data, open(os.path.join(OUT, "net_dashboard_data.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"网电 {len(cons)} 人（真人 {len([c for c in cons if c['isReal']])}）")
print(f"整形 {dept_tot['visits']}/{dept_tot['deals']}/{dept_tot['rate']}%/{dept_tot['revenue']:,.0f}")
print("四板块 " + "  ".join(f"{k}={v['revenue']:,.0f}" for k, v in proj_tot.items()))
print(f"四板块合计 {sum(v['revenue'] for v in proj_tot.values()):,.0f}")
print(f"全院 {wt_all['visits']}/{wt_all['deals']}/{wt_all['rate']}%/{wt_all['revenue']:,.0f}")
print("客群 " + "  ".join(f"{g}={v['revenue']:,.0f}" for g, v in net_cohort.items()))
print("客群闭合:", sum(net_cohort[g]["revenue"] for g in ("新客", "老客")), "vs", wt_all["revenue"])
