import argparse
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from math import ceil, isfinite

from uptime_monitor import read_log


def daily(records, target=99.9):
    groups = defaultdict(list)
    zone = timezone(timedelta(hours=8))
    for item in records:
        stamp = datetime.fromisoformat(item.timestamp)
        if stamp.tzinfo is None or item.status not in ("up", "down"):
            raise ValueError("需要带时区的时间和有效状态")
        local = stamp.astimezone(zone)
        groups[(local.date().isoformat(), item.url)].append((local, item))
    rows = []
    for (date, url), samples in sorted(groups.items()):
        longest = streak = success = 0
        times = []
        for _, item in sorted(samples, key=lambda pair: pair[0]):
            if item.status == "down":
                streak += 1
                longest = max(longest, streak)
                continue
            streak = 0
            success += 1
            if item.latency_ms is not None and isfinite(item.latency_ms) and item.latency_ms >= 0:
                times.append(item.latency_ms)
        times.sort()
        rate = success * 100 / len(samples)
        rows.append({
            "date": date, "url": url, "checks": len(samples),
            "success_percent": rate, "below_target": rate < target,
            "longest_failure_run": longest,
            "p95_ms": times[ceil(len(times) * 0.95) - 1] if times else None,
        })
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="按北京时间统计每日探测结果")
    parser.add_argument("log")
    parser.add_argument("--target", type=float, default=99.9)
    args = parser.parse_args()
    if not 0 < args.target <= 100:
        parser.error("目标值应大于零且不超过一百")
    try:
        rows = daily(read_log(args.log), args.target)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(3, f"日志读取失败 {error}\n")
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    raise SystemExit(3 if not rows else 2 if any(row["below_target"] for row in rows) else 0)
