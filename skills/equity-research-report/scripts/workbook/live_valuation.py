"""live_valuation.py - turn the financial-model workbook into the client model.

The financial-model skill already writes a live three-statement workbook: history is data,
every forecast cell is a formula off the Drivers sheet. This adds the valuation on top of it,
also as formulas, so nothing a client sees is a pasted number:

  Scenarios    one selector cell; each case's driver paths as inputs; the active path feeds
               the Drivers sheet, so the statements, checks and DCF all switch together
  WACC         CAPM build (Blume or peer-relevered beta), post-tax cost of debt, WACC
  DCF          FCFF = EBIT x (1 - t) + D&A - capex - change in NWC, linked to the statements;
               mid-year discounting, Gordon terminal value, exit-multiple cross-check,
               target price and the mechanical rating
  Sensitivity  WACC x terminal growth, and WACC x exit multiple, each cell a formula

    python live_valuation.py --root reports/<T> --out reports/<T>/<Name>_ERIP_Model.xlsx

Where target_policy.method is "nav" (a finite orebody), a NAV sheet (nav_sheet.py) carries the
mine-life valuation and the target, the DCF sheet becomes a comparison, and Scenarios gains one
cell that moves the ore price through the statements.

Reads data/scenarios_3s.json (from scenario_runs.py), each case's three-statement workbook under
data/three_statement/scenarios/<case>/, data/assumptions.json and the report's target settings.
Then recalculate it (lo_recalc.py) so the file carries values as well as formulas.
"""
from __future__ import annotations

import argparse
import json
import os

import openpyxl
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_sheet
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as COL
from openpyxl.worksheet.datavalidation import DataValidation

BLUE, BLACK, GREEN = "FF0000FF", "FF000000", "FF008000"
PCT, NUM, INR, MULT = '0.0%;(0.0%)', '#,##0.0;(#,##0.0);"-"', '#,##0;(#,##0)', '0.0"x"'
INPUT_FILL = PatternFill("solid", fgColor="FFFFF2CC")
THIN = Side(style="thin", color="FF8EA9DB")


def _rate(v):
    """Percent or fraction in, fraction out (assumptions.json mixes both)."""
    if v is None:
        return None
    if isinstance(v, list):
        return [_rate(x) for x in v]
    v = float(v)
    return v / 100 if abs(v) > 1 else v


class Sheet:
    """Small writer that keeps the input / formula / link colour convention in one place."""

    def __init__(self, ws, proto):
        self.ws, self.p = ws, proto

    def title(self, text, sub):
        self.ws["A1"], self.ws["A2"] = text, sub
        self.ws["A1"].font = Font(**{**_font(self.p["A1"]), })
        self.ws["A2"].font = Font(**_font(self.p["A2"]))

    def header(self, row, labels, first_col=2, label="INR cr unless stated"):
        cells = [(1, label)] + [(first_col + i, t) for i, t in enumerate(labels)]
        last = max(c for c, _ in cells)
        for c in range(1, last + 1):
            cell = self.ws.cell(row, c)
            cell.fill = PatternFill("solid", fgColor=self.p["A4"].fill.fgColor.rgb)
            cell.font = Font(**_font(self.p["A4"]))
        for c, t in cells:
            self.ws.cell(row, c, t).alignment = Alignment(horizontal="left" if c == 1 else "right")

    def section(self, row, text):
        c = self.ws.cell(row, 1, text)
        c.font = Font(**_font(self.p["A5"]))

    def put(self, row, col, value, kind="formula", fmt=NUM, bold=False):
        c = self.ws.cell(row, col, value)
        c.font = Font(name=self.p["A6"].font.name, size=self.p["A6"].font.sz, bold=bold,
                      color={"input": BLUE, "link": GREEN}.get(kind, BLACK))
        c.number_format = fmt
        if kind == "input":
            c.fill = INPUT_FILL
        return c

    def label(self, row, text, indent=0, bold=False, note=None, note_col=None):
        c = self.ws.cell(row, 1, ("    " * indent) + text)
        c.font = Font(name=self.p["A6"].font.name, size=self.p["A6"].font.sz, bold=bold)
        if note and note_col:
            n = self.ws.cell(row, note_col, note)
            n.font = Font(name=self.p["A6"].font.name, size=self.p["A6"].font.sz - 1, italic=True, color="FF595959")


def _font(cell):
    f = cell.font
    return {"name": f.name, "size": f.sz, "bold": f.b, "italic": f.i,
            "color": f.color.rgb if f.color is not None and isinstance(f.color.rgb, str) else None}


def _rows(ws):
    return {str(ws.cell(r, 1).value).strip(): r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value}


def build(root, out):
    S3 = json.load(open(os.path.join(root, "data", "scenarios_3s.json"), encoding="utf-8"))
    A = json.load(open(os.path.join(root, "data", "assumptions.json"), encoding="utf-8"))
    cfg_p = os.path.join(root, "data", "valuation_settings.json")
    cfg = json.load(open(cfg_p, encoding="utf-8")) if os.path.exists(cfg_p) else {}
    nav = (A.get("target_policy") or {}).get("method") == "nav"
    if nav:
        rd = lambda f: json.load(open(os.path.join(root, "data", f), encoding="utf-8"))
        NI, NV = rd("nav_inputs.json"), rd("nav.json")
    cases = list(S3["cases"])
    order = ["base"] + [c for c in ("bull", "bear") if c in cases] + [c for c in cases if c not in ("base", "bull", "bear")]
    ts = lambda c: os.path.join(root, "data", "three_statement", "scenarios", c, "model.xlsx")
    wb = openpyxl.load_workbook(ts("base"))
    other = {c: openpyxl.load_workbook(ts(c)) for c in order if c != "base"}

    D = wb["Drivers"]
    proto = D
    hdr = [D.cell(4, c).value for c in range(1, D.max_column + 1)]
    fc = [c for c in range(2, D.max_column + 1) if str(hdr[c - 1] or "").endswith("E")]
    years = [hdr[c - 1] for c in fc]
    N = len(fc)
    last_hist = fc[0] - 1
    R = {name: _rows(wb[name]) for name in ("Drivers", "Income Statement", "Balance Sheet", "Cash Flow", "Schedules")}

    # ---- which driver rows actually differ between cases ------------------------------------
    varying = []
    for r in range(5, D.max_row + 1):
        if not D.cell(r, 1).value or D.cell(r, fc[0]).value is None:
            continue
        paths = {"base": [D.cell(r, c).value for c in fc]}
        for c, owb in other.items():
            paths[c] = [owb["Drivers"].cell(r, k).value for k in fc]
        if any(paths[c] != paths["base"] for c in paths):
            if any(isinstance(v, str) for p in paths.values() for v in p):
                raise SystemExit(f"Drivers row {r} differs between cases but holds formulas; cannot switch it")
            varying.append((r, str(D.cell(r, 1).value).strip(), paths))

    sc_meta = (A.get("scenarios") or {})
    tg = {c: _rate(sc_meta.get(c, {}).get("terminal_growth", A["terminal_growth"])) for c in order}

    # ---- Scenarios sheet ---------------------------------------------------------------------
    ws = wb.create_sheet("Scenarios", index=wb.sheetnames.index("Drivers"))
    Sc = Sheet(ws, proto)
    Sc.title(f"{D['A1'].value.split(' - ')[0]} - Scenarios",
             "Change the yellow cell: every switched driver, the statements, the checks and the DCF follow")
    ws["A4"] = "Active scenario  (" + ", ".join(f"{i + 1} {c.title()}" for i, c in enumerate(order)) + ")"
    ws["A4"].font = Font(name=proto["A6"].font.name, size=proto["A6"].font.sz, bold=True)
    Sc.put(4, 2, 1, "input", "0")
    dv = DataValidation(type="whole", operator="between", formula1="1", formula2=str(len(order)), allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("B4")
    Sc.put(5, 2, "=CHOOSE($B$4," + ",".join(f'"{c.title()}"' for c in order) + ")", fmt="@", bold=True)
    Sc.label(5, "Active case")
    SEL = "Scenarios!$B$4"
    if nav:
        Sc.label(6, f"Ore price change, {years[1]} onwards (0% = approved case)", bold=True)
        Sc.put(6, 2, 0, "input", PCT)

    row = 7
    Sc.header(row, years)
    row += 1
    blocks = {}
    for c in order:
        why = (sc_meta.get(c) or {}).get("_why", "")
        Sc.section(row, f"{c.title()} case inputs")
        row += 1
        blocks[c] = {}
        for r, lab, paths in varying:
            memo = nav and lab == "Depreciation (% sales)"    # the statements charge % of opening net block
            Sc.label(row, lab + ("  [memo: statements use % of net fixed assets]" if memo else ""), indent=1)
            fmt = D.cell(r, fc[0]).number_format
            for i, v in enumerate(paths[c]):
                Sc.put(row, 2 + i, v, "formula" if memo else "input", fmt)
            blocks[c][r] = row
            row += 1
        Sc.label(row, "Terminal growth", indent=1)
        Sc.put(row, 2, tg[c], "input", PCT)
        blocks[c]["tg"] = row
        row += 1
        if nav:
            Sc.label(row, "Ore reserve (MT)", indent=1)
            Sc.put(row, 2, NI["cases"][c]["reserve_mt"], "input", "#,##0")
            blocks[c]["reserve"] = row
            row += 1
            # Fixed, not inputs: the revenue and margin paths above were built from these two rows, so
            # changing them here alone would move the levies and nothing else.
            for key, lab, fmt in (("prod", "Tonnes produced (MT)  [behind the paths above; fixed]", "0.0"),
                                  ("px", "Ore price (INR per tonne)  [behind the paths above; fixed]", "#,##0")):
                Sc.label(row, lab, indent=1)
                for i, v in enumerate(NI["cases"][c][key][-N:]):
                    Sc.put(row, 2 + i, v, "formula", fmt)
                blocks[c][key] = row
                row += 1
        if why:
            ws.cell(row, 1, why[:400]).font = Font(size=8, italic=True, color="FF595959")
            ws.cell(row, 1).alignment = Alignment(wrap_text=False)
            row += 1
        row += 1

    Sc.section(row, "Active path  (feeds the Drivers sheet)")
    row += 1
    active, NF = {}, {}
    pick = lambda key, col: f"CHOOSE({SEL}," + ",".join(f"{col}{blocks[c][key]}" for c in order) + ")"
    if nav:
        # The price cell scales revenue and levies and leaves tonnes, operating cost, capex and
        # depreciation in rupees where they were, exactly as a rebuilt price case does.
        lab_of = {lab: r for r, lab, _ in varying}
        need = {"Revenue growth", "EBITDA margin", "Capex (% sales)"}
        if not need <= set(lab_of):
            raise SystemExit(f"the price cell needs these drivers to switch by case: {sorted(need - set(lab_of))}")
        pth = {lab: p for _, lab, p in varying}
        if "Gross margin" in pth and pth["Gross margin"] != pth["EBITDA margin"]:
            raise SystemExit("the price cell assumes gross margin equals EBITDA margin")
        Sc.label(row, "Ore reserve (MT)", indent=1)
        Sc.put(row, 2, "=" + pick("reserve", "B"), fmt="#,##0")
        NF["reserve"] = f"$B${row}"
        for k, (key, lab, fmt) in enumerate((("prod", "Tonnes produced (MT)", "0.0"), ("mult", "Price multiplier", "0.000"),
                                             ("price", "Ore price after the price change (INR per tonne)", "#,##0"),
                                             ("rev0", "Revenue before the price change", NUM),
                                             ("lsh", "Levies as a share of that revenue", PCT))):
            NF[key] = row + 1 + k
            Sc.label(row + 1 + k, lab, indent=1)
            for i in range(N):
                col, pc = COL(2 + i), COL(1 + i)
                prev = f"'Income Statement'!{COL(last_hist)}{R['Income Statement']['Revenue']}" if i == 0 else f"{pc}{row + 1 + k}"
                f = {"prod": lambda: "=" + pick("prod", col), "mult": lambda: "=1" if i == 0 else "=1+$B$6",
                     "price": lambda: f"={pick('px', col)}*{col}{NF['mult']}",
                     "rev0": lambda: f"={prev}*(1+{pick(lab_of['Revenue growth'], col)})",
                     "lsh": lambda: f"={nav_sheet.LEVY}*{col}{NF['prod']}*{pick('px', col)}/10/{col}{NF['rev0']}"}[key]()
                Sc.put(row + 1 + k, 2 + i, f, fmt=fmt)
        row += 6

    def switched(r, lab, i):
        col = COL(2 + i)
        raw = pick(r, col)
        if not nav:
            return "=" + raw
        m = f"{col}{NF['mult']}"
        if lab == "Revenue growth":
            return "=" + raw if i == 0 else f"=(1+{raw})*{m}/{COL(1 + i)}{NF['mult']}-1"
        if lab in ("EBITDA margin", "Gross margin"):
            return f"=1-{col}{NF['lsh']}-(1-{col}{NF['lsh']}-{raw})/{m}"
        if lab in ("Capex (% sales)", "Depreciation (% sales)"):
            return f"={raw}/{m}"
        raise SystemExit(f"no rule for how the ore price moves the driver '{lab}'")

    for r, lab, _ in varying:
        Sc.label(row, lab, indent=1)
        fmt = D.cell(r, fc[0]).number_format
        for i in range(N):
            Sc.put(row, 2 + i, switched(r, lab, i), fmt=fmt)
        active[r] = row
        row += 1
    Sc.label(row, "Terminal growth", indent=1)
    Sc.put(row, 2, "=CHOOSE(" + SEL + "," + ",".join(f"B{blocks[c]['tg']}" for c in order) + ")", fmt=PCT)
    TG = f"Scenarios!$B${row}"
    row += 2

    # Recorded per-case values: the only numbers on this sheet that are outputs. Each was
    # produced by recalculating this workbook (and the Python model) with the selector at that case.
    # No probability weights: they were never evidenced, so the cases are shown as a range.
    Sc.section(row, "Scenario values  (INR per share; recorded with the selector at each case; a range, not weighted)")
    row += 1
    VF = '#,##0.00' if nav else INR
    Sc.header(row, ["Value", "Target"] + (["DCF"] if nav else []), label="Case")
    row += 1
    first = row
    for c in order:
        Sc.label(row, c.title(), indent=1)
        if nav:
            Sc.put(row, 2, NV["cases"][c]["value_per_share"], "input", VF)
            Sc.put(row, 3, NV["cases"][c]["target"], "input", INR)
            Sc.put(row, 4, S3["cases"][c]["intrinsic_value_per_share"], "input", INR)
        else:
            Sc.put(row, 2, S3["cases"][c]["intrinsic_value_per_share"], "input", INR)
            Sc.put(row, 3, S3["cases"][c].get("target"), "input", INR)
        row += 1
    RANGE_ROWS = (first, row - 1)
    row += 1
    Sc.label(row, f"Live value, active case ({'NAV' if nav else 'DCF'} sheet)")
    live_ref_row = row
    row += 1
    Sc.label(row, "Recorded value, active case")
    Sc.put(row, 2, f"=INDEX(B{first}:B{first + len(order) - 1},{SEL})", fmt=VF)
    row += 1
    Sc.label(row, "Difference (must be 0" + (" on the approved inputs)" if nav else ")"), bold=True)
    Sc.put(row, 2, f"=ROUND(B{live_ref_row}-B{row - 1},2)" if nav else f"=ROUND(B{live_ref_row},0)-B{row - 1}", fmt=VF, bold=True)
    ws.column_dimensions["A"].width = 66 if nav else 52
    for i in range(N):
        ws.column_dimensions[COL(2 + i)].width = 11
    ws.freeze_panes = "B8"

    # The Drivers rows that switch become links to the active path.
    for r, _, _ in varying:
        for i, c in enumerate(fc):
            cell = D.cell(r, c)
            cell.value = f"=Scenarios!{COL(2 + i)}{active[r]}"
            cell.font = Font(name=cell.font.name, size=cell.font.sz, color=GREEN)
            cell.fill = PatternFill()

    # ---- WACC ----------------------------------------------------------------------------------
    ws = wb.create_sheet("WACC")
    W = Sheet(ws, proto)
    W.title(f"{D['A1'].value.split(' - ')[0]} - Cost of capital", "CAPM cost of equity, post-tax cost of debt, target weights")
    W.header(4, ["Value", "Basis"], label="")
    tax = _rate(A["tax_rate"])
    lines = [("Risk-free rate", _rate(A["rf"]), "input", PCT, "10-year G-sec yield (assumptions.json)"),
             ("Equity risk premium", _rate(A["erp"]), "input", PCT, "assumptions.json"),
             ("Raw beta", float(A["beta"]), "input", "0.00", "assumptions.json")]
    r = 6
    W.section(5, "Cost of equity")
    for lab, v, k, f, note in lines:
        W.label(r, lab, 1, note=note, note_col=3)
        W.put(r, 2, v, k, f)
        r += 1
    rf_r, erp_r, braw_r = 6, 7, 8
    beta_ref = f"B{braw_r}"
    if A.get("peer_betas"):
        W.section(r, "Peer betas (Hamada unlever, median, relever at target D/E)")
        r += 1
        p0 = r
        for p in A["peer_betas"]:
            W.label(r, f"{p.get('name', 'peer')}  beta / D/E / unlevered", 1)
            W.put(r, 2, float(p["beta"]), "input", "0.00")
            W.put(r, 3, float(p["debt_equity"]), "input", "0.00")
            W.put(r, 4, f"=B{r}/(1+(1-B{{TAX}})*C{r})", fmt="0.00")
            r += 1
        unlev = f"MEDIAN(D{p0}:D{r - 1})"
        W.label(r, "Relevered beta at target D/E", 1)
        W.put(r, 2, f"={unlev}*(1+(1-B{{TAX}})*B{{WD}}/(1-B{{WD}}))", fmt="0.00")
        beta_ref = f"B{r}"
        r += 1
    if A.get("blume_adjust"):
        W.label(r, "Blume-adjusted beta (0.67 x beta + 0.33)", 1)
        W.put(r, 2, f"=0.67*{beta_ref}+0.33", fmt="0.00")
        beta_ref = f"B{r}"
        r += 1
    W.label(r, "Cost of equity (CAPM)", bold=True)
    W.put(r, 2, f"=B{rf_r}+{beta_ref}*B{erp_r}", fmt=PCT, bold=True)
    ke_r = r
    r += 2
    W.section(r, "Cost of debt and weights")
    r += 1
    W.label(r, "Pre-tax cost of debt", 1, note="assumptions.json", note_col=3)
    W.put(r, 2, _rate(A.get("cost_of_debt", float(A["rf"]) + 1.5)), "input", PCT)
    kd_r = r
    r += 1
    tax_active = next((active[rr] for rr, lab, _ in varying if lab == "Effective tax rate"), None)
    if tax_active:
        # a scenario that moves tax moves the debt tax shield too, as model.py does
        W.label(r, "Tax rate (active scenario, first forecast year)", 1, note="Scenarios sheet", note_col=3)
        W.put(r, 2, f"=Scenarios!B{tax_active}", "link", PCT)
    else:
        W.label(r, "Tax rate", 1, note="assumptions.json", note_col=3)
        W.put(r, 2, tax, "input", PCT)
    tax_r = r
    r += 1
    W.label(r, "Post-tax cost of debt", 1)
    W.put(r, 2, f"=B{kd_r}*(1-B{tax_r})", fmt=PCT)
    kdt_r = r
    r += 1
    W.label(r, "Target debt weight", 1, note="assumptions.json", note_col=3)
    W.put(r, 2, _rate(A.get("target_debt_weight", 0)), "input", PCT)
    wd_r = r
    r += 2
    W.label(r, "WACC", bold=True)
    W.put(r, 2, f"=B{ke_r}*(1-B{wd_r})+B{kdt_r}*B{wd_r}", fmt='0.00%', bold=True)
    WACC = f"WACC!$B${r}"
    r += 1
    W.label(r, "Terminal growth (active scenario)", 1)
    W.put(r, 2, f"={TG}", "link", PCT)
    r += 1
    W.label(r, "Terminal growth below WACC", 1)
    W.put(r, 2, f'=IF(B{r - 1}<{WACC},"OK","FAIL")', fmt="@").alignment = Alignment(horizontal="right")
    for row_ in ws.iter_rows(min_row=1, max_row=r):
        for c in row_:
            if isinstance(c.value, str) and "{TAX}" in c.value:
                c.value = c.value.replace("{TAX}", str(tax_r)).replace("{WD}", str(wd_r))
            if isinstance(c.value, str) and "{WD}" in c.value:
                c.value = c.value.replace("{WD}", str(wd_r))
    ws.column_dimensions["A"].width = 46
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 44

    # ---- DCF -----------------------------------------------------------------------------------
    ws = wb.create_sheet("DCF")
    F = Sheet(ws, proto)
    F.title(f"{D['A1'].value.split(' - ')[0]} - DCF",
            "Comparison only: a perpetuity assumes the ore never runs out. The target comes from the NAV sheet" if nav else
            "FCFF from the linked statements; stub-period discounting from the balance-sheet date; exit-multiple target")
    F.header(4, years)
    IS, SCH, DRV = R["Income Statement"], R["Schedules"], R["Drivers"]

    def link(sheet, rr, i):
        return f"='{sheet}'!{COL(fc[i])}{rr}"

    F.section(5, "Free cash flow to the firm")
    spec = [("Revenue", lambda i: link("Income Statement", IS["Revenue"], i), "link", NUM, False),
            ("EBITDA", lambda i: link("Income Statement", IS["EBITDA"], i), "link", NUM, False),
            ("EBIT", lambda i: link("Income Statement", IS["EBIT"], i), "link", NUM, False),
            ("Tax rate", lambda i: link("Drivers", DRV["Effective tax rate"], i), "link", PCT, False),
            ("NOPAT  (EBIT x (1 - tax rate))", lambda i: f"={COL(2 + i)}8*(1-{COL(2 + i)}9)", "formula", NUM, False),
            ("Add: depreciation and amortisation", lambda i: link("Income Statement", IS["Depreciation and amortisation"], i), "link", NUM, False),
            ("Less: capital expenditure", lambda i: f"=-'Schedules'!{COL(fc[i])}{SCH['Capital expenditure']}", "link", NUM, False),
            ("Less: increase in net operating assets", lambda i: f"=-'Schedules'!{COL(fc[i])}{SCH['Change in net operating assets']}", "link", NUM, False),
            ("Free cash flow to the firm", lambda i: f"={COL(2 + i)}10+{COL(2 + i)}11+{COL(2 + i)}12+{COL(2 + i)}13", "formula", NUM, True)]
    for k, (lab, fn, kind, fmt, bold) in enumerate(spec):
        rr = 6 + k
        F.label(rr, lab, indent=0 if bold or k < 3 else 1, bold=bold)
        for i in range(N):
            F.put(rr, 2 + i, fn(i), kind, fmt, bold)
    FCFF_R = 14
    LASTC, FIRSTC = COL(1 + N), "B"
    from datetime import date as _date
    _dt = lambda k: _date.fromisoformat(str(A[k])) if A.get(k) else None
    bal_d, fy1_d, val_d = _dt("balance_date"), _dt("first_fy_end"), _dt("valuation_date")
    mid = bool(A.get("mid_year_convention", False))
    DATE = "dd-mmm-yy"   # 11-wide column: dd-mmm-yyyy printed as ### (TRENT, 2026-10-15)

    F.section(16, "Timing and discounting")
    F.label(17, "Balance-sheet date (date of the net debt)", 1, note="Cash flows before it are inside net debt", note_col=3)
    F.label(18, "First forecast year ends", 1)
    F.label(19, "Valuation date (cover)", 1)
    F.label(20, "Share of the first year counted (stub)", 1)
    if bal_d and fy1_d:
        F.put(17, 2, bal_d, "input", DATE)
        F.put(18, 2, fy1_d, "input", DATE)
        F.put(19, 2, val_d or bal_d, "input", DATE)
        F.put(20, 2, "=MIN(1,MAX(0,(B18-B17)/365.25))", fmt="0.000")
    else:
        F.put(20, 2, 1, "input", "0.000")
    F.label(21, "Share of year counted", 1)
    F.label(22, "Discount period (years from balance-sheet date, " + ("mid-year)" if mid else "year-end)"), 1)
    F.label(23, "Discount factor", 1)
    F.label(24, "Present value of FCFF", 1)
    for i in range(N):
        c = COL(2 + i)
        if i == 0:
            F.put(21, 2, "=$B$20", fmt="0.000")
            F.put(22, 2, "=$B$20*0.5" if mid else "=$B$20", fmt="0.00")
        else:
            F.put(21, 2 + i, 1, "input", "0.000")
            F.put(22, 2 + i, ("=$B$20+0.5" if mid else "=$B$20+1") if i == 1 else f"={COL(1 + i)}22+1", fmt="0.00")
        F.put(23, 2 + i, f"=1/(1+{WACC})^{c}22", fmt="0.000")
        F.put(24, 2 + i, f"={c}14*{c}21*{c}23", fmt=NUM)

    ronic = _rate(A.get("terminal_ronic")) if A.get("terminal_ronic") else None
    KE = f"WACC!$B${ke_r}"
    TP = dict(A.get("target_policy") or {})
    if not TP:     # older reports: the exit-multiple target from valuation_settings.json
        TP = {"method": "exit_multiple", "exit_multiple": cfg.get("target_exit_multiple", 10)}
    TP.setdefault("horizon_months", 0 if "target_policy" not in A else 12)
    TP.setdefault("round", cfg.get("target_round", 5))
    TP.setdefault("buy_above", cfg.get("buy_above", 15))
    TP.setdefault("sell_below", cfg.get("sell_below", 10))
    DPS_REF = (f"=IFERROR('Schedules'!{COL(fc[0])}{SCH['Dividends declared']}/'Schedules'!{COL(fc[0])}"
               f"{SCH['Shares outstanding']},0)")
    nd = float(A.get("net_debt", 0))
    sh_ref = f"='Schedules'!{COL(last_hist)}{SCH['Shares outstanding']}"
    if ronic:
        tv_lab = "Terminal value  (NOPAT N x (1 + g) x (1 - g / RONIC) / (WACC - g))"
        tv_f = f"={LASTC}10*(1+{{g}})*(1-{{g}}/{{ronic}})/({{wacc}}-{{g}})"
    else:
        tv_lab = "Terminal value  (FCFF N x (1 + g) / (WACC - g))"
        tv_f = f"={LASTC}14*(1+{{g}})/({{wacc}}-{{g}})"
    spec2 = [
        ("sec", "Valuation: perpetuity", None, None, None),
        ("wacc", "WACC", f"={WACC}", "link", "0.00%"),
        ("g", "Terminal growth (active scenario)", f"={TG}", "link", PCT),
    ]
    if ronic:
        spec2 += [("ronic", "Return on new invested capital in perpetuity (RONIC)", ronic, "input", PCT),
                  ("reinv", "Terminal reinvestment rate  (g / RONIC, share of NOPAT)", "={g}/{ronic}", "formula", PCT)]
    spec2 += [
        ("sum_pv", "Sum of PV of FCFF", f"=SUM({FIRSTC}24:{LASTC}24)", "formula", NUM),
        ("tv", tv_lab, tv_f, "formula", NUM),
        ("pv_tv", "PV of terminal value  (at the final cash flow's period)", f"={{tv}}/(1+{{wacc}})^{LASTC}22", "formula", NUM),
        ("ev", "*Enterprise value", "={sum_pv}+{pv_tv}", "formula", NUM),
        ("tv_pct", "Terminal value as % of EV", "={pv_tv}/{ev}", "formula", PCT),
        ("nd", "Net debt at the balance-sheet date  (negative = net cash)", nd, "input", NUM),
        ("lease", "Lease liabilities (Ind AS 116, debt-like)", float(A.get("lease_liabilities") or 0), "input", NUM),
        ("nci", "Minority interest (book value)", float(A.get("minority_interest") or 0), "input", NUM),
        ("nonop", "Non-operating assets", float(A.get("non_operating_assets") or 0), "input", NUM),
        ("eq_bal", "Equity value at the balance-sheet date", "={ev}-{nd}-{lease}-{nci}+{nonop}", "formula", NUM),
        ("ke", "Cost of equity", f"={KE}", "link", PCT),
        ("roll", "Roll-forward to the valuation date  ((1 + ke) ^ years)",
         "=(1+{ke})^((B19-B17)/365.25)" if (bal_d and val_d) else 1,
         "formula" if (bal_d and val_d) else "input", "0.0000"),
        ("eq", "*Equity value at the valuation date", "={eq_bal}*{roll}", "formula", NUM),
        ("sh", "Shares outstanding (Cr)", sh_ref, "link", "0.00"),
        ("vps", "*Value per share, perpetuity (INR)", "={eq}/{sh}", "formula", INR),
        ("cmp", "Current market price (INR)", float(A.get("current_price") or 0), "input", "#,##0.00"),
        ("ups", "Upside / (downside)", "={vps}/{cmp}-1", "formula", PCT),
        (None, None, None, None, None),
        ("sec", f"Target price ({int(TP['horizon_months'])}-month forward)", None, None, None),
        ("tmeth", "Target method  (Perpetuity DCF or Exit multiple)",
         "Exit multiple" if TP["method"] == "exit_multiple" else "Perpetuity DCF", "input", "@"),
        ("hor", "Horizon (months)", float(TP["horizon_months"]), "input", "0"),
        ("base_t", "Value per share today, on the target method", '=IF({tmeth}="Exit multiple",{vps_x},{vps})', "formula", INR),
        ("dps", "Dividend per share, next 12 months (first forecast year)", DPS_REF, "link", "0.00"),
        ("fwd", "Forward value  (value x (1 + ke)^(h/12) - DPS x h/12)", "={base_t}*(1+{ke})^({hor}/12)-{dps}*{hor}/12", "formula", INR),
        ("rnd", "Rounding step (INR)", float(TP["round"]), "input", "0"),
        ("tgt", "*Target price (INR)", "=ROUND({fwd}/{rnd},0)*{rnd}", "formula", INR),
        ("ups_t", "Upside / (downside) to target", "={tgt}/{cmp}-1", "formula", PCT),
        ("buy", "BUY above", _rate(TP["buy_above"]), "input", PCT),
        ("sell", "SELL below", -abs(_rate(TP["sell_below"])), "input", PCT),
        ("rating", "*Rating", '=IF({ups_t}>{buy},"BUY",IF({ups_t}<{sell},"SELL","HOLD"))', "formula", "@"),
        (None, None, None, None, None),
        ("sec", "Exit-multiple cross-check (not the target unless chosen above)", None, None, None),
        ("ebitda_n", "Terminal-year EBITDA", f"={LASTC}7", "formula", NUM),
        ("impl", "Exit EV/EBITDA implied by the perpetuity TV", "={tv}/{ebitda_n}", "formula", MULT),
        ("mult", "Exit multiple", float(TP.get("exit_multiple") or 10), "input", MULT),
        ("tv_x", "Terminal value at exit multiple", "={mult}*{ebitda_n}", "formula", NUM),
        ("pv_x", "PV of exit terminal value", f"={{tv_x}}/(1+{{wacc}})^{LASTC}22", "formula", NUM),
        ("vps_x", "*Value per share at exit multiple (INR)", "=({sum_pv}+{pv_x}-{nd}-{lease}-{nci}+{nonop})*{roll}/{sh}", "formula", INR),
        ("alt", "Alternative exit multiple", float(A.get("exit_multiple") or 14), "input", MULT),
        ("vps_alt", "Value per share at alternative exit (INR)",
         f"=({{sum_pv}}+{{alt}}*{{ebitda_n}}/(1+{{wacc}})^{LASTC}22-{{nd}}-{{lease}}-{{nci}}+{{nonop}})*{{roll}}/{{sh}}", "formula", INR),
    ]
    if nav:       # the target block lives on the NAV sheet; no exit multiple was approved for a finite mine
        cut = next(i for i, x in enumerate(spec2) if x[0] == "ups") + 1
        spec2 = spec2[:cut] + [(None, None, None, None, None), ("sec", "What that terminal value implies", None, None, None)] + \
            [x for x in spec2 if x[0] in ("ebitda_n", "impl")]
    notes = {"nd": "assumptions.json net_debt, as at the balance-sheet date",
             "lease": "assumptions.json lease_liabilities (annual report)",
             "nci": "assumptions.json minority_interest (annual report)",
             "nonop": "Treasury investments and stakes not in FCFF",
             "cmp": cfg.get("price_note", "Price at the cover date"),
             "tmeth": "assumptions.json target_policy",
             "dps": "Schedules: dividends declared / shares, first forecast year",
             "ronic": "assumptions.json terminal_ronic",
             "buy": "House rating policy", "sell": "House rating policy",
             "alt": "Cross-check (assumptions.json exit_multiple)"}
    REF, r = {}, 26
    for key, lab, v, kind, fmt in spec2:          # assign rows first so formulas can refer forward
        if lab is not None and key != "sec":
            REF[key] = f"$B${r}"
        r += 1
    r = 26
    for key, lab, v, kind, fmt in spec2:
        if lab is None:
            r += 1
            continue
        if key == "sec":
            F.section(r, lab)
        else:
            bold = lab.startswith("*")
            F.label(r, lab.lstrip("*"), indent=0 if bold else 1, bold=bold, note=notes.get(key), note_col=3)
            F.put(r, 2, v.format(**REF) if isinstance(v, str) else v, kind, fmt, bold=bold)
        r += 1

    def row_of(k):
        return int(REF[k].split("$")[-1])

    LOC = {k: "DCF!" + v.replace("$", "") for k, v in REF.items()}
    if nav:
        _dcf_ws = ws
        name = D["A1"].value.split(" - ")[0]
        NREF, TAIL_ROWS = nav_sheet.write(
            wb, Sheet(wb.create_sheet("NAV"), proto), NF, NI, int(NI["first_fy"]), name, REF, KE, WACC, TP, DPS_REF, SEL, fc, R,
            {"n": N, "first": f"FY{int(NI['first_fy']) % 100:02d}", "inr": INR, "rate": _rate})
        LOC.update({"nav_" + k: "NAV!" + v.replace("$", "") for k, v in NREF.items()})
        LOC.update({k: "NAV!" + NREF[k].replace("$", "") for k in ("tmeth", "hor", "tgt", "ups_t", "rating")})
        ws = _dcf_ws
    ws.column_dimensions["A"].width = 66 if nav else 58
    for i in range(N):
        ws.column_dimensions[COL(2 + i)].width = 11
    ws.freeze_panes = "B5"
    VPS = LOC["nav_vps" if nav else "vps"]
    wb["Scenarios"].cell(live_ref_row, 2, f"={VPS}")
    wb["Scenarios"].cell(live_ref_row, 2).number_format = VF
    wb["Scenarios"].cell(live_ref_row, 2).font = Font(color=GREEN)

    # ---- Sensitivity ---------------------------------------------------------------------------
    ws = wb.create_sheet("Sensitivity")
    T = Sheet(ws, proto)
    T.title(f"{D['A1'].value.split(' - ')[0]} - Sensitivity",
            "Value per share (INR); the WACC tables are live, the tests in the middle are recorded" if nav else
            "Value per share (INR); every cell recomputes the DCF from the FCFF row")
    X = {k: "DCF!" + v for k, v in REF.items()}
    pv = (f"SUMPRODUCT(DCF!${FIRSTC}$14:${LASTC}$14,DCF!${FIRSTC}$21:${LASTC}$21,"
          f"1/(1+{{w}})^DCF!${FIRSTC}$22:${LASTC}$22)")
    T.label(4, "Step (WACC and growth)", bold=True)
    T.put(4, 2, 0.005, "input", PCT)
    if not nav:
        T.label(5, "Step (exit multiple)", bold=True)
        T.put(5, 2, 2, "input", MULT)

    def grid(top, title, col_lab, col_val, cell_f):
        T.section(top, title)
        T.put(top + 1, 1, "WACC  ↓  /  " + col_lab + "  →", fmt="@", bold=True)
        for j in range(5):
            T.put(top + 1, 2 + j, col_val(j - 2), fmt=PCT if "growth" in col_lab else MULT, bold=True)
        for i in range(5):
            rr = top + 2 + i
            T.put(rr, 1, f"={X['wacc']}+({i - 2})*$B$4", fmt="0.00%", bold=True)
            for j in range(5):
                w, x = f"$A{rr}", f"{COL(2 + j)}${top + 1}"
                T.put(rr, 2 + j, cell_f(w, x), fmt=INR, bold=(i == 2 and j == 2))
        return top + 8

    tail = f"-{X['nd']}-{X['lease']}-{X['nci']}+{X['nonop']})*{X['roll']}/{X['sh']}"
    if ronic:
        tv_cell = lambda w, g: f"DCF!${LASTC}$10*(1+{g})*(1-{g}/{X['ronic']})/({w}-{g})"
    else:
        tv_cell = lambda w, g: f"DCF!${LASTC}$14*(1+{g})/({w}-{g})"
    top = 7
    if nav:
        X.update({k: "NAV!" + v for k, v in NREF.items()})
        a_, b_ = TAIL_ROWS
        T.section(top, "WACC and the mine-life value (live, active case)")
        for j, h in enumerate(("Value today", "Change", "Target")):
            T.put(top + 1, 2 + j, h, fmt="@", bold=True).alignment = Alignment(horizontal="right")
        T.put(top + 1, 1, "WACC", fmt="@", bold=True)
        for i in range(5):
            rr = top + 2 + i
            T.put(rr, 1, f"={X['wacc']}+({i - 2})*$B$4", fmt="0.00%", bold=True)
            T.put(rr, 2, f"=({pv.format(w=f'$A{rr}')}+SUMPRODUCT(NAV!$P${a_}:$P${b_},1/(1+$A{rr})^NAV!$Q${a_}:$Q${b_})"
                         f"+{X['eq']}-{X['ev']})*{X['roll']}/{X['sh']}", fmt=VF, bold=i == 2)
            T.put(rr, 3, f"=B{rr}-{X['vps']}", fmt='+0.0;-0.0;0.0')
            T.put(rr, 4, f"=ROUND((B{rr}*(1+{X['ke']})^({X['hor']}/12)-{X['dps']}*{X['hor']}/12)/{X['rnd']},0)*{X['rnd']}", fmt=INR)
        top += 8
        T.section(top, "Tests on the base case (recorded from nav.py, not live)")
        for j, h in enumerate(("Value today", "Change", "Ore ends")):
            T.put(top + 1, 2 + j, h, fmt="@", bold=True).alignment = Alignment(horizontal="right")
        top += 2
        for x in NV["flexes"].values():
            T.label(top, x["label"], 1)
            T.put(top, 2, x["value_per_share"], fmt=VF)
            T.put(top, 3, x["change"], fmt='+0.0;-0.0;0.0')
            T.put(top, 4, f"FY{x['last_year'] % 100:02d}", fmt="@").alignment = Alignment(horizontal="right")
            top += 1
        top += 1
        X = {k: "DCF!" + v for k, v in REF.items()}
    nxt = grid(top, "WACC x terminal growth (perpetuity value per share" + ("; comparison only)" if nav else ")"), "terminal growth",
               lambda k: f"={X['g']}+({k})*$B$4",
               lambda w, g: (f"=IF({g}>={w},NA(),({pv.format(w=w)}+{tv_cell(w, g)}"
                             f"/(1+{w})^DCF!${LASTC}$22{tail})"))
    if not nav:
        grid(nxt, "WACC x exit multiple (value per share at exit)", "exit EV/EBITDA",
             lambda k: f"={X['mult']}+({k})*$B$5",
             lambda w, m: f"=({pv.format(w=w)}+{m}*{X['ebitda_n']}/(1+{w})^DCF!${LASTC}$22{tail}")
    ws.column_dimensions["A"].width = 52 if nav else 30
    for j in range(5):
        ws.column_dimensions[COL(2 + j)].width = 12

    # ---- Stress (recorded): each case is a full three-statement rebuild, so it cannot be a formula
    st_p = os.path.join(root, "data", "stress.json")
    if os.path.exists(st_p):
        ST = json.load(open(st_p, encoding="utf-8"))
        ws = wb.create_sheet("Stress")
        X_ = Sheet(ws, proto)
        X_.title(f"{D['A1'].value.split(' - ')[0]} - Stress tests (recorded)",
                 f"Recorded from stress_test.py on {ST['run_at'][:10]}: each case rebuilds the three-statement model. "
                 "Not live formulas; re-run the script after changing assumptions.")
        X_.header(4, ["INR/share", "Peak ND/EBITDA", "Year", "Min cover", "Revolver peak", "Breaches"], label="Stress")
        r = 5
        for c in [dict(ST["base"], name="Base case")] + ST["cases"]:
            X_.label(r, c["name"], 1)
            for j, (v, f) in enumerate([(c["value_per_share"], INR), (c["peak_nd_ebitda"], '0.00"x"'),
                                        (c["peak_nd_ebitda_year"], "@"), (c["min_interest_cover"], '0.0"x"'),
                                        (c["peak_revolver"], NUM), ("; ".join(c.get("breaches") or []) or "none", "@")]):
                X_.put(r, 2 + j, v, "formula", f)
            r += 1
        r += 1
        X_.section(r, "Reference levels (not disclosed covenants)")
        r += 1
        for k, t in ST["thresholds"].items():
            X_.label(r, f"{k.replace('_', ' ')}: {t['value']} ({t.get('kind', '')})", 1)
            ws.cell(r, 3, t.get("source", "")[:250]).font = Font(size=8, italic=True, color="FF595959")
            r += 1
        g = ST.get("grid")
        if g:
            r += 1
            X_.section(r, f"Two drivers at once: value per share (rows {g['y']['label']}, columns {g['x']['label']})")
            r += 1
            for j, x in enumerate(g["x"]["steps"]):
                X_.put(r, 2 + j, g["x"]["labels"][j] if g["x"].get("labels") else f"{x:+}pp", fmt="@", bold=True)
            r += 1
            for i, y in enumerate(g["y"]["steps"]):
                X_.put(r, 1, g["y"]["labels"][i] if g["y"].get("labels") else f"{y:+}pp", fmt="@", bold=True)
                for j, cell in enumerate(g["cells"][i]):
                    X_.put(r, 2 + j, cell["value"], "formula", INR)
                r += 1
        for rv in ST.get("reverse") or []:
            r += 1
            X_.label(r, f"Reverse stress, {rv['label']}: {rv['result']}", 1)
        ws.column_dimensions["A"].width = 52
        for j in range(6):
            ws.column_dimensions[COL(2 + j)].width = 15
        ws.column_dimensions["G"].width = 60

    # ---- Dashboard: the call on one screen, every cell a link into the model -----------------------
    from openpyxl.chart import BarChart, Reference
    from openpyxl.chart.label import DataLabelList
    ws = wb.create_sheet("Dashboard", 0)
    B = Sheet(ws, proto)
    B.title(f"{D['A1'].value.split(' - ')[0]} - Dashboard",
            "Every figure links into the model: change an input or the scenario switch and this page follows")
    dcf = lambda k: "=" + LOC[k]
    B.header(4, ["Value"], label="The call")
    call = [("Rating", dcf("rating"), "@", True), ("Target price (INR)", dcf("tgt"), INR, True),
            ("Current market price (INR)", dcf("cmp"), "#,##0.00", False),
            ("Upside / (downside) to target", dcf("ups_t"), PCT, True),
            ("Target basis", dcf("tmeth"), "@", False),
            ("Target horizon (months)", dcf("hor"), "0", False),
            ("Active scenario", "=Scenarios!B5", "@", False)]
    for k, (lab, f, fmt, bold) in enumerate(call):
        B.label(5 + k, lab, 1, bold=bold)
        c = B.put(5 + k, 2, f, "link", fmt, bold)
        c.alignment = Alignment(horizontal="right")
    B.header(12, ["Value"], label="Valuation, active scenario")
    val = [("Perpetuity DCF value per share (INR)", dcf("vps"), INR), ("WACC", dcf("wacc"), "0.00%"),
           ("Terminal growth", dcf("g"), PCT), ("Terminal value as % of EV", dcf("tv_pct"), PCT),
           ("Enterprise value (INR Cr)", dcf("ev"), NUM), ("Equity value (INR Cr)", dcf("eq"), NUM)]
    if nav:
        val = [("Mine-life value per share today (INR)", dcf("nav_vps"), VF), ("WACC", dcf("wacc"), "0.00%"),
               ("Ore reserve (MT)", dcf("nav_reserve"), "#,##0"), ("Last year of mining", dcf("nav_end"), "0"),
               ("Enterprise value (INR Cr)", dcf("nav_ev"), NUM), ("Equity value (INR Cr)", dcf("nav_eq"), NUM),
               ("Ore price change being tested", "=Scenarios!B6", PCT)]
    elif "ronic" in REF:
        val.insert(3, ("Return on new capital in perpetuity (RONIC)", dcf("ronic"), PCT))
    for k, (lab, f, fmt) in enumerate(val):
        B.label(13 + k, lab, 1)
        B.put(13 + k, 2, f, "link", fmt)
    top = 13 + len(val) + 1
    B.header(top, ["INR / share"], label="Value per share by method")
    kind_ = "mine-life value" if nav else "perpetuity DCF"
    meth = [(f"{c.title()} case, {kind_}", f"=Scenarios!B{first + i}") for i, c in enumerate(order)]
    if nav:
        meth += [("Base case, perpetuity DCF (comparison)", f"=Scenarios!D{first}"), ("Current market price", dcf("cmp"))]
    else:
        meth += [
             ("DCF at the cross-check exit multiple", dcf("vps_x")),
             ("DCF at the alternative exit multiple", dcf("vps_alt")),
             ("Current market price", dcf("cmp"))]
    for k, (lab, f) in enumerate(meth):
        B.label(top + 1 + k, lab, 1)
        B.put(top + 1 + k, 2, f, "link", INR)
    m0, m1 = top + 1, top + len(meth)
    note_r = m1 + 1
    ws.cell(note_r, 1, "Recorded per case; Scenarios!B4 reproduces each.").font = \
        Font(size=8, italic=True, color="FF595959")

    # financial summary to the right: last actual year and the first two forecast years
    IS_ = R["Income Statement"]
    cols = [last_hist, fc[0], fc[1]]
    for j, c in enumerate(cols):
        h = ws.cell(4, 5 + j, wb["Income Statement"].cell(4, c).value)
        h.fill = PatternFill("solid", fgColor=proto["A4"].fill.fgColor.rgb)
        h.font = Font(**_font(proto["A4"]))
        h.alignment = Alignment(horizontal="right")
    ws.cell(4, 4, "INR Cr").fill = PatternFill("solid", fgColor=proto["A4"].fill.fgColor.rgb)
    ws.cell(4, 4).font = Font(**_font(proto["A4"]))
    fin = [("Revenue", "Revenue", NUM), ("EBITDA", "EBITDA", NUM), ("Profit after tax", "Profit after tax", NUM),
           ("EPS (INR)", "Earnings per share", "0.00")]
    for k, (lab, key, fmt) in enumerate(fin):
        ws.cell(5 + k, 4, lab).font = Font(name=proto["A6"].font.name, size=proto["A6"].font.sz)
        for j, c in enumerate(cols):
            B.put(5 + k, 5 + j, f"='Income Statement'!{COL(c)}{IS_[key]}", "link", fmt)
    ws.cell(9, 4, "EBITDA margin").font = Font(name=proto["A6"].font.name, size=proto["A6"].font.sz)
    for j in range(3):
        B.put(9, 5 + j, f"={COL(5 + j)}6/{COL(5 + j)}5", fmt=PCT)

    ch = BarChart()
    ch.type, ch.style = "bar", 10
    ch.title = "Value per share by method (INR)"
    ch.y_axis.title = None
    ch.x_axis.title = None
    ch.legend = None
    ch.add_data(Reference(ws, min_col=2, min_row=m0, max_row=m1), titles_from_data=False)
    ch.set_categories(Reference(ws, min_col=1, min_row=m0, max_row=m1))
    ch.dataLabels = DataLabelList()
    ch.dataLabels.showVal = True
    for k in ("showSerName", "showCatName", "showLegendKey", "showPercent", "showLeaderLines"):
        setattr(ch.dataLabels, k, False)
    ch.gapWidth = 60
    ch.height, ch.width = 9.5, 16
    ch.y_axis.majorGridlines = None
    ch.x_axis.scaling.orientation = "maxMin"     # first method at the top
    ch.y_axis.delete = False
    ch.x_axis.delete = False
    ws.add_chart(ch, "D12")
    ws.column_dimensions["A"].width = 46
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 3
    ws.column_dimensions["D"].width = 16
    for j in range(3):
        ws.column_dimensions[COL(5 + j)].width = 12
    ws.sheet_view.showGridLines = False

    # ---- print setup and protection, every sheet -------------------------------------------------
    # Protection has no password: it stops an accidental overwrite of a formula, not a determined
    # user (Review > Unprotect Sheet). Blue input cells stay editable.
    for sh in wb.worksheets:
        ps = sh.page_setup
        ps.orientation, ps.paperSize = "landscape", sh.PAPERSIZE_A4
        ps.fitToWidth, ps.fitToHeight = 1, 0
        sh.sheet_properties.pageSetUpPr.fitToPage = True
        sh.print_options.gridLines = False
        sh.page_margins.left = sh.page_margins.right = 0.4
        sh.page_margins.top = sh.page_margins.bottom = 0.5
        if sh.title not in ("Dashboard", "Model info", "WACC"):
            sh.print_title_cols = "A:A"
            sh.print_title_rows = "1:4"
        for row_ in sh.iter_rows():
            for c in row_:
                col = c.font.color.rgb if (c.font is not None and c.font.color is not None) else None
                if isinstance(col, str) and col.upper().endswith("0000FF"):
                    c.protection = openpyxl.styles.Protection(locked=False)
        sh.protection.sheet = True
        sh.protection.formatColumns = False
        sh.protection.formatRows = False
        sh.protection.selectLockedCells = False
        sh.protection.selectUnlockedCells = False

    # ---- order, model info ---------------------------------------------------------------------
    names = wb.sheetnames
    want = ["Dashboard", "Model info", "Summary", "Scenarios", "Drivers", "Income Statement", "Balance Sheet", "Cash Flow",
            "Schedules", "WACC", "NAV", "DCF", "Sensitivity", "Stress", "Checks"]
    want = [n for n in want if n in names] + [n for n in names if n not in want]
    wb._sheets = [wb[n] for n in want]
    wb.active = 0
    info = wb["Model info"]
    r = info.max_row + 2
    info.cell(r, 1, "Valuation").font = Font(bold=True)
    for k, t in enumerate([
            "- Scenarios!B4 selects the case. The switched driver rows on Drivers are green links to it.",
            "- Dashboard shows the call; every cell links into the model. Sheets are protected without a password "
            "so formulas are not overwritten by accident: blue input cells stay editable.",
            ("- NAV sets the target: the forecast cash flows, then the remaining ore mined until it runs out. DCF is a "
             "comparison. Scenarios!B6 moves the ore price through revenue, levies, margin, tax and working capital."
             if nav else
             "- DCF discounts the free cash flow built from these statements; Sensitivity re-prices every cell."),
            "- Blue = input, black = formula, green = link to another sheet. Iterative calculation is on "
            "(interest on average debt is circular).",
            f"- Scenarios '{'/'.join(order)}' were each built by financial-model and valued by {'nav.py' if nav else 'model.py'}; "
            "the Scenarios sheet checks this workbook against those values."]):
        info.cell(r + 1 + k, 1, t)
    # Failed checks with a known, sourced reason (data/exceptions.json) are listed, never hidden.
    exc_p = os.path.join(root, "data", "exceptions.json")
    if os.path.exists(exc_p):
        exc = json.load(open(exc_p, encoding="utf-8")).get("exceptions", [])
        r = info.max_row + 2
        info.cell(r, 1, "Explained check failures").font = Font(bold=True)
        for k, e in enumerate(exc):
            amt = f", INR {e['amount_cr']:,} Cr" if e.get("amount_cr") is not None else ""
            info.cell(r + 1 + k, 1, f"- {e['status']}  {e['check']} ({e['period']}{amt}): "
                                    f"{e['reason']} Moves the valuation: {'yes' if e.get('moves_valuation') else 'no'}. "
                                    f"Source: {e['source']}")
    wb.calculation.iterate = True
    wb.calculation.iterateCount = 1000
    wb.calculation.iterateDelta = 1e-7
    wb.calculation.fullCalcOnLoad = True
    wb.save(out)
    return {"varying_rows": [lab for _, lab, _ in varying], "cases": order, "N": N, "root": root,
            "nav": {"loc": LOC, "tail": TAIL_ROWS, "py": NV, "s3": S3["cases"],
                    "reserve": {c: f"Scenarios!B{blocks[c]['reserve']}" for c in order}} if nav else None,
            "read": {"value": VPS, "target": LOC["tgt"], "rating": LOC["rating"],
                     "wacc": LOC["wacc"], "tv_pct": LOC["tv_pct"], "diff": f"Scenarios!B{live_ref_row + 2}",
                     "fcff1": "DCF!B14", **({} if nav else {"exit": LOC["vps_x"], "alt_exit": LOC["vps_alt"]})}}


NAV_PARTS = {"pv1": "forecast_years", "pv2": "remaining_mine_life", "pvw": "working_capital_recovered", "nd": "less_net_debt",
             "lease": "less_leases", "nci": "less_minority_interest", "clos": "less_mine_closure", "inv": "other_investments",
             "jv": "joint_venture"}
NAV_TAIL = {"D": "tonnes", "F": "revenue", "G": "levies", "H": "opex", "I": "ebitda", "L": "depreciation", "M": "tax",
            "J": "capex", "O": "change_in_nwc", "P": "fcff"}


def _nav_compare(nv, case, v):
    """Every line of the mine-life table and bridge, Excel against nav.py. Returns the widest gap in INR cr."""
    py, loc, (a, _) = nv["py"]["cases"][case], nv["loc"], nv["tail"]
    pairs = [(v[loc["nav_" + k]], py["bridge"][p]) for k, p in NAV_PARTS.items() if "nav_" + k in loc]
    pairs += [(v[f"NAV!{c}{a + i}"], t[k]) for i, t in enumerate(py["tail"]) for c, k in NAV_TAIL.items()]
    gap = max(abs(x - y) for x, y in pairs)
    bad = [k for k in ("c1", "c2", "c3") if v[loc["nav_" + k]] != "OK"]
    if gap > 0.01 or bad or round(v[loc["vps"]]) != nv["s3"][case]["intrinsic_value_per_share"] \
            or (v[loc["tgt"]], v[loc["rating"]]) != (py["target"], py["rating"]):
        raise SystemExit(f"{case}: mine-life sheet does not match nav.py: widest gap {gap}, failed checks {bad}")
    return {"lines": len(pairs), "widest_gap_cr": gap}


def _lo(args):
    """Run lo_recalc.py: directly where python3 has UNO, through WSL on Windows."""
    import subprocess
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lo_recalc.py")
    if os.name == "nt":
        wsl = lambda p: "/mnt/" + p[0].lower() + p[2:].replace("\\", "/")
        conv = [wsl(a) if (len(a) > 2 and a[1] == ":") else a for a in args]
        cmd = ["wsl", "-d", os.environ.get("ERIP_WSL_DISTRO", "Ubuntu"), "--", "python3", wsl(here)] + conv
    else:
        cmd = ["python3", here] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"LibreOffice recalc failed:\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])


# Intermediate lines read back from the recalculated DCF sheet, so the validation pack can compare
# Python and Excel line by line instead of on the final value alone. Found by label, not row number.
LINE_LABELS = {"revenue": "Revenue", "ebitda": "EBITDA", "ebit": "EBIT", "fcff": "Free cash flow to the firm",
               "pv_fcff": "Present value of FCFF"}
SCALAR_LABELS = {"pv_explicit": "Sum of PV of FCFF", "terminal_value": "Terminal value  (NOPAT",
                 "pv_terminal": "PV of terminal value", "ev": "Enterprise value",
                 "net_debt": "Net debt at the balance-sheet date", "lease_liabilities": "Lease liabilities",
                 "minority_interest": "Minority interest", "non_operating_assets": "Non-operating assets",
                 "equity_balance_date": "Equity value at the balance-sheet date",
                 "equity_valuation_date": "Equity value at the valuation date", "shares": "Shares outstanding",
                 "wacc": "WACC", "cost_of_equity": "Cost of equity"}


def _line_refs(raw, n):
    import openpyxl
    ws = openpyxl.load_workbook(raw)["DCF"]
    rows = {}
    for r in range(1, ws.max_row + 1):
        lab = str(ws.cell(r, 1).value or "").strip()
        if lab and lab not in rows and ws.cell(r, 2).value is not None:   # skip section headers
            rows[lab] = r
    def find(prefix):
        hit = [r for lab, r in rows.items() if lab == prefix] or [r for lab, r in rows.items() if lab.startswith(prefix)]
        return hit[0] if hit else None
    cols = [openpyxl.utils.get_column_letter(2 + j) for j in range(n)]
    lines = {k: [f"DCF!{c}{find(lab)}" for c in cols] for k, lab in LINE_LABELS.items() if find(lab)}
    scalars = {k: f"DCF!B{find(lab)}" for k, lab in SCALAR_LABELS.items() if find(lab)}
    return lines, scalars


def recalc_and_verify(raw, out, info):
    """Switch through every case in LibreOffice; each must reproduce its recorded value with no
    formula errors. Then save the workbook on the base case, values cached beside the formulas."""
    rd = info["read"]
    lines, scalars = _line_refs(raw, info["N"])
    extra = [ref for refs in lines.values() for ref in refs] + list(scalars.values())
    nv = info.get("nav")
    if nv:
        a, b = nv["tail"]
        extra += [x for k, x in nv["loc"].items() if k.startswith("nav_")] + [nv["loc"]["vps"]]
        extra += [f"NAV!{c}{r}" for r in range(a, b + 1) for c in NAV_TAIL]
    report, flex = {}, {}
    from concurrent.futures import ThreadPoolExecutor

    def run(job):
        # its own copy: LibreOffice processes opening one file together lock each other out
        k, sets, refs = job
        mine = os.path.join(tmp, f"{k}.xlsx")
        shutil.copyfile(raw, mine)
        return _lo([mine] + [a for s in sets for a in ("--set", s)] + ["--read", rd["value"], "--read", rd["target"],
                   "--read", rd["rating"], "--read", rd["diff"], "--errors"]
                   + [a for ref in refs for a in ("--read", ref)])
    jobs = [([f"Scenarios!B4={i}"], extra) for i in range(1, len(info["cases"]) + 1)]
    # live cells that must land on a value nav.py worked out by rebuilding the whole model
    tests = [(k, s, tol) for k, s, tol in (("price_up", "Scenarios!B6=0.1", 0.1), ("price_down", "Scenarios!B6=-0.1", 0.1),
                                          ("reserve_high", f"{(nv or {}).get('reserve', {}).get('base')}=2300", 0.01))
             if nv and k in nv["py"]["flexes"]]
    jobs += [(["Scenarios!B4=1", s], []) for _, s, _ in tests]
    n_cases = len(info["cases"])
    import shutil
    import tempfile
    # beside the workbook, because LibreOffice runs in WSL and sees only the Windows drive
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(raw))) as tmp, ThreadPoolExecutor(3) as ex:
        done = list(ex.map(run, [(k, *j) for k, j in enumerate(jobs)]))
    for (k, _, tol), res in zip(tests, done[n_cases:]):
        got, want = res["read"][rd["value"]], nv["py"]["flexes"][k]["value_per_share"]
        flex[k] = {"excel": got, "python": want}
        if res["errors"] or abs(got - want) > tol:
            raise SystemExit(f"{k}: the live cell gives {got}, a rebuilt model gives {want}")
    for case, res in zip(info["cases"], done):
        v = res["read"]
        report[case] = {"value": round(v[rd["value"]], 2), "target": v[rd["target"]], "rating": v[rd["rating"]],
                        "diff_vs_python": v[rd["diff"]], "errors": res["errors"], "passes": res["passes"],
                        "lines": {k: [v.get(ref) for ref in refs] for k, refs in lines.items()},
                        "scalars": {k: v.get(ref) for k, ref in scalars.items()}}
        if res["errors"] or v[rd["diff"]] != 0:
            raise SystemExit(f"{case}: workbook does not reproduce the Python value: {report[case]}")
        if nv:
            report[case]["nav"] = _nav_compare(nv, case, v)
    _lo([raw, "--set", "Scenarios!B4=1", "--out", out])
    # recorded for the validation status: when the workbook last reproduced every case
    root = info.get("root")
    if root:
        from datetime import datetime
        json.dump({"run_at": datetime.now().isoformat(timespec="seconds"), "workbook": os.path.basename(out),
                   "status": "PASS", "cases": report, **({"live_cell_tests": flex} if flex else {})},
                  open(os.path.join(root, "data", "workbook_check.json"), "w", encoding="utf-8"), indent=1)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--recalc", action="store_true",
                    help="verify every scenario in LibreOffice and save with cached values (needs LibreOffice + UNO)")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    raw = out[:-5] + ".formulas.xlsx" if a.recalc else out
    info = build(os.path.abspath(a.root), raw)
    print("switched driver rows:", ", ".join(info["varying_rows"]))
    if a.recalc:
        for case, r in recalc_and_verify(raw, out, info).items():
            print(f"  {case:5} INR {r['value']:>8}  target {r['target']:>6}  {r['rating']:4}  "
                  f"diff vs Python {r['diff_vs_python']}  errors {len(r['errors'])}  passes {r['passes']}")
        os.remove(raw)
    print("->", out)
