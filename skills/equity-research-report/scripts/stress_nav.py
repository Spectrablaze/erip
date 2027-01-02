"""stress_nav.py - stress tests for a company valued on its mine life (target_policy.method "nav").

Called by stress_test.py. Shocks are physical (price, tonnes, unit cost, capital in rupees), because a
percent-of-sales shock cannot say what a price fall or a stopped mine does to a miner. The report supplies
the translation in the module named by spec["build_module"], relative to the report root:

    physical(ops) -> {"drivers": {...}, "case": {"prod": [...], "px": [...]}, "assumptions": {...}, "over": {...}}

drivers      replace the scenario drivers in assumptions.json (the keys scenario_runs applies)
case         tonnes and prices for nav.value
assumptions  any other assumption the shock moves, such as dso
over         nav.value overrides (reserve, a mining plan, discount rate)

Every run rebuilds the three statements, then values them with nav.value, the function behind the target.
A spec case may carry "one_off_cash": {"amount_cr": X, "year": i}: a payment the model has no line for. It is
taken off value per share undiscounted and added to net debt from year i on, with interest on any borrowing it
forces. That is arithmetic beside the model, and the result is marked "overlay".

Invariants: the unshocked run equals nav.json; spec["reconcile"] cases equal the nav.json flex they repeat; value
rises with the grid's x driver and moves with y in the stated direction; no adverse case raises value or matches
the base; every balance sheet ties.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import model
import nav
import scenario_runs as sr


def _module(path):
    sys.path.insert(0, os.path.dirname(path))       # the report's module may import its neighbours
    sp = importlib.util.spec_from_file_location("stress_build", path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def run_nav(root, sector, spec, A, strat, metrics, skip_grid=False, workers=None):
    workers = workers or max(2, min(8, (os.cpu_count() or 4) // 2))
    rd = lambda *p: json.load(open(os.path.join(root, "data", *p), encoding="utf-8"))
    P, NV, tp, th = rd("nav_inputs.json"), rd("nav.json"), A["target_policy"], spec.get("thresholds", {})
    phys = _module(os.path.join(root, spec["build_module"])).physical
    sr._BASE[root] = A                              # shared by the threads below
    viol = []

    def run(ops, one_off=None):
        f = phys(ops)
        b = copy.deepcopy(A)
        for k, v in (f.get("drivers") or {}).items():
            if k in sr.FM_KEYS + sr.VAL_KEYS:
                b[k] = v
        b.update(f.get("assumptions") or {})
        m, ts = sr.value_case(root, b, "stress", sector, strat, with_statements=True)
        tm = m["dcf"]["timing"]
        r = nav.value(ts, tm, dict(P["cases"]["base"], **(f.get("case") or {})), P, f.get("over"))
        row = lambda k: ts["rows"][k]["values"] if isinstance(ts["rows"][k], dict) else ts["rows"][k]
        n = len(ts["bridge"]["periods"])
        if max(abs(x) for x in row("chk_balance")[-n:]) > 0.5:
            viol.append("a stressed balance sheet does not tie")
        val = r["value_per_share"]
        out = metrics(m, ts, th)
        out["net_debt_path"] = [round(x) for x in row("s_net_debt")[-n:]]
        if one_off:
            x, i0 = one_off["amount_cr"], one_off["year"]
            val -= x / tm["shares"]
            eb, intr, cash, floor = (row(k)[-n:] for k in ("ebitda", "interest_expense", "cash", "min_cash"))
            kd = tm.get("cost_of_debt") or float(A["cost_of_debt"]) / (100 if float(A["cost_of_debt"]) > 1 else 1)
            hole = [max(0.0, fl - (c - x)) if i >= i0 else 0.0 for i, (c, fl) in enumerate(zip(cash, floor))]
            nd = [d + (x if i >= i0 else 0) for i, d in enumerate(row("s_net_debt")[-n:])]
            lev = [d / e for d, e in zip(nd, eb)]
            cov = [e / (q + h * kd) for e, q, h in zip(eb, intr, hole)]
            per = ts["bridge"]["periods"]
            k1, k2, k3 = lev.index(max(lev)), cov.index(min(cov)), hole.index(max(hole))
            out.update(overlay=True, net_debt_path=[round(v) for v in nd], nd_ebitda_path=[round(v, 2) for v in lev],
                       peak_nd_ebitda=round(lev[k1], 2), peak_nd_ebitda_year=per[k1], min_interest_cover=round(cov[k2], 2),
                       min_interest_cover_year=per[k2], peak_revolver=round(hole[k3]), peak_revolver_year=per[k3],
                       min_cash_headroom=round(min(c - fl - (x if i >= i0 else 0) for i, (c, fl) in enumerate(zip(cash, floor)))))
        br, per = [], ts["bridge"]["periods"]
        lim = th.get("net_debt_ebitda_max")
        if lim:
            yrs = [p for p, v in zip(per, out["nd_ebitda_path"]) if v > lim["value"]]
            if yrs:
                br.append(("net cash gone" if lim["value"] == 0 else f"net debt/EBITDA above {lim['value']}x")
                          + f" in {yrs[0]}" + (f" to {yrs[-1]}" if len(yrs) > 1 else ""))
        lim = th.get("interest_cover_min")
        if lim and out["min_interest_cover"] is not None and out["min_interest_cover"] < lim["value"]:
            br.append(f"interest cover below {lim['value']}x in {out['min_interest_cover_year']}")
        if out["peak_revolver"] > 0:
            br.append(f"revolver drawn, peak INR {out['peak_revolver']:,} Cr")
        b_ = ts["bridge"]
        call = model.house_call(val, tm["cost_of_equity"], b_["dividends"][0] / b_["shares"][0], float(A["current_price"]), tp)
        out.update(value_per_share=round(val, 1), _v=val, target=call["target"], rating=call["rating"], breaches=br,
                   peak_net_debt=max(out["net_debt_path"]), last_year=r["last_year"])
        return out

    grid = spec.get("grid") if not skip_grid else None
    jobs = [([], None)] + [(c["flex"], c.get("one_off_cash")) for c in spec["cases"]]
    if grid:
        gx, gy = grid["x"], grid["y"]
        jobs += [([dict(gx["flex"], by=x), dict(gy["flex"], by=y)], None) for y in gy["steps"] for x in gx["steps"]]

    def bisect(rv):
        lim = th[rv["threshold"]]["value"]
        key = "peak_nd_ebitda" if rv["threshold"] == "net_debt_ebitda_max" else "min_interest_cover"
        bad = (lambda r: r[key] > lim) if key == "peak_nd_ebitda" else (lambda r: r[key] < lim)
        lo, hi = float(rv.get("neutral", 0.0)), float(rv["max_shock"])
        r_hi = run([dict(rv["flex"], by=hi)])
        head = {k: rv[k] for k in ("label", "threshold", "unit") if k in rv}
        if not bad(r_hi):
            return dict(head, shock=None, result="no breach up to " + (f"{hi:,.0f}" if rv.get("neutral") else f"{hi:+g}") + rv.get("unit", ""), at_shock=r_hi)
        for _ in range(int(rv.get("iterations", 7))):
            mid = (lo + hi) / 2
            r = run([dict(rv["flex"], by=mid)])
            lo, hi, r_hi = (lo, mid, r) if bad(r) else (mid, hi, r_hi)
        return dict(head, shock=round(hi, 2), result="breaches at " + (f"{hi:,.0f}" if rv.get("neutral") else f"{hi:+.1f}") + rv.get("unit", ""), at_shock=r_hi)

    with ThreadPoolExecutor(workers) as ex:
        rev = [ex.submit(bisect, rv) for rv in spec.get("reverse", [])]
        res = list(ex.map(lambda j: run(*j), jobs))
        rev = [f.result() for f in rev]
    base, cases, cells = res[0], res[1:1 + len(spec["cases"])], res[1 + len(spec["cases"]):]
    nb = NV["cases"]["base"]["value_per_share"]
    if abs(base["_v"] - nb) > 0.005:
        viol.append(f"the unshocked run gives {base['_v']:.3f}, not the nav.json base {nb:.3f}")
    for c, r in zip(spec["cases"], cases):
        r.update({k: c.get(k) for k in ("name", "why", "watch")})
        if r["_v"] >= base["_v"] - 1e-6:
            viol.append(f"case '{c['name']}' does not lower value ({r['_v']:.2f} against {base['_v']:.2f})")
        if c.get("reconcile"):
            want = NV["flexes"][c["reconcile"]]["value_per_share"]
            if abs(r["_v"] - want) > 0.005:
                viol.append(f"case '{c['name']}' gives {r['_v']:.3f}; nav.json {c['reconcile']} gives {want:.3f}")
    g = None
    if grid:
        nx = len(gx["steps"])
        cells = [cells[i:i + nx] for i in range(0, len(cells), nx)]
        up = gy.get("direction", 1)
        for yi, r in enumerate(cells):
            viol += [f"grid: value falls as {gx['label']} rises" for a, b in zip(r, r[1:]) if b["_v"] <= a["_v"]]
            if yi:
                viol += [f"grid: value moves the wrong way with {gy['label']}" for a, b in zip(cells[yi - 1], r)
                         if (b["_v"] - a["_v"]) * up <= 0]
        keep = ("label", "steps", "labels")
        g = {"x": {k: gx[k] for k in keep if k in gx}, "y": {k: gy[k] for k in keep if k in gy},
             "cells": [[{"value": c["value_per_share"], "peak_nd_ebitda": c["peak_nd_ebitda"], "rating": c["rating"],
                         "peak_revolver": c["peak_revolver"]} for c in r] for r in cells]}
    for r in [base] + cases + [x["at_shock"] for x in rev]:
        r.pop("_v", None)
    return base, cases, g, rev, viol
