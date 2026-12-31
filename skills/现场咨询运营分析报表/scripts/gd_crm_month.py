# -*- coding: utf-8 -*-
"""全院月度看板：一条命令跑完整条链，并自动核对每步产物。

用法:
    python gd_crm_month.py --ym 2026-11 --prev 2026-10
    python gd_crm_month.py --ym 2026-11 --prev 2026-10 --check-only

CDP 端口没开时自动拉起一个独立的无头 Edge（不碰用户正在用的浏览器窗口）。
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from gd_config import cfg, params
from gd_dates import month_end, report_window
C = cfg()

BASE = C["report_base"]
ROOT = C["out"]
USERID = C["userid"]   # 来自 ~/.gd-crm/config.json 或 GD_CRM_USERID
HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_DIR = os.path.join(os.path.expanduser("~"), ".gd-crm", "cdp_profile")

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def ym_bounds(ym):
    start, end = report_window(ym, today=C["as_of"])
    if end != month_end(ym):
        raise ValueError(f"{ym} 尚未结月，请使用 field_month.py 或 field_mtd.py 查看同期")
    return start.isoformat(), end.isoformat(), ym


def whole_url(ym):
    sdate, edate, _ = ym_bounds(ym)
    return (
        BASE + "/showReport.jsp"
        "?rpx=wholeHosipitalSummary.rpx&scale=100&w=1906"
        "&form=wholeHosipitalSummary_arg.rpx&needQuery=1"
        f"&sdate={sdate}&edate={edate}&orgid=100&isadmin=NORMAL&userid={USERID}"
        "&group=&emptype=&custlevel=&isOlap=&foldOnBegin=&deptempid=&grouporg="
        f"&company=&ismtype=&datetype=&datatype=&ym={ym}&years={ym[:4]}"
        "&needFunctionBar=0&border=border%3A1px+solid+blue"
    )


def cdp_alive(endpoint):
    try:
        with urllib.request.urlopen(endpoint + "/json/version", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def port_free(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) != 0


def ensure_cdp(preferred=9222):
    """确保有一个可用的 CDP 端点。返回 (endpoint, 由我启动的进程 or None)。"""
    ep = f"http://127.0.0.1:{preferred}"
    if cdp_alive(ep):
        print(f"  CDP 已就绪: {ep}")
        return ep, None

    exe = next((b for b in BROWSERS if os.path.exists(b)), None)
    if not exe:
        raise SystemExit("找不到 Edge/Chrome，无法自动启动浏览器")

    # 选一个空闲端口
    port = preferred
    for cand in range(preferred, preferred + 12):
        if port_free(cand):
            port = cand
            break
    ep = f"http://127.0.0.1:{port}"
    os.makedirs(PROFILE_DIR, exist_ok=True)

    args = [
        exe,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={PROFILE_DIR}",
        "--no-first-run",
        "--no-default-browser-check",
        "--headless=new",
        "--disable-gpu",
        "about:blank",
    ]
    print(f"  CDP 未就绪，自动启动: {os.path.basename(exe)} @ {ep}")
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for _ in range(20):
        time.sleep(1)
        if cdp_alive(ep):
            print("  ✅ 浏览器就绪")
            return ep, proc
    proc.terminate()
    raise SystemExit(f"浏览器启动 20 秒仍未就绪: {ep}")


def stop_cdp(proc):
    if proc is None:
        return
    print("  关闭自动启动的浏览器")
    try:
        proc.terminate()
        proc.wait(timeout=8)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def run(cmd, cwd=ROOT):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stdout[-1200:] or "")
        print(r.stderr[-1200:] or "")
        raise SystemExit(f"命令失败: {' '.join(cmd)}")
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ym", required=True, help="本月，如 2026-11")
    ap.add_argument("--prev", required=True, help="对比月，如 2026-10")
    ap.add_argument("--check-only", action="store_true", help="只抓取比对，不覆盖任何文件")
    ap.add_argument("--port", type=int, default=9222, help="CDP 端口，默认 9222")
    a = ap.parse_args()

    sys.path.insert(0, HERE)
    import fetch_level1

    print(f"=== 0/4 预检（确认报表接口可用）===")
    try:
        s1, e1, y1 = ym_bounds(a.ym)
        s2, e2, y2 = ym_bounds(a.prev)
        if y2 >= y1:
            raise ValueError("对比月必须早于报表月")
    except ValueError as exc:
        ap.error(str(exc))
    ok, rows, positive, msg = fetch_level1.health(s1, e1, y1)
    print(f"  {'✅' if ok else '❌'} {a.ym} 无创: {msg}")
    if not ok:
        print("\n  预检未通过，不拿空表往下算。排查顺序：")
        print("    1. 内网是否可达 " + (C["base"] or "(未配置主机)"))
        print(f"    2. 报表 {a.ym} 是否已生成（参数 ym / sdate / edate 是否正确）")
        print("    3. 报表服务是否在跑")
        raise SystemExit(1)

    print(f"\n=== 1/4 抓科室一级报表（HTTP） 本月={a.ym} 对比月={a.prev} ===")
    nov = fetch_level1.scrape_month(s1, e1, y1, f"{a.ym} ")
    old = fetch_level1.scrape_month(s2, e2, y2, f"{a.prev} ")

    print("\n=== 2/4 抓全院汇总（浏览器）===")
    endpoint, proc = ensure_cdp(a.port)
    tmp_whole = os.path.join(ROOT, "_report_tables.new.json")
    try:
        out = run(["node", os.path.join(HERE, "fetch_whole.js"), whole_url(a.ym), tmp_whole, endpoint])
        print("  " + out.strip().replace("\n", "\n  "))
    finally:
        stop_cdp(proc)

    print("\n=== 3/4 与上一版比对 ===")
    d1 = fetch_level1.compare(nov, os.path.join(ROOT, "_crm_level1_all.json"))
    d2 = fetch_level1.compare(old, os.path.join(ROOT, "_crm_level1_all_oct.json"))
    print(f"  科室表差异: 本月 {d1} 格 / 对比月 {d2} 格")

    if a.check_only:
        print("\n--check-only：不覆盖任何文件，结束。")
        return

    shutil.move(tmp_whole, os.path.join(ROOT, "_report_tables.json"))
    json.dump(nov, open(os.path.join(ROOT, "_crm_level1_all.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(old, open(os.path.join(ROOT, "_crm_level1_all_oct.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("\n=== 4/4 计算 + 出图 ===")
    run([sys.executable, "_build_analysis_data.py"])
    out_html = run([sys.executable, "build_html_dashboard.py"])
    print("  " + out_html.strip().splitlines()[-1])
    print("\n完成。")


if __name__ == "__main__":
    main()
