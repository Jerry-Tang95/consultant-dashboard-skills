# -*- coding: utf-8 -*-
"""现场：抓一个月的全部数据，组装成看板用的 dashboard_data.json。

数据源（全部 HTTP，无需浏览器）：
    fieldConsultant.rpx          全院 × 咨询师 × 客群
    fieldConsultantLevel1.rpx    整形科室 × 咨询师 × 客群
    fieldConsultantLevel2.rpx    项目 × 咨询师 × 客群（3 个板块）
    mediaSource.rpx              一级/二级媒介 × 客群
    custChannel.rpx              渠道 × 客群

用法：
    python field_month.py --ym 2026-12 --out D:\\DSH\\整形运营分析_2026-12
"""
import argparse
import calendar
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_lib as nb
from gd_config import cfg

GROUPS = ["新客首次", "新客二次", "新客", "老客", "合计"]
TOTAL_KEYS = ("合计", "合计:", "汇总", "汇总:")
PROJ_GUID = {"颌面整形": "3EA1105732D74ED8A0E990622F5A8C22",
             "正颌整形": "575D824EA39847328BDAAA0900AB17C3",
             "正畸项目": "64B0983DFF2649FB9854AFCA00BA689A"}
NON_REAL = {"现场公账", "单人来院"}


def total_of(rows):
    """优先取 parse 出来的「合计」条目，否则逐人相加。"""
    tot = rows.pop("合计", None)
    if tot:
        return tot
    agg = {"visits": 0, "deals": 0, "revenue": 0.0}
    for rec in rows.values():
        t = rec.get("total") or {}
        for k in agg:
            agg[k] += t.get(k, 0)
    agg["rate"] = round(agg["deals"] / agg["visits"] * 100, 2) if agg["visits"] else 0
    agg["avg"] = round(agg["revenue"] / agg["deals"], 2) if agg["deals"] else 0
    return agg


SECTIONS = ["NONINVASIVE", "PLASTIC", "SKIN", "STOMATOLOGY", "CNMED"]


def dept_hist_same_window(ym, end_day, pym):
    """5 个科室同窗口合计（oneSectionLevel1），用于科室贡献的同口径环比。"""
    def tot(sec, month):
        m, _ = fetch("oneSectionLevel1.rpx", "oneSectionLevel1_arg.rpx", f"&section={sec}", month, end_day)
        for row in m:
            if len(row) > 7 and row[1].strip() == "总合计" and row[2].strip() in ("合计", "合计:"):
                return {"visits": int(num(row[3])), "deals": int(num(row[4])),
                        "rate": num(row[5]), "revenue": num(row[6]), "avg": num(row[7])}
        return None

    out = {}
    for sec in SECTIONS:
        c, pv = tot(sec, ym), tot(sec, pym)
        if c and pv:
            out[sec] = [pv, c]
    return out


GROUP_ORDER = ["新客首次", "新客二次", "新客", "老客"]


def rows7(name, rec):
    """一个名字 → 5 行原始数据（4 客群 + 合计），7 列。"""
    out = []
    for g in GROUP_ORDER + ["合计"]:
        v = (rec.get("total") if g == "合计" else (rec.get("groups") or {}).get(g)) or zero()
        out.append([name, g, v.get("visits", 0), v.get("deals", 0),
                    f"{v.get('rate', 0):.2f}%", f"{v.get('revenue', 0):,.0f}", f"{v.get('avg', 0):,.0f}"])
    return out


def fetch_media_cons(ym, end_day):
    """咨询师 × 来源 明细：维度=咨询师+媒介，取每位咨询师在每个来源下的小计行。

    22 列：0建档 1预约 2预约率 3一级预约 4新客首次来院 5新客二次来院 6新客来院 7老客来院
    8总来院 9新客首次来院率 10新客首次成交 11新客二次成交 12新客成交 13老客成交 14总成交
    15新客成交率 16新客首次金额 17新客二次金额 18新客金额 19老客金额 20总金额 21新客人均金额

    注意：报表只能归属到「有咨询师」的部分，未分配咨询师的记录不在明细里，
    所以明细合计可能小于来源合计——这个差额会原样返回，由看板标注，不做补齐。
    """
    import urllib.parse
    m, l = fetch("netConsultantMediaChannel.rpx", "netConsultantMediaChannel_arg.rpx",
                 "&twolevwd=" + urllib.parse.quote("咨询师+媒介"), ym, end_day)
    out = {}
    for lr, mr in zip(l, m):
        if len(lr) < 3 or len(mr) < 22:
            continue
        who, med, sub = lr[0].strip(), lr[1].strip(), lr[2].strip()
        if sub not in ("小计：", "小计:") or not med or "汇总" in who or not re.search(r"\(\d+\)$", who):
            continue
        v = [num(x) for x in mr[:22]]
        out.setdefault(med, []).append({
            "name": re.sub(r"\(\d+\)$", "", who).strip(),
            "new_visits": int(v[6]), "new_deals": int(v[12]),
            "visits": int(v[8]), "deals": int(v[14]),
            "rate": round(v[14] / v[8] * 100, 2) if v[8] else 0.0,
            "revenue": round(v[20], 2),
            "avg": round(v[20] / v[14], 2) if v[14] else 0.0,
            "new_rev": round(v[18], 2), "old_rev": round(v[19], 2), "book": int(v[0]),
        })
    for med in out:
        out[med].sort(key=lambda x: -x["revenue"])
    return out


def params_for(ym, end_day=None):
    p = nb._month_params(ym)
    if end_day:
        p = re.sub(r"edate=\d{4}-\d{2}-\d{2}", f"edate={ym}-{end_day:02d}", p)
    return p


def fetch(rpx, form, extra="", ym=None, end_day=None):
    nb.PARAMS = params_for(ym, end_day)
    return nb.fetch(rpx, form, extra)


def num(s):
    return nb.num(s)


def mk(v):
    return {"visits": int(v.get("visits", 0)), "deals": int(v.get("deals", 0)),
            "rate": round(v.get("rate", 0), 2), "revenue": round(v.get("revenue", 0), 2),
            "avg": round(v.get("avg", 0), 2)}


def zero():
    return {"visits": 0, "deals": 0, "rate": 0.0, "revenue": 0.0, "avg": 0.0}


def pack(v):
    v = mk(v)
    if not v["rate"] and v["visits"]:
        v["rate"] = round(v["deals"] / v["visits"] * 100, 2)
    if not v["avg"] and v["deals"]:
        v["avg"] = round(v["revenue"] / v["deals"], 2)
    return v


def parse_group_rows(main, left=None):
    """行式：[名称, 客群, 来院, 成交, 率, 金额, 人均] → {name: {groups, total}}"""
    out, tot = {}, None
    for row in main:
        if len(row) < 7:
            continue
        name, g = row[0].strip(), row[1].strip()
        if g not in GROUPS and g not in TOTAL_KEYS:
            continue
        v = [num(x) for x in row[2:7]]
        rec = {"visits": int(v[0]), "deals": int(v[1]), "rate": v[2], "revenue": v[3], "avg": v[4]}
        if name in ("",) + TOTAL_KEYS:
            if g in TOTAL_KEYS:
                tot = rec
            continue
        out.setdefault(name, {"groups": {}, "total": None})
        if g in TOTAL_KEYS:
            out[name]["total"] = rec
        else:
            out[name]["groups"][g] = rec
    return out, tot


def parse_media(main, left):
    """left=[一级,二级,客群] main=[来院,成交,率,金额,人均,...]

    报表里每行既有一级小计（二级列是「合计:」）又有二级明细，两者相加会翻倍，
    所以只收二级明细，一级由二级汇总得到。
    """
    l2 = {}
    for lrow, mrow in zip(left, main):
        if len(lrow) < 3 or len(mrow) < 5:
            continue
        t, sec, g = lrow[0].strip(), lrow[1].strip(), lrow[2].strip()
        if not t or t in ("总合计", "汇总") or sec in TOTAL_KEYS:
            continue
        if g not in GROUPS and g not in TOTAL_KEYS:
            continue
        v = [num(x) for x in mrow[:5]]
        rec = {"visits": int(v[0]), "deals": int(v[1]), "rate": v[2], "revenue": v[3], "avg": v[4]}
        key = (t, sec)
        l2.setdefault(key, {"groups": {}, "total": None})
        if g in TOTAL_KEYS:
            l2[key]["total"] = rec
        else:
            l2[key]["groups"][g] = rec

    l1 = {}
    for (t, sec), rec in l2.items():
        node = l1.setdefault(t, {"groups": {}, "total": zero()})
        if rec["total"]:
            for k in node["total"]:
                node["total"][k] += rec["total"].get(k, 0)
        for g, gv in rec["groups"].items():
            o = node["groups"].setdefault(g, zero())
            for k in o:
                o[k] += gv.get(k, 0)
    for node in l1.values():
        for o in [node["total"]] + list(node["groups"].values()):
            o["rate"] = round(o["deals"] / o["visits"] * 100, 2) if o["visits"] else 0
            o["avg"] = round(o["revenue"] / o["deals"], 2) if o["deals"] else 0
    return l1, l2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ym", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ym, y, m = a.ym, int(a.ym[:4]), int(a.ym[5:])
    os.makedirs(a.out, exist_ok=True)

    today = dt.date.today() - dt.timedelta(days=1)
    end_day = today.day if (today.year, today.month) == (y, m) else calendar.monthrange(y, m)[1]

    # 全院（现场线）
    wm, wl = fetch("fieldConsultant.rpx", "fieldConsultant_arg.rpx", "", ym, end_day)
    whole = nb.parse(wm, wl)
    whole_total_raw = total_of(whole)
    print("全院：", len(whole), "人", whole_total_raw)

    # 整形科室
    dm, _ = fetch("fieldConsultantLevel1.rpx", "fieldConsultantLevel1_arg.rpx", "&section=PLASTIC", ym, end_day)
    dept_people, dept_total = parse_group_rows(dm)
    print("整形：", len(dept_people), "人", dept_total)

    # 项目
    proj_people, proj_groups = {}, {}
    for name, guid in PROJ_GUID.items():
        pm, _ = fetch("fieldConsultantLevel2.rpx", "fieldConsultantLevel2_arg.rpx",
                      f"&section=PLASTIC&typename={guid}", ym, end_day)
        pp, pt = parse_group_rows(pm)
        proj_people[name] = pp
        agg = {}
        for rec in pp.values():
            for g, gv in (rec.get("groups") or {}).items():
                o = agg.setdefault(g, {"visits": 0, "deals": 0, "revenue": 0.0})
                for k in o:
                    o[k] += gv.get(k, 0)
        for o in agg.values():
            o["rate"] = round(o["deals"] / o["visits"] * 100, 2) if o["visits"] else 0
            o["avg"] = round(o["revenue"] / o["deals"], 2) if o["deals"] else 0
        proj_groups[name] = dict(agg, total=pt)
    print("项目：", {k: len(v) for k, v in proj_people.items()})

    # 媒介 / 渠道
    mm, ml = fetch("mediaSource.rpx", "mediaSource_arg.rpx", "", ym, end_day)
    media_l1_raw, media_l2_raw = parse_media(mm, ml)
    cm, cl = fetch("custChannel.rpx", "custChannel_arg.rpx", "", ym, end_day)
    ch_raw, _ = parse_media(cm, [[r[0], "", r[1] if len(r) > 1 else ""] for r in cl])

    # 组装
    consultants = []
    for name, rec in dept_people.items():
        tot = pack(rec.get("total") or zero())
        groups = {g: pack((rec.get("groups") or {}).get(g) or zero()) for g in GROUPS[:4]}
        wrec = whole.get(name) or {}
        wt = pack(wrec.get("total") or zero())
        wg = {g: pack((wrec.get("groups") or {}).get(g) or zero()) for g in GROUPS[:4]}
        projects = {}
        for pname, people in proj_people.items():
            projects[pname] = pack((people.get(name) or {}).get("total") or zero())
        oth = {k: pack(tot)[k] - sum(projects[p][k] for p in proj_people) for k in ("visits", "deals", "revenue")}
        oth["rate"] = round(oth["deals"] / oth["visits"] * 100, 2) if oth["visits"] else 0
        oth["avg"] = round(oth["revenue"] / oth["deals"], 2) if oth["deals"] else 0
        projects["整形其他"] = oth
        consultants.append({
            "name": name, "isReal": name not in NON_REAL and "市场部" not in name,
            **tot, "groups": groups, "projects": projects,
            "new_rev": groups["新客"]["revenue"], "old_rev": groups["老客"]["revenue"],
            "whole": wt, "whole_groups": wg,
        })

    project_totals = {}
    for pname, people in proj_people.items():
        agg = {"visits": 0, "deals": 0, "revenue": 0.0}
        for rec in people.values():
            t = rec.get("total") or {}
            for k in agg:
                agg[k] += t.get(k, 0)
        agg["rate"] = round(agg["deals"] / agg["visits"] * 100, 2) if agg["visits"] else 0
        agg["avg"] = round(agg["revenue"] / agg["deals"], 2) if agg["deals"] else 0
        project_totals[pname] = agg

    # 媒介
    SKIP = {"总合计", "汇总", "合计", "小计"}
    def media_out(raw, key_name):
        rows = []
        for k, v in raw.items():
            t = pack(v.get("total") or zero())
            groups = {g: (pack(v.get("total") or zero()) if g == "合计"
                          else pack((v.get("groups") or {}).get(g) or zero())) for g in GROUPS}
            row = dict(t, groups=groups)
            if isinstance(k, tuple):
                if k[0] in SKIP or k[1] in SKIP:
                    continue
                row["name"], row["l1"] = k[1], k[0]
            else:
                if k in SKIP:
                    continue
                row["name"] = k
            rows.append(row)
        rows.sort(key=lambda x: -x["revenue"])
        return rows

    media_l1 = media_out(media_l1_raw, "name")
    media_l2 = media_out(media_l2_raw, "name")
    channel = media_out(ch_raw, "name")

    media_sum = sum(m["revenue"] for m in media_l1)
    whole_rev = (whole_total_raw or {}).get("revenue", 0)
    if whole_rev - media_sum > 1:
        media_l1.append({"name": "未归媒介（渠道侧）", "visits": max(whole_total_raw["visits"] - sum(m["visits"] for m in media_l1), 0),
                         "deals": max(whole_total_raw["deals"] - sum(m["deals"] for m in media_l1), 0),
                         "rate": 0, "avg": 0, "revenue": round(whole_rev - media_sum, 2), "groups": {}})

    dept = pack(dept_total or zero())
    dept_groups = {g: pack((dept_total or {}).get("groups", {}).get(g) or zero()) for g in GROUPS[:4]}
    dept_groups["合计:"] = dept

    # 历史（上月同期 / 本月至今）
    hist = {"months": [], "total": []}
    py, pm = (y, m - 1) if m > 1 else (y - 1, 12)
    pym = f"{py}-{pm:02d}"
    pm, pl = fetch("fieldConsultant.rpx", "fieldConsultant_arg.rpx", "", pym, end_day)
    ppl = nb.parse(pm, pl)
    ptot = total_of(ppl)
    def gsum(rows):
        out = {}
        for rec in rows.values():
            for g, v in (rec.get("groups") or {}).items():
                o = out.setdefault(g, {"visits": 0, "deals": 0, "revenue": 0.0})
                for k in o:
                    o[k] += v.get(k, 0)
        for g, v in out.items():
            v["rate"] = round(v["deals"] / v["visits"] * 100, 2) if v["visits"] else 0
            v["avg"] = round(v["revenue"] / v["deals"], 2) if v["deals"] else 0
        return out

    cohort_hist = {"2026-11": {}, "2026-12": {}}

    for label, tot in ((pym, ptot), (ym, whole_total_raw)):
        if not tot:
            continue
        hist["months"].append(label)
        hist["total"].append(pack(tot))

    data = {
        "month": ym,
        "dept": dept,
        "dept_groups": dept_groups,
        "consultants": consultants,
        "project_totals": project_totals,
        "project_groups": proj_groups,
        "consultant_project_groups": {
            c["name"]: {pname: {g: pack((proj_people[pname].get(c["name"]) or {}).get("groups", {}).get(g) or zero())
                                for g in GROUPS[:4]}
                        for pname in proj_people} for c in consultants},
        "media_l1": media_l1,
        "media_cons": fetch_media_cons(ym, end_day),
        "media_l2": media_l2,
        "media_proj": {},
        "media_proj_l1": {},
        "channel": channel,
        "raw": {
            "consultant": [r for nm, rec in dept_people.items() for r in rows7(nm, rec)],
            "project": {pname: [r for nm, rec in people.items() for r in rows7(nm, rec)]
                        for pname, people in proj_people.items()},
            "channel": [[k, g, v.get("visits", 0), v.get("deals", 0), f"{v.get('rate', 0):.2f}%",
                          f"{v.get('revenue', 0):,.0f}", f"{v.get('avg', 0):,.0f}"]
                         for k, rec in ch_raw.items() for g, v in
                         [(g, rec["groups"].get(g)) for g in GROUP_ORDER] + [("合计", rec["total"] or {})]],
            "media": [[k[0], k[1], "", g, v.get("visits", 0), v.get("deals", 0), f"{v.get('rate', 0):.2f}%",
                        f"{v.get('revenue', 0):,.0f}", f"{v.get('avg', 0):,.0f}"]
                       for k, rec in media_l2_raw.items() for g, v in
                       [(g, rec["groups"].get(g)) for g in GROUP_ORDER] + [("合计", rec["total"] or {})]],
        },
        "whole_total": pack(whole_total_raw or zero()),
        "whole_consultants": [{"name": n, "groups": {g: pack((r.get("groups") or {}).get(g) or zero()) for g in GROUPS[:4]},
                               **pack(r.get("total") or zero())} for n, r in whole.items()],
        "whole_hist": hist,
        "whole_media_l1": media_l1,
        "whole_cohort_hist": {"2026-11": gsum(ppl), "2026-12": gsum(whole)},
        "dept_hist": dept_hist_same_window(ym, end_day, pym),
    }
    data["whole_hist"]["dept"] = data["dept_hist"]
    data["range"] = {"sdate": f"{ym}-01", "edate": f"{ym}-{end_day:02d}", "prev": pym}
    data["take_date"] = str(today)
    p = os.path.join(a.out, "dashboard_data.json")
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    print("写出", p, os.path.getsize(p), "字节")
    print("整形:", dept, "| 媒介一级:", len(media_l1), "二级:", len(media_l2), "| 渠道:", len(channel))


if __name__ == "__main__":
    main()
