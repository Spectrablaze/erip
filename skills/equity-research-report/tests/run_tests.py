"""run_tests.py - tests anyone can run, with no source documents.

The two sample reports rest on third-party filings that cannot be published, so they cannot be
re-run outside this machine. These tests can. They use a synthetic company and expected answers
that come from closed-form arithmetic, not from the engine being tested:

  DCF engine (model.dcf)
    1  a constant-growth FCFF stream valued with Gordon on FCFF equals the closed form
       C x (1 + WACC)^0.5 / (WACC - g)              (mid-year, no stub)
    2  with RONIC = WACC the terminal value is NOPAT(N+1) / WACC whatever the growth rate
    3  a first-year stub weights and times the first cash flow exactly as stated
    4  the equity bridge: (EV - net debt - leases - minority + non-operating) x roll-forward / shares
    5  the target: value x (1 + ke)^(h/12) - DPS x h/12, rounded; rating from the bands
  Three-statement engine (financial-model ingest + build_model) on the synthetic company
    6  balance sheet ties, cash ties, reserves roll forward, every forecast year
    7  revenue, EBITDA, tax, PAT and capex follow their drivers exactly
    8  FCFF re-derived from the rows equals the model's FCFF
  Inputs
    9  rate parsing judges a path as a whole (0.36 in a percent path is 0.36%, not 36%)
   11  a raw Screener share count comes out in crore, the forecast's unit (a raw count made
       historical EPS zero and the dividend per share in the target near zero)
  Live prices (live_prices.mark, no network)
   13  a mark adds dividends and compares with the benchmark; it is refused after a split, on a different
       share basis, or when stock and benchmark dates differ
  Mine-life NAV (nav.py)
   14-16  a finite annuity in closed form; ore, capital and tax reconcile over the mine life; the
       perpetuity value is never published as the target when the approved method is NAV
  End to end
   10  the synthetic company's value per share matches tests/expected.json (a golden file: catches
       any change in behaviour; regenerate it deliberately with --update-golden)

    python run_tests.py [--update-golden]
Exit 1 on any failure.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SKILLS = os.path.dirname(SKILL)
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "financial-model", "scripts"))
import model  # noqa: E402

PY = sys.executable
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}  {detail}")


def close(a, b, rel=1e-9, abs_=1e-6):
    return abs(a - b) <= max(abs_, rel * max(abs(a), abs(b)))


# ---------------------------------------------------------------------------------- DCF engine
def base_inputs(fcff, ebit, tax=0.25, **extra):
    """A minimal R and A for model.dcf with the three-statement bridge supplying the cash flows."""
    n = len(fcff)
    R = {"_series": {"sales": [100.0] * 5, "ebit": [20.0] * 5, "dep": [5.0] * 5, "tax_rate": [25.0] * 5,
                     "debt": [50.0] * 5, "cash": [10.0] * 5, "shares": [10.0] * 5}}
    A = {"rf": 7.0, "erp": 5.0, "beta": 1.0, "cost_of_debt": 8.0, "tax_rate": tax * 100, "target_debt_weight": 0.0,
         "forecast_years": n, "terminal_growth": 4.0, "net_debt": 40.0, "shares_out": 10.0, "current_price": 100.0,
         "mid_year_convention": True, "fcff_from_model": True, "non_operating_assets": 0.0,
         "_bridge": {"periods": [f"Y{i + 1}" for i in range(n)], "fcff": fcff, "ebit": ebit,
                     "ebitda": [e + 5 for e in ebit], "revenue": [100.0 * (i + 1) for i in range(n)],
                     "depreciation": [5.0] * n, "capex": [5.0] * n, "change_in_nwc": [0.0] * n,
                     "tax_rate": [tax] * n}}
    A.update(extra)
    return R, A


def test_dcf():
    W = 0.07 + 1.0 * 0.05                                   # ke = rf + beta x erp, no debt weight
    g, C, n = 0.04, 100.0, 10
    fcff = [C * (1 + g) ** t for t in range(n)]
    R, A = base_inputs(fcff, [50.0] * n)
    d = model.dcf(R, A)
    ev = d["timing"]["pv_explicit"] + d["bridge"]["PV of terminal value"]
    ev_exact = d["timing"]["pv_explicit"] + (fcff[-1] * (1 + g) / (W - g)) / (1 + W) ** (n - 0.5)
    closed = C * (1 + W) ** 0.5 / (W - g)
    check("1 Gordon on FCFF = closed form", close(ev_exact, closed, rel=1e-9),
          f"engine {ev_exact:.6f} vs closed form {closed:.6f} (bridge rounds to {ev:.0f})")

    # 2: RONIC = WACC -> TV = NOPAT(N+1) / WACC for any g
    nopat = 60.0 * (1 - 0.25)
    tvs = []
    for gg in (2.0, 5.0):
        R, A = base_inputs([10.0] * n, [60.0] * n, terminal_ronic=W * 100, terminal_growth=gg)
        tvs.append(model.dcf(R, A)["bridge"]["Terminal value"])
    expect = nopat * (1 + 0.02) / W     # NOPAT(N+1) at g=2%; at g=5% it is NOPAT x 1.05 / W
    check("2 RONIC = WACC: TV = NOPAT(N+1) / WACC", close(tvs[0], round(expect), abs_=1) and
          close(tvs[1], round(nopat * 1.05 / W), abs_=1), f"TV {tvs} vs {round(expect)}, {round(nopat * 1.05 / W)}")

    # 3: stub - balance date 30 Jun, first FY ends 31 Mar next year -> 0.75 of year 1 at t = 0.375
    R, A = base_inputs([100.0] * 3, [50.0] * 3, balance_date="2026-06-30", first_fy_end="2027-03-31")
    t = model.dcf(R, A)["timing"]
    f = (date(2027, 3, 31) - date(2026, 6, 30)).days / 365.25
    pv = 100 * f / (1 + W) ** (f / 2) + 100 / (1 + W) ** (f + 0.5) + 100 / (1 + W) ** (f + 1.5)
    check("3 stub weighting and timing", close(t["first_year_share"], f) and close(t["pv_explicit"], pv),
          f"share {t['first_year_share']:.4f} vs {f:.4f}; PV {t['pv_explicit']:.4f} vs {pv:.4f}")

    # 4: equity bridge with every claim and a roll-forward
    R, A = base_inputs([100.0] * 3, [50.0] * 3, balance_date="2026-03-31", first_fy_end="2027-03-31",
                       valuation_date="2026-08-07", lease_liabilities=30.0, minority_interest=20.0,
                       non_operating_assets=15.0)
    d = model.dcf(R, A)
    tm = d["timing"]
    ev = tm["pv_explicit"] + (100 * 1.04 / (W - 0.04)) / (1 + W) ** tm["terminal_period"]
    roll = (1 + W) ** ((date(2026, 8, 7) - date(2026, 3, 31)).days / 365.25)
    vps = (ev - 40 - 30 - 20 + 15) * roll / 10
    check("4 equity bridge and roll-forward", close(tm["roll_forward"], roll) and
          abs(d["bridge"]["Intrinsic value per share (INR)"] - round(vps)) <= 0,
          f"value {d['bridge']['Intrinsic value per share (INR)']} vs {vps:.4f}")

    # 5: target policy
    A["target_policy"] = {"method": "dcf", "horizon_months": 12, "round": 5, "buy_above": 15, "sell_below": 10}
    A["_bridge"]["dividends"] = [20.0, 20.0, 20.0]
    A["_bridge"]["shares"] = [10.0, 10.0, 10.0]
    tg = model.dcf(R, A)["target"]
    fwd = vps * (1 + W) - 2.0
    exp_t = round(fwd / 5) * 5
    exp_r = "BUY" if exp_t / 100 - 1 > 0.15 else ("SELL" if exp_t / 100 - 1 < -0.10 else "HOLD")
    check("5 target and rating", tg["target"] == exp_t and tg["rating"] == exp_r,
          f"target {tg['target']} {tg['rating']} vs {exp_t} {exp_r}")


# ------------------------------------------------------------------ synthetic three-statement
def synthetic_financials():
    """A made-up company whose history is internally consistent. Nothing here is real."""
    years = [f"Mar-{y}" for y in range(19, 27)]
    n = len(years)
    sales = [1000 * 1.10 ** i for i in range(n)]
    opex = [s * 0.70 for s in sales]
    dep = [s * 0.05 for s in sales]
    intr = [20.0] * n
    oi = [s * 0.01 for s in sales]
    pbt = [s - o - d - i + x for s, o, d, i, x in zip(sales, opex, dep, intr, oi)]
    tax = [p * 0.25 for p in pbt]
    np_ = [p - t for p, t in zip(pbt, tax)]
    div = [p * 0.20 for p in np_]
    eq_cap = [100.0] * n
    reserves, r = [], 900.0
    for i in range(n):
        r = r + (np_[i] - div[i] if i else 0)
        reserves.append(r)
    borrow = [250.0] * n
    recv = [s * 60 / 365 for s in sales]
    invn = [s * 0.30 * 20 / 365 for s in sales]
    payables = [s * 0.30 * 30 / 365 for s in sales]
    other_liab = [p + s * 0.05 for p, s in zip(payables, sales)]
    net_block = [600 * 1.10 ** i for i in range(n)]
    cwip = [s * 0.05 for s in sales]
    invest = [50.0] * n
    total = [a + b + c + d for a, b, c, d in zip(eq_cap, reserves, borrow, other_liab)]
    other_assets = [t - nb - cw - iv for t, nb, cw, iv in zip(total, net_block, cwip, invest)]
    cash = [oa - rv - iv - s * 0.04 for oa, rv, iv, s in zip(other_assets, recv, invn, sales)]
    rnd = lambda xs: [round(x, 2) for x in xs]
    return {
        "company": "SynthCo Ltd (synthetic test company)", "meta": {"face_value": 10.0, "current_price": 100.0},
        "annual": {"periods": years, "Sales": rnd(sales), "Power and Fuel": [0.0] * n, "Other Mfr. Exp": rnd(opex),
                   "Employee Cost": [0.0] * n, "Selling and admin": [0.0] * n, "Other Expenses": [0.0] * n,
                   "Other Income": rnd(oi), "Depreciation": rnd(dep), "Interest": rnd(intr),
                   "Profit before tax": rnd(pbt), "Tax": rnd(tax), "Net profit": rnd(np_), "Dividend Amount": rnd(div),
                   "Expenses": rnd(opex), "Operating Profit": rnd([s - o for s, o in zip(sales, opex)])},
        "balance": {"periods": years, "Equity Share Capital": eq_cap, "Reserves": rnd(reserves), "Borrowings": borrow,
                    "Other Liabilities": rnd(other_liab), "Total": rnd(total), "Net Block": rnd(net_block),
                    "Capital Work in Progress": rnd(cwip), "Investments": invest, "Other Assets": rnd(other_assets),
                    "Receivables": rnd(recv), "Inventory": rnd(invn), "Cash & Bank": rnd(cash),
                    "No. of Equity Shares": [10.0e7] * n, "Face value": [10.0] * n, "Trade Payables": rnd(payables)},
        "cashflow": {"periods": years, "Cash from Operating Activity": [None] * n, "Cash from Investing Activity": [None] * n,
                     "Cash from Financing Activity": [None] * n, "Net Cash Flow": [None] * n},
        "quarterly": {"periods": [], "Sales": []},
    }


SYN_ASSUMPTIONS = {
    "company": "SynthCo Ltd", "sector": "industrials", "forecast_years": 5,
    "revenue_growth": [12.0, 10.0, 8.0, 6.36, 5.0], "ebit_margin": [25.0] * 5, "dep_pct_sales": [5.0] * 5,
    "capex_pct_sales": [8.0] * 5, "tax_rate": 25.0, "dso": 60, "dio": 20, "dpo": 30, "dividend_payout": 20.0,
    "cost_of_debt": 8.0, "rf": 7.0, "erp": 5.0, "beta": 1.0, "target_debt_weight": 10.0, "terminal_growth": 4.0,
    "net_debt": 50.0, "shares_out": 10.0, "current_price": 100.0, "mid_year_convention": True,
    "terminal_ronic": 14.0, "balance_date": "2026-03-31", "first_fy_end": "2027-03-31", "valuation_date": "2026-06-30",
    "target_policy": {"method": "dcf", "horizon_months": 12, "round": 5, "buy_above": 15, "sell_below": 10},
}


def run_synthetic(td):
    fin = os.path.join(td, "financials.json")
    json.dump(synthetic_financials(), open(fin, "w"))
    ap = os.path.join(td, "assumptions.json")
    json.dump(SYN_ASSUMPTIONS, open(ap, "w"))
    fm = os.path.join(SKILLS, "financial-model", "scripts")
    mi, outdir = os.path.join(td, "model_input.json"), os.path.join(td, "ts")
    for cmd in ([PY, os.path.join(fm, "ingest.py"), "--screener", fin, "--assumptions", ap, "-o", mi],
                [PY, os.path.join(fm, "build_model.py"), "--in", mi, "--outdir", outdir, "--no-xlsx"],
                [PY, os.path.join(SKILL, "scripts", "model.py"), fin, ap, "--sector", "industrials",
                 "--fm", os.path.join(outdir, "model.json"), "--fcff-from-model", "-o", os.path.join(td, "m.json")]):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"synthetic run failed: {' '.join(cmd[:2])}\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    return json.load(open(os.path.join(outdir, "model.json"))), json.load(open(os.path.join(td, "m.json")))


def test_three_statement(ts):
    r, n = ts["rows"], len(ts["bridge"]["periods"])
    v = lambda k: (r[k]["values"] if isinstance(r[k], dict) else r[k])
    f = lambda k: v(k)[-n:]
    h = lambda k: v(k)[-n - 1]                     # last actual
    ta, tle = f("total_assets") if "total_assets" in r else None, None
    blocking = [i for i in ts["checks"]["items"] if not i["ok"] and i.get("severity") == "blocking"]
    check("6 balance sheet, cash and reserves tie (engine checks)", not blocking,
          "; ".join(i["label"] for i in blocking) or f"{len(ts['checks']['items'])} checks")
    g = [x / 100 for x in SYN_ASSUMPTIONS["revenue_growth"]]
    rev = f("revenue")
    prev = [h("revenue")] + rev[:-1]
    ok_rev = all(close(rev[i], prev[i] * (1 + g[i]), rel=1e-9) for i in range(n))
    ebitda_m = [(e + d) / 100 for e, d in zip(SYN_ASSUMPTIONS["ebit_margin"], SYN_ASSUMPTIONS["dep_pct_sales"])]
    ok_ebitda = all(close(f("ebitda")[i], rev[i] * ebitda_m[i], rel=1e-9) for i in range(n))
    ok_capex = all(close(f("capex")[i], rev[i] * 0.08, rel=1e-9) for i in range(n))
    pbt, tax, pat = f("pbt"), f("tax"), f("pat")
    ok_tax = all(close(tax[i], pbt[i] * 0.25, rel=1e-9) and close(pat[i], pbt[i] - tax[i], rel=1e-9) for i in range(n))
    check("7 revenue, EBITDA, capex, tax and PAT follow their drivers", ok_rev and ok_ebitda and ok_capex and ok_tax,
          f"revenue {ok_rev}, EBITDA {ok_ebitda}, capex {ok_capex}, tax/PAT {ok_tax}")
    ebit, dep, capex, dnwc = f("ebit"), f("dep_charge"), f("capex"), f("d_nwc")
    fcff = [ebit[i] * (1 - 0.25) + dep[i] - capex[i] - dnwc[i] for i in range(n)]
    check("8 FCFF re-derived from the rows", all(close(fcff[i], ts["bridge"]["fcff"][i], rel=1e-6, abs_=1e-3) for i in range(n)),
          f"Y1 {fcff[0]:.3f} vs model {ts['bridge']['fcff'][0]:.3f}")
    # Screener gives a raw share count (1e8 here); history must come out in crore like the forecast
    sh = v("shares")
    check("11 share history in crore, same unit as the forecast", all(close(x, 10.0) for x in sh if x),
          f"history {sh[0]:g} ... forecast {sh[-1]:g}")


def test_rate_parsing():
    import ingest
    a = ingest._rate([13.0, 6.4, 0.36])
    b = ingest._rate([0.12, 0.10])
    c = ingest._rate(12.0), ingest._rate(0.5)
    ok = close(a[2], 0.0036) and close(a[0], 0.13) and close(b[0], 0.12) and close(c[0], 0.12) and close(c[1], 0.5)
    check("9 rate parsing judges the whole path", ok, f"[13, 6.4, 0.36] -> {[round(x, 4) for x in a]}")


def test_dead_flex():
    import scenario_runs as sr
    base = {"revenue_growth": [10.0, 9.0], "ebitda_margin": [20.0, 20.0], "ebit_margin": [15.0, 15.0],
            "nwc_pct_sales": [5.0, 5.0], "dso": 30.0, "dio": 60.0, "dpo": 45.0, "rf": 0.07}
    with tempfile.TemporaryDirectory() as td:
        def dead(**ch):
            return sr.dead_flex_keys(td, base, {**base, **ch})
        ok = (dead(nwc_pct_sales=[8.0, 8.0]) == ["nwc_pct_sales"]            # ingest never reads it
              and dead(dio=80.0) == [] and dead(revenue_growth=[7.0, 6.0]) == []
              and dead(rf=0.08) == []                                         # model.py reads it
              and dead(ebit_margin=[12.0, 12.0], ebitda_margin=[17.0, 17.0]) == [])   # the 'margin' op
    check("12 a flex on a key the three-statement model never reads is caught", ok)


def test_live_marks():
    import copy

    import live_prices as lp
    ts = lambda d, h=15: int(datetime(2026, 1, d, h, 30, tzinfo=lp.IST).timestamp())  # noqa: E731
    call = {"ticker": "SYN", "version": 1, "rating": "SELL", "target": 80.0, "date": "2026-01-05",
            "price_at_call": 100.0, "benchmark_at_call": 1000.0}

    def chart(then, now):
        return {"meta": {"regularMarketPrice": now, "regularMarketTime": ts(20),
                         "currentTradingPeriod": {"regular": {"start": ts(20, 9), "end": ts(20)}}},
                "timestamp": [ts(5, 9), ts(20, 9)], "indicators": {"quote": [{"close": [then, now]}]}}
    stock, bench = chart(100.0, 90.0), chart(1000.0, 1050.0)
    stock["events"] = {"dividends": {"a": {"date": ts(12, 9), "amount": 2.0}, "b": {"date": ts(2, 9), "amount": 9.0}}}
    r = lp.mark(call, stock, bench, ts(20, 12))
    ok = (close(r["stock_return"], -8.0) and close(r["benchmark_return"], 5.0) and close(r["relative"], -13.0)
          and r["direction_right"] is True and r["status"] == "LIVE" and r["session"] == "open")

    def refused(s, b):
        try:
            lp.mark(call, s, b, ts(20, 12))
        except ValueError:
            return True
        return False
    split, late = copy.deepcopy(stock), copy.deepcopy(bench)
    split["events"]["splits"] = {"a": {"date": ts(10, 9)}}
    late["meta"]["regularMarketTime"] = ts(19)
    ok = ok and refused(split, bench) and refused(chart(50.0, 45.0), bench) and refused(stock, late)
    check("13 live marks: dividends in, unlike-for-like refused", ok, f"relative {r['relative']:+.1f}pp")


def test_nav():
    import nav
    # 14: level output, no inflation, no assets, tax or working capital -> an annuity plus a part year
    a = {"revenue": 100.0, "ebitda": 40.0, "capex": 0.0, "asset_pool": 0.0, "tax": 0.0, "trade_nwc": 0.0}
    rows, _, _ = nav.run_out(a, 10.0, 50.0, 0.4, 75.0, 0.0, 0.0)
    w, got = 0.1, sum(r["fcff"] / 1.1 ** r["k"] for r in rows)
    want = 40 * (1 - 1.1 ** -7) / w + 20 / 1.1 ** 8
    check("14 mine-life value = closed-form annuity", len(rows) == 8 and close(got, want), f"{got:.6f} vs {want:.6f}")
    # 15: tonnes, asset write-off and tax over the whole life reconcile to totals worked out by hand
    b = {"revenue": 100.0, "ebitda": 40.0, "capex": 5.0, "asset_pool": 60.0, "tax": 0.25, "trade_nwc": 30.0}
    rows, nwc, pool = nav.run_out(b, 10.0, 50.0, 0.4, 100.0, 0.0, 0.0)
    ok = (close(sum(r["tonnes"] for r in rows), 100) and close(pool, 0) and close(nwc, 30)
          and close(sum(r["tax"] for r in rows), 0.25 * (400 - 60 - 50))
          and close(sum(r["fcff"] for r in rows), 400 - 72.5 - 50))
    lo = sum(r["fcff"] for r in nav.run_out(b, 10.0, 50.0, 0.4, 100.0, 0.0, 0.03)[0])
    check("15 ore, capital and tax all reconcile; cost inflation lowers value", ok and lo < 277.5)
    # 16: a NAV policy must never publish the perpetuity value as the target
    R, A = base_inputs([100.0] * 3, [50.0] * 3, target_policy={"method": "nav"})
    check("16 no target from the DCF when the method is NAV", model.dcf(R, A)["target"] is None)


def main():
    update = "--update-golden" in sys.argv
    print("ERIP engine tests (synthetic data only)")
    test_dcf()
    test_rate_parsing()
    test_dead_flex()
    test_live_marks()
    test_nav()
    with tempfile.TemporaryDirectory() as td:
        ts, m = run_synthetic(td)
    test_three_statement(ts)
    got = {"value_per_share": m["dcf"]["bridge"]["Intrinsic value per share (INR)"], "target": m["dcf"]["target"]["target"],
           "rating": m["dcf"]["target"]["rating"], "tv_pct_ev": m["dcf"]["bridge"]["TV as % of EV"],
           "fcff": [round(x, 3) for x in ts["bridge"]["fcff"]]}
    gp = os.path.join(HERE, "expected.json")
    if update or not os.path.exists(gp):
        hist = {k: v for k, v in (json.load(open(gp)) if os.path.exists(gp) else {}).items() if k.startswith("_")}
        json.dump({**got, **hist}, open(gp, "w"), indent=1)
        print(f"  golden file written: {got['value_per_share']} / target {got['target']} {got['rating']}")
    exp = {k: v for k, v in json.load(open(gp)).items() if not k.startswith("_")}   # _history is commentary
    check("10 end to end matches the golden file", got == exp,
          f"value {got['value_per_share']} target {got['target']} {got['rating']}" + ("" if got == exp else f" vs {exp}"))
    fails = [n for n, ok, _ in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(fails)}/{len(RESULTS)} passed" + (f"; FAILED: {', '.join(fails)}" if fails else ""))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
