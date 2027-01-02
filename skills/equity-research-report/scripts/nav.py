"""nav.py - mine-life net asset value for a company whose asset is a finite orebody.

The forecast years come from the linked three-statement model (its FCFF, unchanged). After them the
reserve is mined year by year until it is gone. There is no terminal value.

    python nav.py --root reports/<T> --sector "metals & mining"

Reads   data/nav_inputs.json, data/scenarios_3s.json, data/three_statement/scenarios/<case>/model.json,
        data/assumptions.json, data/model_strategy.json
Writes  data/nav.json, and into data/model.json: "nav" plus dcf.target (method "nav")
Run scenario_runs.py first. target_policy.method must be "nav".
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def last(ts, key):
    v = ts["rows"][key]
    v = v["values"] if isinstance(v, dict) else v
    return float(v[-1])


def anchor_from(ts):
    """The final forecast year, from which the remaining mine life is run."""
    return {"revenue": last(ts, "revenue"), "ebitda": last(ts, "ebitda"), "capex": last(ts, "capex"),
            "asset_pool": last(ts, "net_block") + last(ts, "cwip"), "tax": last(ts, "tax_rate"),
            "trade_nwc": last(ts, "receivables") + last(ts, "inventory") - last(ts, "payables")}


def run_out(anchor, tonnes, price, levy, remaining, price_growth, cost_inflation, plan=None, max_years=200):
    """Cash flows after the forecast until `remaining` tonnes are mined.

    tonnes, price  final forecast year output and price (levies fall on every tonne produced)
    plan           optional tonnes for each later year; its end is the end of mining
    Depreciation is by unit of production, so all capital is written off when the ore is gone.
    Trade working capital follows revenue and is recovered in the year after the last tonne."""
    lev0 = levy * price * tonnes / 10                         # MT x INR/t / 10 = INR crore
    opex0 = anchor["revenue"] - lev0 - anchor["ebitda"]
    ratio = anchor["trade_nwc"] / anchor["revenue"]
    pool, nwc, tax = anchor["asset_pool"], anchor["trade_nwc"], anchor["tax"]
    if plan is not None:
        remaining = min(remaining, sum(plan))
    rows, k = [], 0
    while remaining > 1e-9 and k < max_years:
        k += 1
        want = tonnes if plan is None else plan[k - 1]
        q = min(want, remaining)
        f = q / tonnes
        rev = anchor["revenue"] * f * (1 + price_growth) ** k
        levies = lev0 * f * (1 + price_growth) ** k
        opex = opex0 * f * (1 + cost_inflation) ** k
        capex = anchor["capex"] * f * (1 + cost_inflation) ** k
        ebitda = rev - levies - opex
        dep = (pool + capex) * q / remaining
        pool += capex - dep
        t = tax * (ebitda - dep)
        d_nwc = ratio * rev - nwc
        nwc += d_nwc
        remaining -= q
        rows.append({"k": k, "tonnes": q, "revenue": rev, "levies": levies, "opex": opex, "ebitda": ebitda,
                     "depreciation": dep, "tax": t, "capex": capex, "change_in_nwc": d_nwc,
                     "fcff": ebitda - t - capex - d_nwc})
    if remaining > 1e-9:
        raise SystemExit(f"{remaining:.0f} MT still unmined after {max_years} years: check the plan")
    return rows, nwc, pool


def value(ts, tm, case, P, over=None):
    """NAV per share for one case. tm = the DCF timing block of the same three-statement run."""
    o = over or {}
    w = tm["wacc"] + o.get("wacc_add", 0.0)
    per, n = tm["periods"], len(tm["periods"])
    wts = [tm["first_year_share"]] + [1.0] * (n - 1)
    fcff = ts["bridge"]["fcff"][:n]
    prod = case["prod"][-n:]
    reserve = o.get("reserve_mt", case["reserve_mt"])
    left = reserve - sum(prod)
    if left < 0:
        raise SystemExit("the forecast mines more than the reserve")
    pg, ci = o.get("price_growth", P["price_growth"]), o.get("cost_inflation", P["cost_inflation"])
    rows, nwc, pool = run_out(anchor_from(ts), prod[-1], case["px"][-1], P["levy"], left, pg, ci, o.get("plan"))
    pv1 = sum(f * s / (1 + w) ** t for f, s, t in zip(fcff, wts, per))
    pv2 = sum(r["fcff"] / (1 + w) ** (per[-1] + r["k"]) for r in rows)
    pvw = nwc / (1 + w) ** (per[-1] + len(rows) + 1)
    J = dict(P.get("jv") or {}, **case.get("jv", {}))
    # "book": the stake at cost, for a venture that discloses no costs or budget. "dcf": its own cash flows.
    jv = 0.0 if not J or o.get("no_jv") else (J["book_cr"] if J.get("carry") == "book" else
                                              joint_venture(J, case, P, tm, w, pg, ci))
    parts = {"forecast_years": pv1, "remaining_mine_life": pv2, "working_capital_recovered": pvw,
             "less_net_debt": -tm["net_debt"], "less_leases": -tm["lease_liabilities"],
             "less_minority_interest": -tm["minority_interest"], "less_mine_closure": -P["closure_provision_cr"],
             "other_investments": P["other_investments_cr"], "joint_venture": jv}
    eq = sum(parts.values())
    now = eq * tm["roll_forward"] / tm["shares"]
    mined = sum(prod) + sum(r["tonnes"] for r in rows)
    return {"value_per_share": now, "enterprise_value": pv1 + pv2 + pvw, "equity_at_balance_date": eq, "bridge": parts,
            "bridge_per_share": {k: v * tm["roll_forward"] / tm["shares"] for k, v in parts.items()},
            "wacc": w, "reserve_mt": reserve, "tonnes_mined": mined, "years_after_forecast": len(rows),
            "last_year": P["first_fy"] + n + len(rows) - 1, "unrecovered_assets": pool, "tail": rows,
            "tail_share_of_ev_%": 100 * (pv2 + pvw) / (pv1 + pv2 + pvw)}


def joint_venture(J, case, P, tm, w, pg, ci):
    """Our share of an equity-accounted mine: same price, levy and unit cost, its own tonnes and capex."""
    n, px, tax = len(J["mt"]), case["px"][-len(tm["periods"]):], J["tax"]
    left, pool, nwc, pv, k, prev = J["reserve_mt"], J.get("asset_pool", 0.0), 0.0, 0.0, 0, 0.0
    while left > 1e-9:
        q = min(J["mt"][k] if k < n else J["mt"][-1], left)
        nxt = J["mt"][k + 1] if k + 1 < n else J["mt"][-1]
        price = px[k] if k < n else px[-1] * (1 + pg) ** (k - n + 1)
        infl = J["first_year_cost_step"] * (1 + ci) ** k
        rev = price * q / 10
        ebitda = rev * (1 - P["levy"]) - J["cash_cost"] * infl * q / 10
        capex = (J["growth_capex_per_mt"] * max(0.0, nxt - q) * (k < n) + J["sustaining_per_mt"] * q) * (1 + ci) ** k
        if k == 0:
            capex += J["growth_capex_per_mt"] * q
        dep = (pool + capex) * q / left
        pool += capex - dep
        d = J["nwc_to_revenue"] * (rev - prev)
        t = tm["periods"][0] + k
        pv += (ebitda - tax * (ebitda - dep) - capex - d) / (1 + w) ** t
        nwc, prev, left, k = nwc + d, rev, left - q, k + 1
    pv += nwc / (1 + w) ** (tm["periods"][0] + k)
    return pv * J["stake"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True)
    ap.add_argument("--sector", required=True)
    a = ap.parse_args()
    import model
    import scenario_runs as sr
    root = os.path.abspath(a.root)
    rd = lambda *p: json.load(open(os.path.join(root, "data", *p), encoding="utf-8"))
    P, A, S, M = rd("nav_inputs.json"), rd("assumptions.json"), rd("scenarios_3s.json"), rd("model.json")
    tp = A.get("target_policy") or {}
    if tp.get("method") != "nav":
        raise SystemExit("target_policy.method is not 'nav': set it in decisions.json and rebuild")
    strat = os.path.join(root, "data", "model_strategy.json")
    out = {"method": "mine-life NAV", "price_growth": P["price_growth"], "cost_inflation": P["cost_inflation"], "cases": {}}
    st = {n: rd("three_statement", "scenarios", n, "model.json") for n in S["cases"]}
    for n in S["cases"]:
        t = S["cases"][n]["timing"]
        c = out["cases"][n] = value(st[n], t, P["cases"][n], P)
        br = st[n]["bridge"]
        call = model.house_call(c["value_per_share"], t["cost_of_equity"], br["dividends"][0] / br["shares"][0],
                                float(A["current_price"]), tp)
        c["target"], c["rating"] = call["target"], call["rating"]
    base, tm = out["cases"]["base"], S["cases"]["base"]["timing"]

    def flex(item):
        name, f = item
        ts, t, case = st["base"], tm, dict(P["cases"]["base"], **f.get("case", {}))
        if f.get("drivers"):
            b = copy.deepcopy(A)
            for k in sr.FM_KEYS + sr.VAL_KEYS:
                if k in f["drivers"]:
                    b[k] = f["drivers"][k]
            m, ts = sr.value_case(root, b, name, a.sector, strat, with_statements=True)
            t = m["dcf"]["timing"]
        q = dict(P, **f.get("params", {}))
        if f.get("jv"):
            q["jv"] = dict(P["jv"], **f["jv"])
        r = value(ts, t, case, q, f.get("over"))
        return name, {"label": f["label"], "why": f.get("why"), "value_per_share": r["value_per_share"],
                      "change": r["value_per_share"] - base["value_per_share"], "last_year": r["last_year"]}
    sr._BASE[root] = A            # shared by the threads below
    with ThreadPoolExecutor(4) as ex:
        out["flexes"] = dict(ex.map(flex, (P.get("flexes") or {}).items()))
    b = M["dcf"]
    ts = st["base"]
    dps = ts["bridge"]["dividends"][0] / ts["bridge"]["shares"][0]
    call = model.house_call(base["value_per_share"], tm["cost_of_equity"], dps, float(A["current_price"]), tp)
    b["target"] = {"method": "nav", **call, "exit_multiple": None, "value_at_exit_multiple": None}
    out["target"] = b["target"]
    out["perpetuity_dcf_value"] = b["bridge"]["Intrinsic value per share (INR)"]
    v = [c["value_per_share"] for c in out["cases"].values()]
    out["range"] = {"low": min(v), "base": base["value_per_share"], "high": max(v)}
    M["nav"] = {k: v for k, v in out.items() if k != "target"}
    for name, obj in (("nav.json", out), ("model.json", M)):
        json.dump(obj, open(os.path.join(root, "data", name), "w", encoding="utf-8"), indent=1)
    for n, c in out["cases"].items():
        print(f"  {n:5} INR {c['value_per_share']:.1f}  mined {c['tonnes_mined']:.0f} of {c['reserve_mt']:.0f} MT, "
              f"last year FY{c['last_year']}, after-forecast share {c['tail_share_of_ev_%']:.0f}%")
    print("  bridge/share", {k: round(x, 2) for k, x in base["bridge_per_share"].items()})
    for n, f in out["flexes"].items():
        print(f"  {f['label']:58} {f['value_per_share']:6.1f} ({f['change']:+.1f})  to FY{f['last_year']}")
    print(f"  target {call['target']:.0f} {call['rating']} ({call['upside']:+.1%}); forward {call['forward_value']:.2f}; "
          f"perpetuity DCF {out['perpetuity_dcf_value']}")


if __name__ == "__main__":
    main()
