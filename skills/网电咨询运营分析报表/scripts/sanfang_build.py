# -*- coding: utf-8 -*-
"""用模板 + 数据 JSON 生成三方营销质量看板（单文件自包含）。

用法：
    python sanfang_build.py --data D:\\DSH\\xxx\\sanfang_data.json --out D:\\DSH\\xxx
"""
import argparse
import json
import os
from gd_dates import business_today, validate_range
from sanfang_extract import daily_range, validate_comparison

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "sanfang_template.html")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="")
    a = ap.parse_args()

    data_raw = open(a.data, encoding="utf-8").read()
    data = json.loads(data_raw)
    tpl = open(TPL, encoding="utf-8").read()
    if "/*__DATA__*/" not in tpl:
        raise SystemExit("模板里没有 /*__DATA__*/ 占位")

    html = tpl.replace("/*__DATA__*/", data_raw)

    today = business_today()
    try:
        cur = daily_range(data["trend"], today=today)
        if data["period"] != f"{cur[0]} ~ {cur[1]}":
            raise ValueError("period 与逐日数据区间不一致")
        if data.get("oct"):
            ps, pe = data["prev_period"].split(" ~ ")
            prev = validate_range({"sdate": ps, "edate": pe}, today=today)
            validate_comparison(cur, prev)
        ym = cur[0].isoformat()[:7]
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        ap.error(f"三方看板日期元数据无效：{exc}；请重跑 sanfang_extract.py")
    name = a.name or f"三方营销质量看板_{ym}.html"
    os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, name)
    open(p, "w", encoding="utf-8").write(html)
    print("写出", p, os.path.getsize(p), "字节")


if __name__ == "__main__":
    main()
