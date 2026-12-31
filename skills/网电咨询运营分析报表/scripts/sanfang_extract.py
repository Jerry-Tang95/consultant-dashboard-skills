# -*- coding: utf-8 -*-
"""从「三方营销」报告 HTML 里抽取数据，生成看板用 JSON。

报告 HTML 是单文件导出的分析报告（含内嵌数组），本脚本只认结构不认人名：
    数组0 = 30 天逐日（date + 字段）
    数组1 = 媒介明细（name + 字段，按金额排序版）
    数组2 = 媒介明细（同名同字段，另一排序版，可不用）
    数组3 = 咨询师明细（name + 字段）

用法：
    python sanfang_extract.py --nov 11月报告.html --oct 10月报告.html --out D:\\DSH\\xxx
"""
import argparse
import datetime as dt
import json
import os
import re
from gd_dates import business_today, month_end, previous_month, validate_range

FIELDS = ["建档量", "预约量", "一级预约量", "来院_新客首次", "来院_新客二次",
          "来院_新客", "来院_老客", "来院_总人数",
          "成交_新客首次", "成交_新客二次", "成交_新客", "成交_老客", "成交_总人数",
          "金额_新客首次", "金额_新客二次", "金额_新客", "金额_老客", "成交总金额"]


def load(path):
    s = open(path, encoding="utf-8", errors="replace").read()
    arrs = [json.loads(a) for a in re.findall(r'\[\{"[^\]]{500,}\]', s)]
    if len(arrs) < 4:
        raise SystemExit(f"{path} 只找到 {len(arrs)} 段数组，报告结构可能变了")
    return arrs


def daily_range(rows, *, today=None):
    """导出报表应从月初逐日连续排列，且不含今天/未来。不能仅裁剪逐日数组，
    因为媒介和咨询师汇总仍是原区间；发现不匹配要求重新导出源报告。
    """
    if not rows:
        raise ValueError("报告无完整业务日")
    days = [r["date"] for r in rows]
    start, end = validate_range({"sdate": days[0], "edate": days[-1]}, today=today)
    expected = [(start + dt.timedelta(days=i)).isoformat()
                for i in range((end - start).days + 1)]
    if days != expected:
        raise ValueError("逐日日期必须从月初连续且无重复")
    return start, end


def validate_comparison(cur, prev):
    if (prev[0].isoformat()[:7] != previous_month(cur[0].isoformat()[:7])
            or cur[1] != month_end(cur[0].isoformat()[:7])
            or prev[1] != month_end(prev[0].isoformat()[:7])):
        raise ValueError("三方营销环比只允许两个相邻完整月份；早报不要传 --oct")




def agg(rows):
    out = {k: 0.0 for k in FIELDS}
    for r in rows:
        for k in FIELDS:
            v = r.get(k)
            if isinstance(v, (int, float)):
                out[k] += v
    return out


def norm(rows):
    res = []
    for r in rows:
        d = {"name": r.get("name") or r.get("date")}
        for k in FIELDS:
            d[k] = round(float(r.get(k) or 0), 2)
        jd, lv = d["建档量"], d["来院_总人数"]
        d["预约率"] = round(d["预约量"] / jd * 100, 2) if jd else 0
        d["来院率"] = round(lv / jd * 100, 2) if jd else 0
        d["成交率"] = round(d["成交_总人数"] / lv * 100, 2) if lv else 0
        d["转化率"] = round(d["成交_总人数"] / jd * 100, 2) if jd else 0
        d["人均"] = round(d["成交总金额"] / d["成交_总人数"]) if d["成交_总人数"] else 0
        res.append(d)
    return res


def brief(rows, tot):
    lv = tot["来院_总人数"]
    return {
        "n": len(rows),
        "建档": round(tot["建档量"]), "预约": round(tot["预约量"]),
        "来院": round(lv), "成交": round(tot["成交_总人数"]),
        "金额": round(tot["成交总金额"]),
        "成交率": round(tot["成交_总人数"] / lv * 100, 2) if lv else 0,
        "转化率": round(tot["成交_总人数"] / tot["建档量"] * 100, 2) if tot["建档量"] else 0,
        "人均": round(tot["成交总金额"] / tot["成交_总人数"]) if tot["成交_总人数"] else 0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nov", required=True, help="当月报告 HTML")
    ap.add_argument("--oct", help="上月报告 HTML（用于环比，可省略）")
    ap.add_argument("--out", required=True, help="输出目录")
    a = ap.parse_args()

    a_nov = load(a.nov)
    today = business_today()
    try:
        cur_range = daily_range(a_nov[0], today=today)
        prev_range = None
        if a.oct:
            a_oct = load(a.oct)
            prev_range = daily_range(a_oct[0], today=today)
            validate_comparison(cur_range, prev_range)
    except (KeyError, TypeError, ValueError) as exc:
        ap.error(f"统计日期校验失败：{exc}")
    trend = []
    for r in a_nov[0]:
        d = {"date": r["date"]}
        for k in ("建档量", "预约量", "来院_总人数", "成交_总人数", "成交总金额"):
            d[k] = r.get(k, 0)
        d["成交_新客"] = r.get("成交_新客", 0)
        d["成交_老客"] = r.get("成交_老客", 0)
        trend.append(d)

    media, cons = norm(a_nov[1]), norm(a_nov[3])
    tot_nov = agg(a_nov[1])

    prev_media, prev_cons, oct_brief = {}, {}, None
    media_oct, cons_oct = [], []
    if a.oct:
        media_oct, cons_oct = norm(a_oct[1]), norm(a_oct[3])
        tot_oct = agg(a_oct[1])
        oct_brief = brief(media_oct, tot_oct)
        prev_media = {m["name"]: {"建档": m["建档量"], "来院": m["来院_总人数"],
                                  "成交": m["成交_总人数"], "金额": m["成交总金额"]} for m in media_oct}
        prev_cons = {m["name"]: {"来院": m["来院_总人数"], "成交": m["成交_总人数"],
                                 "金额": m["成交总金额"]} for m in cons_oct}

    data = {
        "period": f"{cur_range[0]} ~ {cur_range[1]}",
        "prev_period": f"{prev_range[0]} ~ {prev_range[1]}" if prev_range else None,
        "nov": brief(media, tot_nov),
        "oct": oct_brief,
        "trend": trend,
        "media": sorted(media, key=lambda x: -x["成交总金额"]),
        "cons": sorted(cons, key=lambda x: -x["成交总金额"]),
        "cohort": {k: round(tot_nov[k]) for k in FIELDS},
        "cohort_oct": {k: round(agg(a_oct[1])[k]) for k in FIELDS} if oct_brief else {},
        "prev_media": prev_media,
        "prev_cons": prev_cons,
    }

    os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, "sanfang_data.json")
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("写出", p, os.path.getsize(p), "字节")
    print("区间", data["period"], "| 媒介", len(media), "| 咨询师", len(cons), "| 逐日", len(trend))
    print("合计:", data["nov"])


if __name__ == "__main__":
    main()
