# -*- coding: utf-8 -*-
"""用模板 + 数据 JSON 生成三方营销质量看板（单文件自包含）。

用法：
    python sanfang_build.py --data D:\\DSH\\xxx\\sanfang_data.json --out D:\\DSH\\xxx
"""
import argparse
import json
import os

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

    ym = (data.get("period") or "2026-01-01 ~ 2026-01-31").split(" ~ ")[0][:7]
    name = a.name or f"三方营销质量看板_{ym}.html"
    os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, name)
    open(p, "w", encoding="utf-8").write(html)
    print("写出", p, os.path.getsize(p), "字节")


if __name__ == "__main__":
    main()
