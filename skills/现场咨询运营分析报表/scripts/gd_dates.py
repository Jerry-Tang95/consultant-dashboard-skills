# -*- coding: utf-8 -*-
"""业务日期统一口径。两套 skill 独立安装，保持本模块内容一致。"""
import calendar
import datetime as dt
import re

# 广州业务统一使用 UTC+08:00（北京时间），不依赖操作系统时区或 tzdata。
BEIJING = dt.timezone(dt.timedelta(hours=8))


def business_today(now=None):
    """返回北京时间日期；now 可注入有时区的 datetime 做离线测试。"""
    if now is None:
        now = dt.datetime.now(BEIJING)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now 必须包含时区")
    return now.astimezone(BEIJING).date()


def month_start(ym):
    if not isinstance(ym, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", ym):
        raise ValueError(f"月份必须为 YYYY-MM: {ym!r}")
    y, m = map(int, ym.split("-"))
    return dt.date(y, m, 1)


def month_end(ym):
    start = month_start(ym)
    return start.replace(day=calendar.monthrange(start.year, start.month)[1])


def previous_month(ym):
    return (month_start(ym) - dt.timedelta(days=1)).isoformat()[:7]


def default_month(today=None):
    """默认最近完整业务日所在月份：每月 1 日自动落到上月。"""
    return ((today or business_today()) - dt.timedelta(days=1)).isoformat()[:7]


def report_window(ym, *, end_day=None, today=None):
    """返回闭区间 (start, end)。显式截止日不允许跨月、超昨天或是 0 日。"""
    today = today or business_today()
    start = month_start(ym)
    limit = min(month_end(ym), today - dt.timedelta(days=1))
    if limit < start:
        raise ValueError(f"{ym} 暂无完整业务日（北京时间 {today}），跳过查询；可查询上月 {default_month(today)}")
    if end_day is None:
        return start, limit
    try:
        end = start.replace(day=end_day)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{ym} 无有效截止日 {end_day!r}") from exc
    if end > limit:
        raise ValueError(f"截止日 {end} 超过可统计的最后日期 {limit}")
    return start, end


def mtd_windows(ym, ed=None, *, today=None):
    """速览始终比较上月同日，碰到短月取其月末。"""
    today = today or business_today()
    end_day = None
    if ed:
        end = dt.date.fromisoformat(ed)
        if end.isoformat()[:7] != ym:
            raise ValueError(f"截止日期 {ed} 不属于报表月份 {ym}")
        end_day = end.day
    cur = report_window(ym, end_day=end_day, today=today)
    prev = previous_month(ym)
    return cur, report_window(prev, end_day=min(cur[1].day, month_end(prev).day), today=today)


def trend_windows(ym, *, today=None):
    """满月用前两完整月；未满月用上月同日至（短月截断）和当期两期。"""
    today = today or business_today()
    cur = report_window(ym, today=today)
    prev = previous_month(ym)
    if cur[1] == month_end(ym):
        return [report_window(previous_month(prev), today=today),
                report_window(prev, today=today), cur]
    return [report_window(prev, end_day=min(cur[1].day, month_end(prev).day), today=today), cur]


def range_meta(window):
    start, end = window
    return {"sdate": start.isoformat(), "edate": end.isoformat()}


def validate_range(meta, *, today=None):
    """校验保存的日期元数据，不用打开文件当天重算历史报表截止日。"""
    start = dt.date.fromisoformat(meta["sdate"])
    end = dt.date.fromisoformat(meta["edate"])
    ym = start.isoformat()[:7]
    if start != month_start(ym) or end.isoformat()[:7] != ym:
        raise ValueError(f"跨月或非月初的统计区间: {start} ~ {end}")
    return report_window(ym, end_day=end.day, today=today)


def validate_trend(meta, window):
    """旧 JSON 无历史区间或出现错月/错日，一律要求重新抓数。"""
    ym = window[0].isoformat()[:7]
    expected = trend_windows(ym, today=window[1] + dt.timedelta(days=1))
    if meta["ranges"] != [range_meta(w) for w in expected]:
        raise ValueError("历史趋势区间不匹配，需重新抓取整月/同期")
    if meta["months"] != [w[0].isoformat()[:7] for w in expected]:
        raise ValueError("历史趋势月份与区间不一致")
    if len(meta["total"]) != len(expected) or any(t is None for t in meta["total"]):
        raise ValueError("历史趋势缺少合计")
