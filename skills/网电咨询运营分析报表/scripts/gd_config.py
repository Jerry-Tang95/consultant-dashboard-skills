# -*- coding: utf-8 -*-
"""配置入口：优先读环境变量，其次读 ~/.gd-crm/config.json。

环境变量：
    GD_CRM_HOST     例：192.168.1.10:8080（不要带 http://）
    GD_CRM_USERID   CRM 的 userid（浏览器地址栏里 userid= 后面那串）
    GD_CRM_OUT      产物目录，默认 ~/gd-crm-out
    GD_CRM_YM       报表月份，默认最近完整业务日所在月，格式 2026-11
"""
import json
import os
from pathlib import Path
from gd_dates import business_today, default_month, month_start, report_window

DEFAULT_PATH = Path.home() / ".gd-crm" / "config.json"


def cfg():
    path = Path(os.environ.get("GD_CRM_CONFIG") or DEFAULT_PATH)
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            data = {}

    host = os.environ.get("GD_CRM_HOST") or data.get("host") or ""
    userid = os.environ.get("GD_CRM_USERID") or data.get("userid") or ""
    out = os.environ.get("GD_CRM_OUT") or data.get("out_dir") or str(Path.home() / "gd-crm-out")
    ym = os.environ.get("GD_CRM_YM") or data.get("ym") or ""

    today = business_today()
    if not ym:
        ym = default_month(today)
    # 显式配置错误不静默改成其他月份。
    month_start(ym)

    base = host if host.startswith("http") else ("http://" + host if host else "")
    os.makedirs(out, exist_ok=True)
    return {"host": host, "base": base, "userid": userid, "out": out, "ym": ym, "as_of": today,
            "report_base": base + "/bmsprd/reportJsp" if base else ""}


def sym_ok(ym):
    try:
        month_start(ym)
        return True
    except ValueError:
        return False


def params(ym=None, end_day=None, *, config=None, today=None):
    c = config if config is not None else cfg()
    ym = ym or c["ym"]
    start, end = report_window(ym, end_day=end_day, today=today or c["as_of"])
    y = ym[:4]
    return (
        f"&scale=100&w=1906&needQuery=1&sdate={start}&edate={end}"
        f"&orgid=100&isadmin=NORMAL&userid={c['userid']}"
        "&group=&emptype=&custlevel=&isOlap=&foldOnBegin=&deptempid=&grouporg="
        f"&company=&ismtype=&datetype=&datatype=&ym={ym}&years={y}"
        "&needFunctionBar=0&border=border%3A1px+solid+blue"
    )


if __name__ == "__main__":
    c = cfg()
    print("host:", c["host"] or "(未配置)")
    print("userid:", (c["userid"][:6] + "…") if c["userid"] else "(未配置)")
    print("out:", c["out"])
    print("ym:", c["ym"])
