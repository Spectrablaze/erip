"""nav_sheet.py - the mine-life valuation sheet of the client workbook, as formulas.

Used by live_valuation.py when target_policy.method is "nav". Mirrors scripts/nav.py line by line:
the forecast years come from the DCF sheet, the years after them are mined out in the table at the
foot of the sheet, and the bridge and target sit above it. Nothing here is a pasted result.
"""
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter as COL
from openpyxl.worksheet.pagebreak import Break

TAIL = 40                       # rows of mine life after the forecast; a check fails if it is too few
NUM, INR1, PCT = '#,##0.0;(#,##0.0);"-"', '#,##0.0;(#,##0.0)', '0.0%;(0.0%)'
LEVY = "NAV!$B$8"               # referenced by the Scenarios sheet before this sheet is written


def write(wb, N_, F, P, year1, name, DREF, KE, WACC, TP, dps_ref, sc, fc, S_ROWS, H):
    """N_ the Sheet writer; F names of cells on Scenarios; DREF cells on the DCF sheet; H house formats."""
    ws, n = N_.ws, H["n"]
    lastd, lastf = COL(1 + n), COL(fc[-1])
    N_.title(f"{name} - Mine-life valuation",
             "Forecast cash flows, then the remaining ore mined year by year until it is gone. No terminal value")
    N_.header(4, ["Value"], label="INR cr unless stated")
    X = {k: "DCF!" + v for k, v in DREF.items()}
    st = lambda sheet, lab: f"'{sheet}'!{lastf}{S_ROWS[sheet][lab]}"
    end = f"FY{(year1 + n - 1) % 100:02d}"
    R = {}
    r = 5

    def sec(t):
        nonlocal r
        N_.section(r, t)
        r += 1

    def row(key, lab, v, kind="formula", fmt=NUM, bold=False, note=None, note_col=4):
        nonlocal r
        R[key] = f"$B${r}"
        N_.label(r, lab, 0 if bold else 1, bold, note, note_col)
        cell = N_.put(r, 2, v, kind, fmt, bold)
        if fmt == "@":
            cell.alignment = Alignment(horizontal="right")
        r += 1

    sec("Ore and rates")
    row("reserve", "Ore reserve, active case (MT)", f"=Scenarios!{F['reserve']}", "link", note="Change it on Scenarios, in the case block")
    row("mined", f"Mined in the forecast years, to {end} (MT)", f"=SUM(Scenarios!B{F['prod']}:{lastd}{F['prod']})", "link")
    assert f"$B${r}" == LEVY.split("!")[1]
    row("levy", "Levies (% of ore price, on every tonne produced)", P["levy"], "input", PCT, note="Royalty, DMF, NMET, premium and other charges per tonne; approved assumption")
    row("pg", f"Ore price growth after {end}", P["price_growth"], "input", PCT, note="Approved assumption")
    row("ci", f"Cost and capex inflation after {end}", P["cost_inflation"], "input", PCT, note="Approved assumption")
    r += 1
    sec(f"Starting point: {end} from the three statements")
    row("left", f"Ore left at the end of {end} (MT)", f"={R['reserve']}-{R['mined']}")
    row("t0", "Tonnes produced (MT)", f"=Scenarios!{lastd}{F['prod']}", "link")
    row("p0", "Ore price (INR per tonne)", f"=Scenarios!{lastd}{F['price']}", "link", '#,##0')
    row("rev", "Revenue", "=" + st("Income Statement", "Revenue"), "link")
    row("ebitda", "EBITDA", "=" + st("Income Statement", "EBITDA"), "link")
    row("lev0", "Royalty and other levies", f"={R['levy']}*{R['p0']}*{R['t0']}/10", note="MT x INR per tonne / 10 = INR cr")
    row("opex", "Operating cost before levies", f"={R['rev']}-{R['lev0']}-{R['ebitda']}")
    row("capex", "Capital expenditure", "=" + st("Schedules", "Capital expenditure"), "link", note="Continues per tonne mined, with cost inflation")
    row("pool", "Net fixed assets and work in progress", f"={st('Balance Sheet', 'Net fixed assets')}+{st('Balance Sheet', 'Capital work in progress')}",
        "link", note="Written off over the remaining tonnes")
    row("nwc", "Trade working capital (receivables + inventories - payables)",
        f"={st('Balance Sheet', 'Trade receivables')}+{st('Balance Sheet', 'Inventories')}-{st('Balance Sheet', 'Trade payables')}", "link")
    row("tax", "Tax rate", "=" + st("Drivers", "Effective tax rate"), "link", PCT)
    row("per", "Years from the balance-sheet date to the last forecast cash flow", f"=DCF!{lastd}22", "link", "0.00")
    row("wacc", "WACC", f"={WACC}", "link", "0.00%")
    r += 1

    # rows of the table, known before the bridge that sums it
    bridge_top = r
    tgt_n, chk_n = 15, 5
    t0 = bridge_top + 15 + 1 + tgt_n + 1 + 4 + 1 + chk_n + 1 + 1
    a, b = t0, t0 + TAIL - 1
    rng = lambda c: f"${c}${a}:${c}${b}"

    N_.header(r, ["INR cr", "INR/share"], label="From cash flows to value per share")
    r += 1
    parts = []

    def part(key, lab, f, kind="formula", note=None):
        row(key, lab, f, kind, note=note)
        parts.append(r - 1)

    part("pv1", f"Cash flow, {H['first']} to {end}", f"={X['sum_pv']}", "link", "DCF sheet: same cash flows, same discounting")
    part("pv2", f"Cash flow from the remaining ore, after {end}", f'=SUMIF({rng("D")},">0",{rng("S")})', note="Table below")
    part("pvw", "Working capital recovered in the year after closure", f'=SUMIF({rng("D")},0,{rng("S")})', note="Most is recovered in the last, part year of mining, inside the line above")
    row("ev", "Enterprise value", f"=SUM(B{parts[0]}:B{parts[2]})", bold=True)
    ev_r = r - 1
    part("nd", "Net cash (net debt if negative)", f"=-{X['nd']}", "link")
    part("lease", "Lease liabilities", f"=-{X['lease']}", "link")
    part("nci", "Minority interest", f"=-{X['nci']}", "link")
    part("clos", "Mine closure provision", -P["closure_provision_cr"], "input", P.get("_closure_note", "Annual report, balance at the balance-sheet date"))
    part("inv", "Other investments, at book", P["other_investments_cr"], "input", "Excludes the joint venture, shown on the next line" if P.get("jv") else None)
    if P.get("jv"):
        if P["jv"].get("carry") != "book":
            raise SystemExit("the workbook supports a joint venture carried at book only")
        part("jv", f"{P['jv']['stake']:.0%} of {P['jv']['name']}, at cost", P["jv"]["book_cr"], "input", "Discloses no costs or project budget")
    row("eq", "Equity value at the balance-sheet date", f"=SUM(B{ev_r}:B{r - 1})", bold=True)
    row("roll", "Roll-forward to the valuation date", f"={X['roll']}", "link", "0.0000")
    row("sh", "Shares outstanding (Cr)", f"={X['sh']}", "link", "0.00")
    for k in parts + [ev_r, int(R["eq"].split("$")[-1])]:
        N_.put(k, 3, f"=B{k}*{R['roll']}/{R['sh']}", fmt='#,##0.00;(#,##0.00)', bold=k not in parts)
    row("vps", "Value per share today (INR)", f"={R['eq']}*{R['roll']}/{R['sh']}", fmt='#,##0.00', bold=True)
    r += 1

    sec(f"Target price ({int(TP['horizon_months'])}-month forward)")
    row("tmeth", "Target method", "Mine-life NAV", "formula", "@", note="Approved primary method")
    row("hor", "Horizon (months)", float(TP["horizon_months"]), "input", "0")
    row("ke", "Cost of equity", f"={KE}", "link", PCT)
    row("dps", "Dividend per share, next 12 months (first forecast year)", dps_ref, "link", "0.00")
    row("fwd", "Forward value  (value x (1 + ke)^(h/12) - DPS x h/12)", f"={R['vps']}*(1+{R['ke']})^({R['hor']}/12)-{R['dps']}*{R['hor']}/12", fmt="#,##0.00")
    row("rnd", "Rounding step (INR)", float(TP["round"]), "input", "0")
    row("tgt", "Target price (INR)", f"=ROUND({R['fwd']}/{R['rnd']},0)*{R['rnd']}", fmt=H["inr"], bold=True)
    row("cmp", "Current market price (INR)", f"={X['cmp']}", "link", "#,##0.00")
    row("ups_t", "Upside / (downside) to target", f"={R['tgt']}/{R['cmp']}-1", fmt=PCT)
    row("buy", "BUY above", H["rate"](TP["buy_above"]), "input", PCT, note="House rating policy")
    row("sell", "SELL below", -abs(H["rate"](TP["sell_below"])), "input", PCT, note="House rating policy")
    row("rating", "Rating", f'=IF({R["ups_t"]}>{R["buy"]},"BUY",IF({R["ups_t"]}<{R["sell"]},"SELL","HOLD"))', fmt="@", bold=True)
    r += 1

    c = P.get("contingent") or {}
    if c.get("karnataka_tax_cr"):
        sec("Named risk, not in the value")
        row("ktax", "Karnataka mineral tax claim", c["karnataka_tax_cr"], "input", note="A disputed claim, not a provision. Shown before any tax relief")
        row("ktps", "Claim per share (INR)", f"={R['ktax']}/{R['sh']}", fmt=INR1)
        r += 1

    sec("Checks")
    row("end", "Last year of mining", f'=MAX({year1 + n - 1},SUMPRODUCT(MAX(({rng("D")}>0.001)*{rng("T")})))', fmt="0")
    ok = lambda cond: f'=IF({cond},"OK","FAIL")'
    row("c1", "All the ore is mined, and no more", ok(f'ABS({R["mined"]}+SUM({rng("D")})-{R["reserve"]})<0.001'), fmt="@", note=f"Table holds {TAIL} years after {end}")
    row("c2", "All capital is written off", ok(f'ABS({R["pool"]}+SUM({rng("J")})-SUM({rng("L")}))<0.01'), fmt="@")
    row("c3", "All working capital is recovered", ok(f'ABS({R["nwc"]}+SUM({rng("O")}))<0.01'), fmt="@")
    r += 1
    assert r <= t0 - 2, (r, t0)

    N_.section(t0 - 2, f"Remaining mine life, year by year (INR cr; tonnes in MT; ore left and assets are at the start of the year)")
    ws.row_breaks.append(Break(id=t0 - 3))
    heads = ["Years on", "Ore left", "Mined", f"% of {end}", "Revenue", "Levies", "Op. cost", "EBITDA", "Capex",
             "Assets", "Deprec.", "Tax", "Work. cap.", "WC change", "Cash flow", "Period", "Factor", "PV", "FY"]
    N_.header(t0 - 1, heads, label="Year")
    for i in range(TAIL):
        q, prev = a + i, a + i - 1
        f0 = i == 0
        cells = {
            "B": (i + 1, "0"), "T": (f"={year1 + n - 1}+B{q}", "0"),
            "C": (f"={R['left']}" if f0 else f"=C{prev}-D{prev}", NUM),
            "D": (f"=MIN({R['t0']},C{q})", NUM), "E": (f"=D{q}/{R['t0']}", '0%;(0%);"-"'),
            "F": (f"={R['rev']}*E{q}*(1+{R['pg']})^B{q}", NUM), "G": (f"={R['lev0']}*E{q}*(1+{R['pg']})^B{q}", NUM),
            "H": (f"={R['opex']}*E{q}*(1+{R['ci']})^B{q}", NUM), "I": (f"=F{q}-G{q}-H{q}", NUM),
            "J": (f"={R['capex']}*E{q}*(1+{R['ci']})^B{q}", NUM),
            "K": (f"={R['pool']}" if f0 else f"=K{prev}+J{prev}-L{prev}", NUM),
            "L": (f"=IF(C{q}>0,(K{q}+J{q})*D{q}/C{q},0)", NUM), "M": (f"=(I{q}-L{q})*{R['tax']}", NUM),
            "N": (f"={R['nwc']}/{R['rev']}*F{q}", NUM), "O": (f"=N{q}-{R['nwc'] if f0 else f'N{prev}'}", NUM),
            "P": (f"=I{q}-M{q}-J{q}-O{q}", NUM), "Q": (f"={R['per']}+B{q}", "0.00"),
            "R": (f"=1/(1+{R['wacc']})^Q{q}", "0.000"), "S": (f"=P{q}*R{q}", NUM)}
        first = f'"FY"&RIGHT(T{q},2)'
        N_.put(q, 1, f'=IF(D{q}>0.001,{first},"")' if f0 else f'=IF(D{q}>0.001,{first},IF(D{prev}>0.001,"Year after closure",""))', fmt="@")
        for col, (v, fmt) in cells.items():
            N_.put(q, ord(col) - 64, v, fmt=fmt, bold=col == "P")
    ws.column_dimensions["A"].width = 62
    for k in range(2, 21):
        ws.column_dimensions[COL(k)].width = 14
    ws.freeze_panes = "B5"
    return {k: v for k, v in R.items()}, (a, b)
