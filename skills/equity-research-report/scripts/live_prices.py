"""live_prices.py - mark every open call to the latest market price, for the terminal and the site.

This is a live view, not a record. It reads price_ledger.json and never writes to it: the ledger stays
append-only, and cover-date prices, targets and ratings are untouched. Output is a small live.js that
the site loads next to data.js.

    python live_prices.py --ledger reports/_knowledge/price_ledger.json                    # print only
    python live_prices.py --ledger reports/_knowledge/price_ledger.json -o erip/docs/live.js

Source: Yahoo Finance chart data (unofficial, can be delayed). A mark is refused, not guessed, when:
  * the source's close on the call date differs from the ledger's by more than 2%, or there was a split
    or bonus since the call (the two prices would be on different share bases)
  * the stock and the benchmark were last traded on different dates
Exit code 1 if any call could not be marked. If none could, the output file is left as it was.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from price_ledger import score  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
BENCHMARKS = {"NIFTY 50": "^NSEI"}
BASIS_TOLERANCE = 0.02
SOURCE = "Yahoo Finance"


def _day(ts):
    return datetime.fromtimestamp(ts, IST).date().isoformat()


def fetch(symbol, start):
    """Daily history from a few days before `start`, with splits and dividends."""
    p1 = int(datetime.fromisoformat(start).replace(tzinfo=IST).timestamp()) - 10 * 86400
    p2 = int(datetime.now(timezone.utc).timestamp()) + 86400
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
           f"?period1={p1}&period2={p2}&interval=1d&events=div,splits")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["chart"]["result"][0]


def mark(call, stock, bench, now_ts):
    """One call against the latest price. Raises ValueError when the comparison would not be like for like."""
    events = stock.get("events") or {}
    if any(_day(s["date"]) > call["date"] for s in (events.get("splits") or {}).values()):
        raise ValueError("split or bonus since the call; restate the call price before marking")
    closes = {_day(t): c for t, c in zip(stock["timestamp"], stock["indicators"]["quote"][0]["close"]) if c}
    then = closes.get(call["date"])
    if then is None:
        raise ValueError(f"source has no close on the call date {call['date']}")
    if abs(then / call["price_at_call"] - 1) > BASIS_TOLERANCE:
        raise ValueError(f"source close on {call['date']} is {then:.2f}, ledger has {call['price_at_call']}; share basis may differ")
    m, b = stock["meta"], bench["meta"]
    d = _day(m["regularMarketTime"])
    if d != _day(b["regularMarketTime"]):
        raise ValueError(f"stock last traded {d}, benchmark {_day(b['regularMarketTime'])}")
    dividends = sum(x["amount"] for x in (events.get("dividends") or {}).values() if _day(x["date"]) > call["date"])
    session = m["currentTradingPeriod"]["regular"]
    obs = {"date": d, "price": round(m["regularMarketPrice"], 2), "benchmark": round(b["regularMarketPrice"], 2),
           "dividends": round(dividends, 2)}
    s = score(call, obs)
    s["status"] = "LIVE"                            # only a ledger observation can be INTERIM or SCORED
    return {"version": call["version"], **obs, "time": datetime.fromtimestamp(m["regularMarketTime"], IST).strftime("%H:%M"),
            "session": "open" if session["start"] <= now_ts < session["end"] else "closed",
            "to_target": round((call["target"] / obs["price"] - 1) * 100, 1), **s}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ledger", default="reports/_knowledge/price_ledger.json")
    ap.add_argument("-o", "--out", help="write live.js here; omit to print only")
    a = ap.parse_args()
    calls = [c for c in json.load(open(a.ledger, encoding="utf-8"))["calls"] if not c.get("superseded_on")]
    if not calls:
        sys.exit("no open calls in the ledger")

    start = min(c["date"] for c in calls)
    symbols = {c["ticker"] + ".NS" for c in calls} | {BENCHMARKS[c["benchmark_name"]] for c in calls}

    def get(sym):
        try:
            return sym, fetch(sym, start)
        except Exception as e:
            return sym, e
    with ThreadPoolExecutor(max_workers=4) as ex:
        data = dict(ex.map(get, sorted(symbols)))

    now_ts, marks, failed = datetime.now(timezone.utc).timestamp(), {}, 0
    for c in calls:
        t, stock, bench = c["ticker"], data[c["ticker"] + ".NS"], data[BENCHMARKS[c["benchmark_name"]]]
        try:
            for x in (stock, bench):
                if isinstance(x, Exception):
                    raise ValueError(f"fetch failed: {x}")
            r = marks[t] = mark(c, stock, bench, now_ts)
        except (ValueError, KeyError, TypeError) as e:
            failed += 1
            print(f"{t:<11} NOT MARKED: {e}")
            continue
        verdict = "n/a" if r["direction_right"] is None else ("right" if r["direction_right"] else "wrong")
        print(f"{t:<11} INR {r['price']:,.2f} ({r['date']} {r['time']} IST, market {r['session']})  "
              f"{c['rating']} {c['target']:g} from {c['price_at_call']:g}: stock {r['stock_return']:+.1f}%, "
              f"{c['benchmark_name']} {r['benchmark_return']:+.1f}%, relative {r['relative']:+.1f}pp, {verdict} so far (day {r['days']})")

    if a.out and marks:
        out = {"fetched_at": datetime.now(IST).isoformat(timespec="minutes"), "source": SOURCE, "marks": marks}
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write("// generated by live_prices.py; do not edit\nwindow.ERIP_LIVE = " + json.dumps(out, indent=1) + ";\n")
        print(f"wrote {a.out}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
