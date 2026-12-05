# -*- coding: utf-8 -*-
"""构建单月全院分析数据。

科室明细来自 oneSectionLevel1（level1 JSON），全院口径来自 wholeHosipitalSummary（tables JSON）。

用法:
    python build_month.py --level1 _crm_level1_all_oct.json \
                          --tables _report_tables_oct.json \
                          --out   _analysis_oct.json --label 2026-10

输出：{departments, categories, new_old, hospital, whole_groups}
校验不过直接 exit 1，不产出半成品。
"""
import argparse
import json
import sys
from collections import OrderedDict, defaultdict

DEPT_ORDER = ["无创", "整形", "皮肤", "口腔", "皮肤病"]
GROUPS = ["新客首次", "新客二次", "新客", "老客", "合计"]


def num(s):
    if s is None:
        return None
    s = str(s).strip().replace(",", "")
    if s in ("", "-", "--"):
        return None
    if s.endswith("%"):
        try:
            return round(float(s[:-1]) / 100, 6)
        except ValueError:
            return None
    try:
        return float(s)
    except ValueError:
        return None


def norm_dept(s):
    """无创中心 / 皮肤科 / 皮肤病科 → 无创 / 皮肤 / 皮肤病。

    必须精确匹配：`皮肤` 是 `皮肤病` 的子串，用 in 判断会把皮肤病的负业绩
    算进皮肤科。
    """
    s = str(s).strip()
    for suf in ("中心", "科", "部"):
        if s.endswith(suf) and len(s) > len(suf):
            s = s[: -len(suf)]
    return s.strip()


def match_dept(s):
    n = norm_dept(s)
    return n if n in DEPT_ORDER else None


def load_level1(path):
    """列：科室 / 二级分类 / 组别 / 门诊 / 成交 / 成交率 / 金额 / 人均。

    科室级合计行的 group 是 `合计:`（带冒号），category 是 `总合计`；
    二级分类的合计行 group 是 `合计`。两者都收进来会重复累加。
    """
    d = json.load(open(path, encoding="utf-8"))
    recs = []
    for _code, obj in d.items():
        for row in obj["grid"]:
            if len(row) < 7:
                continue
            dept, cat, group = row[0], row[1], row[2]
            if not dept or not group:
                continue
            if group == "合计:":
                group = "合计"
            if group not in GROUPS:
                continue
            recs.append({
                "dept": dept,
                "category": cat or "未分类",
                "group": group,
                "visits": num(row[3]) or 0,
                "deals": num(row[4]) or 0,
                "rate": num(row[5]),
                "revenue": num(row[6]) or 0,
                "avg": num(row[7]) if len(row) > 7 else None,
            })
    return recs


def find_table(tables, tid):
    for t in tables:
        if t.get("id") == tid:
            return [[c["text"] for c in row] for row in t["rows"]]
    raise SystemExit(f"报表里找不到 id={tid} 的表格，结构可能变了")


def build(level1_path, tables_path):
    recs = load_level1(level1_path)

    dept_tot = OrderedDict((d, {"visits": 0.0, "deals": 0.0, "revenue": 0.0}) for d in DEPT_ORDER)
    for r in recs:
        if r["group"] == "合计" and r["category"] == "总合计":
            d = match_dept(r["dept"])
            if d:
                dept_tot[d]["visits"] += r["visits"]
                dept_tot[d]["deals"] += r["deals"]
                dept_tot[d]["revenue"] += r["revenue"]
    for o in dept_tot.values():
        o["rate"] = round(o["deals"] / o["visits"], 6) if o["visits"] else None
        o["avg"] = round(o["revenue"] / o["deals"], 2) if o["deals"] else None

    cats = [r for r in recs if r["group"] == "合计" and r["category"] != "总合计"]
    cats.sort(key=lambda x: -x["revenue"])

    new_old = defaultdict(dict)
    for r in recs:
        if r["group"] in ("新客", "老客") and r["category"] == "总合计":
            d = match_dept(r["dept"])
            if d:
                new_old[d][r["group"]] = r["revenue"]

    tables = json.load(open(tables_path, encoding="utf-8"))
    left = find_table(tables, "report1_$_left")
    data = find_table(tables, "report1")

    def row_at(i):
        d = data[i]
        if len(d) < 5:
            return {"visits": None, "deals": None, "rate": None, "revenue": None, "avg": None}
        return {"visits": num(d[0]), "deals": num(d[1]), "rate": num(d[2]),
                "revenue": num(d[3]), "avg": num(d[4])}

    # 全院合计 = 最后一个有门诊量的行（再往后是总金额行、说明行）
    idx_total = None
    for i in range(len(data) - 1, -1, -1):
        if row_at(i)["visits"] is not None:
            idx_total = i
            break
    if idx_total is None:
        raise SystemExit("主表里找不到有门诊量的行")

    # 费用行以「检验」开头（不是合计上一行——不同月份行数不同）
    fee_idx = next((i for i, d in enumerate(data) if d and d[0] == "检验"), None)
    fee_row = data[fee_idx] if fee_idx is not None else []
    fee_left = left[fee_idx] if fee_idx is not None and fee_idx < len(left) else []

    # 总金额行：9 列且第二格是百万级金额
    total_amount = None
    for d in data:
        if len(d) == 9:
            v = num(d[1])
            if v and v > 1_000_000:
                total_amount = v
                break

    hospital = row_at(idx_total)
    groups_whole = OrderedDict()
    for off, name in zip(range(-4, 1), GROUPS):
        groups_whole[name] = row_at(idx_total + off)

    return {
        "departments": dict(dept_tot),
        "categories": cats,
        "new_old": {k: dict(v) for k, v in new_old.items()},
        "hospital": {
            **hospital,
            "order_revenue": hospital["revenue"],
            "total_amount": total_amount,
            "lab": num(fee_row[1]) if len(fee_row) > 1 else None,
            "inpatient": num(fee_row[3]) if len(fee_row) > 3 else None,
            "prepay": num(fee_row[5]) if len(fee_row) > 5 else None,
            "auxiliary": num(fee_left[1]) if len(fee_left) > 1 else None,
        },
        "whole_groups": groups_whole,
    }


def validate(res, label):
    h = res["hospital"]
    dept_sum = sum(v["revenue"] for v in res["departments"].values())
    nw = sum(v.get("新客", 0) for v in res["new_old"].values())
    ow = sum(v.get("老客", 0) for v in res["new_old"].values())
    chk = (h["order_revenue"] or 0) + (h["inpatient"] or 0) + (h["lab"] or 0) + (h["auxiliary"] or 0)

    print(f"=== {label} ===")
    for d in DEPT_ORDER:
        o = res["departments"][d]
        print(f"  {d:<4} 门诊{o['visits']:>5.0f} 成交{o['deals']:>4.0f} "
              f"转化{(o['rate'] or 0)*100:>5.1f}% 业绩 {o['revenue']:>12,.0f}")
    print(f"  科室加总 {dept_sum:,.0f}")
    print(f"  新客 {nw:,.0f} + 老客 {ow:,.0f} = {nw+ow:,.0f}")
    print(f"  全院 门诊 {h['visits']:.0f} / 成交 {h['deals']:.0f} / 转化 {(h['rate'] or 0)*100:.2f}%")
    print(f"  开单 {h['order_revenue']:,.0f} + 住院 {h['inpatient'] or 0:,.0f} "
          f"+ 检验 {h['lab'] or 0:,.0f} + 辅助 {h['auxiliary'] or 0:,.0f} = {chk:,.0f}")
    print(f"  总金额 {h['total_amount']:,.0f}")

    ok = True
    if h["total_amount"] and abs(chk - h["total_amount"]) > 1:
        print(f"  ❌ 总金额不闭合，差 {chk - h['total_amount']:+,.0f}")
        ok = False
    else:
        print("  ✅ 总金额闭合")
    if abs((nw + ow) - dept_sum) > 1:
        print(f"  ❌ 新老客与科室加总不符，差 {(nw + ow) - dept_sum:+,.0f}")
        ok = False
    else:
        print("  ✅ 新老客分项 = 科室加总")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level1", required=True)
    ap.add_argument("--tables", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    a = ap.parse_args()

    res = build(a.level1, a.tables)
    ok = validate(res, a.label or a.out)
    if not ok:
        sys.exit(1)
    json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"  已写入 {a.out}")


if __name__ == "__main__":
    main()
