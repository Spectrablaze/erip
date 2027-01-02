# ERIP: Equity Research Intelligence Pipeline

An AI-assisted pipeline that turns a listed Indian company's own filings into a sell-side style
initiating-coverage report: a 20 to 35 page A4 PDF, a linked Excel model, and an audit trail that
cites every forecast assumption to a page.

It runs as a set of [Claude Code](https://claude.com/claude-code) skills. Each stage owns one
artefact and hands it to the next, and the analyst approves the business architecture and the
assumptions before any valuation is computed.

> **Academic research project. Not investment advice.** See the [disclaimer](#disclaimer).

**[Open the live valuation page](https://spectrablaze.github.io/erip/)**: the call for each company, and the same DCF the reports use, recomputed in your browser as you move WACC, terminal growth, the exit multiple and the scenario.

---

## Sample output

| Company | Rating | Target | Price at cover | Report | Model | Audit trail |
|---|---|---|---|---|---|---|
| **NMDC Ltd** (NMDC) | SELL | INR 55 | INR 64.85 (29 Dec 2026) | [PDF, 22 pp](reports/NMDC/NMDC%20Ltd%20-%20Equity%20Research%20Report.pdf) | [Excel, live formulas](reports/NMDC/NMDC_Ltd_ERIP_Model.xlsx) | [assumptions, strategy, comps, macro](reports/NMDC/audit/) |
| **Trent Ltd** (TRENT) | SELL | INR 875 | INR 2,971 (14 Oct 2026) | [PDF, 20 pp](reports/TRENT/Trent%20Ltd%20-%20Equity%20Research%20Report.pdf) | [Excel, live formulas](reports/TRENT/Trent_Ltd_ERIP_Model.xlsx) | [assumptions, strategy, comps, macro](reports/TRENT/audit/) |
| **JSW Infrastructure Ltd** (JSWINFRA) | SELL | INR 130 | INR 357.45 (1 Oct 2026) | [PDF, 22 pp](reports/JSWINFRA/JSW%20Infrastructure%20-%20Equity%20Research%20Report.pdf) | [Excel, live formulas](reports/JSWINFRA/JSW_Infrastructure_Ltd_ERIP_Model.xlsx) | [assumptions, strategy, comps, macro](reports/JSWINFRA/audit/) |
| **Adani Ports and SEZ Ltd** (ADANIPORTS) | SELL | INR 575 | INR 1,695 (7 Aug 2026) | [PDF, 33 pp](reports/ADANIPORTS/Adani%20Ports%20-%20Equity%20Research%20Report.pdf) | [Excel, live formulas](reports/ADANIPORTS/Adani_Ports_and_Special_Economic_Zone_Ltd_ERIP_Model.xlsx) | [assumptions, strategy, comps, macro, audit book](reports/ADANIPORTS/audit/) |

**[NMDC validation pack](https://spectrablaze.github.io/erip/validation/NMDC.html)**, **[Trent validation pack](https://spectrablaze.github.io/erip/validation/TRENT.html)** and **[JSW Infrastructure validation pack](https://spectrablaze.github.io/erip/validation/JSWINFRA.html)**: the working
behind the published valuation on one page, so it can be checked rather than trusted. It shows every three-statement
check with its tolerance, history reconciled to the annual report, Python against Excel on every line, the
enterprise-to-equity bridge, a WACC by terminal-growth grid, each assumption traced from source to value, and a list
of known limitations.

<table>
<tr>
<td><img src="docs/img/nmdc_cover.png" width="380" alt="NMDC report cover"></td>
<td><img src="docs/img/nmdc_valuation.png" width="380" alt="NMDC valuation range and relative valuation"></td>
</tr>
<tr>
<td><img src="docs/img/trent_cover.png" width="380" alt="Trent report cover"></td>
<td><img src="docs/img/trent_valuation.png" width="380" alt="Trent relative valuation and football field"></td>
</tr>
<tr>
<td><img src="docs/img/jswinfra_cover.png" width="380" alt="JSW Infrastructure report cover"></td>
<td><img src="docs/img/jswinfra_valuation.png" width="380" alt="JSW Infrastructure relative valuation and football field"></td>
</tr>
<tr>
<td><img src="docs/img/apsez_cover.png" width="380" alt="Adani Ports report cover"></td>
<td><img src="docs/img/apsez_valuation.png" width="380" alt="Adani Ports investment view"></td>
</tr>
</table>

### What the NMDC note argues, in brief

- NMDC is India's largest iron ore miner, with net cash and low mining costs. Government levies take about 42% of its ore price
  before any other cost is paid, and it has little control over that price.
- The value is the ore that can be mined, year by year, until the 1,891 MT reserve runs out in FY53. There is no terminal value.
  It gives INR 53.4 a share (bear 35.0, bull 73.4) against a price of INR 64.85. Target INR 55, SELL.
- The model takes NMDC's average price from INR 5,465 a tonne in FY27 to 4,693 in FY29, following S&P's global forecast, while
  INR 32,000 Cr goes into expansion over FY27-FY31.
- It is a close call. An ore price 0.7% above that path from FY28 makes it a HOLD, and ore holding at INR 5,420 through FY30
  would put the value at INR 75.
- Four dated falsifiers are logged: an average ore price of INR 5,060 a tonne in H1 FY28, FY27 sales of 54 MT, FY27 cash cost of
  INR 1,250 a tonne or less, and trade dues from two state steel plants below INR 7,000 Cr by March 2027.

### What the Trent note argues, in brief

- Trent is India's most productive apparel retailer, but its new space is less productive: in FY26 average retail area grew
  36% while revenue grew 17%, so revenue per square foot fell 14% as Zudio expanded into Tier II and III towns and opened
  most stores late in the year.
- The model is retail area times sales per square foot, from the company's own quarterly disclosures. It credits a
  tripling of revenue by FY36 and a 20% EBITDA margin, and charges new store leases as capex because EBITDA after
  Ind AS 116 excludes rent.
- The perpetuity DCF gives INR 772 today (bear 483, bull 1,041). At these cash flows the INR 2,971 price implies a WACC
  of about 8.1%, within a point of the 10-year government bond. Target INR 875, SELL.
- Four dated falsifiers are logged: H2 FY27 revenue growth of 25%+, a 22% EBITDA margin for two quarters, mid-single-digit
  like-for-like in the FY27 annual report, and 4.5 mn sq ft of FY27 area additions with growth held.

### What the JSW Infrastructure note argues, in brief

- The FY27-FY28 build-out is lower-risk than it looks: 96 of the 117 MTPA being added is take-or-pay
  capacity for the anchor customer, JSW Steel. The report credits it in full, including the slurry
  pipeline's INR 800 Cr EBITDA disclosed by the CFO.
- Even so, a ten-year DCF of the three-statement model's free cash flow returns INR 115 a share
  today (bull 123, bear 53) after lease liabilities and minority interest. At these cash flows the
  market price implies a cost of capital of about 7%, against a 12.3% CAPM cost of equity and a 7.2%
  risk-free rate: the price needs the business to be discounted almost like a government bond.
- A guidance scorecard built from old earnings-call transcripts shows management hitting 3 of 3
  near-term figures and 1 of 5 set a year or more ahead.
- Four falsifiers, each with a metric, threshold and date, define what would change the view.

### The Excel models

Each workbook is a working model, not a printout of one. History is data; every forecast and
valuation cell is a formula (about 2,000 of them), coloured blue for inputs, black for
calculations and green for links between sheets.

- **Dashboard** first: rating, target, upside, the valuation on the active scenario, value per share by method with a
  chart, and a three-year financial summary, every cell linked into the model. Sheets print to A4 landscape, and formula
  cells are locked (no password) so only the blue inputs can be changed by accident.
- **Scenarios**: one cell switches between base, bull and bear. The revenue-growth, margin and
  capex paths change on the Drivers sheet, and the P&amp;L, balance sheet, cash flow, checks and
  DCF all recalculate.
- **Drivers to Schedules**: a linked P&amp;L, balance sheet and cash flow. A revolver and interest
  on average debt are solved iteratively, and the balance sheet ties in every year of every scenario.
- **WACC and DCF**: free cash flow is built from the statements (EBIT after tax, plus D&amp;A, less
  capex and the increase in working capital), with mid-year discounting, a funded terminal value,
  the forward target and the rating rule, with an exit-multiple cross-check.
- **Sensitivity**: WACC x terminal growth and WACC x exit multiple. Each cell recomputes the DCF.

Before publishing, the build recalculates the workbook in LibreOffice for every scenario and
stops unless each one reproduces the Python model's value with no formula errors. It also reads back
every line of the DCF (revenue, EBITDA, EBIT, free cash flow and its present value, year by year) and
every step of the equity bridge. On JSW the largest difference from Python across 189 numbers is
3e-11.

---

## Valuation policy

Applied the same way in the reports, the Excel models and the web page, and recorded per report in
`decisions.json`:

- **Target** = the perpetuity DCF value per share, rolled 12 months forward at the cost of equity,
  less the next year's dividend, rounded to INR 5. Exit multiples are reported as a cross-check, never
  averaged in. For both companies, a 10x exit would need perpetual growth close to or above the WACC
  at the company's own return on capital. So it isn't used as the target.
- **Miners**: for NMDC the target uses a mine-life value in place of the perpetuity DCF. The ten forecast years are followed by
  the remaining reserve, mined year by year until it is gone. The perpetuity DCF is shown as a cross-check.
- **Rating** follows mechanically from the upside to target: BUY above +15%, SELL below -10%, HOLD
  between.
- **Equity bridge**:
  - start from enterprise value at the date of the net-debt figure;
  - deduct net debt, Ind AS 116 lease liabilities and minority interest at book;
  - add non-operating assets;
  - roll forward to the cover date at the cost of equity.
- **Terminal value** ties growth to reinvestment at the company's own recent return on new capital.
- **Scenarios are a range, not a weighted value.** Bear, base and bull each re-run the full model; no
  probabilities are attached, because none could be evidenced.
- **Stress tests**:
  - Each named shock rebuilds the three-statement model: project delay, margin, capex overrun,
    rates, cargo, and a combined case.
  - Two drivers are moved together.
  - A reverse stress finds the shock that first breaches a leverage reference level.
  - Reference levels are cited (Fitch's 3.5x forecast for JSW; management's 2.5x ceiling for Adani
    Ports). Neither company discloses its loan covenants.
  - Committed project capex is held fixed under revenue shocks.
  - Invariant checks confirm value rises with growth and margin.
- **Ratings are append-only.** A revision adds a new dated version with its reason; earlier versions
  are kept. JSW went from SELL 165 to 130, and Adani Ports from REDUCE 1,165 to SELL 575, as the
  method was corrected, not because either thesis changed.
- **Known check exceptions** (for example, reserve movements from share issues that Screener does not
  record) are listed with their source and size in each workbook's Model info sheet, rather than
  silently tolerated.

## Verification

Every report carries a validation record, shown as a status panel on the
[live page](https://spectrablaze.github.io/erip/) and saved in its `audit/` folder:

- **Citations** (`citation_check.json`): every evidence quote is checked against the page it cites,
  in the knowledge base or the original PDF or spreadsheet. Each gets a grade: verified word for word,
  numbers only, checked by eye with a dated sign-off, or external. External means a web source that
  can't be checked offline, flagged when it lacks a URL.
- **Sources** (`source_register.json`): every input document is SHA-256 hashed with its page count and
  date. Each knowledge base is confirmed to be built from that exact file.
- **Model and call** (`validation.json`): three-statement checks, with any exceptions explained; the
  Excel model recalculated in LibreOffice against every scenario; no model output typed into the
  report text; and the standing call in the ledger equal to the model's target.

A git `pre-push` hook (`hooks/pre-push`) runs the pipeline self-test and every report's validation,
and refuses the push if anything fails.

- **Evidence types and accounting scope**:
  - Every piece of evidence is labelled: a reported figure, management guidance, long-range ambition, a
    third-party forecast, market data or an analyst convention.
  - Each cited page is read for whether it comes from the consolidated or the standalone accounts, and
    validation flags any standalone figure feeding the consolidated model.
  - Each report states which forecast drivers rest only on ambition. For Adani Ports, revenue and
    margin rest on the Ambition 2031 targets.
- **Engine tests anyone can run** (`skills/equity-research-report/tests/run_tests.py`, run by GitHub
  Actions on every push):
  - The DCF is checked against closed-form answers.
  - A fully synthetic company's three statements are checked identity by identity.
  - A golden end-to-end value guards against silent changes.
  - No source documents are needed.
- **Validation pack** (`validation_pack.py`): builds the page above from the data files alone. Only the
  limitations list (`audit/limitations.json`) is written by hand.
- **Track record** (`reports/price_ledger.json`, shown on the live page):
  - Each original call is marked against the NIFTY 50 from its date, in an append-only ledger.
  - Calls are scored only at their 12-month horizon; until then the marks are interim, and they
    include calls that are currently going the wrong way.
- **Latest price** (`live_prices.py`): the live page also shows each call against the most recently
  fetched NSE price and NIFTY 50, with the time of the quote. A GitHub Actions job refreshes it after
  the close each weekday. It is kept apart from the ledger and never
  changes a cover price, target or rating.

## How it works

```mermaid
flowchart TD
    A[Annual report, deck,<br/>call transcript PDFs] -->|annual-report-kb| B[Page-cited<br/>knowledge base]
    S[Screener.in export] --> F[financials.json]
    B -->|modeling-strategy| G{{Analyst gate:<br/>architecture and<br/>valuation methods}}
    G -->|financial-model-assumptions| H[Cited assumptions<br/>assumptions.json]
    P[Peer exports] -->|peer-comps| C[Comps, bands,<br/>football field]
    H -->|financial-model| T[Linked three-statement<br/>model that must tie]
    T --> V[model.py:<br/>DCF on three-statement FCFF,<br/>scenarios, forensic, DuPont, ROIIC]
    C --> V
    M[RBI, MoSPI, IMF, CCIL] -->|india-macro-pack| X[Dated macro pack]
    V --> R[Report PDF + Excel + audit book]
    X --> R
    R -->|research-note-update| U[Quarterly update notes<br/>score the call]
```

Nine phases, each ending in a checkpoint:

| Phase | Output | Gate |
|---|---|---|
| 0 Recall and profile | Knowledge brief from previous reports, company profile, peer proposal | Analyst confirms entity and peers |
| 1 Scope | Document checklist with the company's real filing URLs | Documents supplied |
| 2 Knowledge base | Page-level markdown, tables, classified images, brand palette | Palette approved |
| 3 Model | Modelling strategy, cited assumptions, comps, three-statement model, valuation | **Analyst approves the architecture, then the assumptions** |
| 4 Macro | Dated, staleness-audited macro and industry figures, reconciled into the WACC | |
| 5 Charts | 19 charts generated from the data files, never typed in | |
| 6 Write | Report HTML assembled from the data, every claim numbered or cited | |
| 7 Verify | Layout gate (page fill, clipping), 7pt type audit, figure tracing, workbook reconciliation | All gates pass |
| 8 Retrospective | Call, falsifiers and lessons written back for the next report | |

### Design choices that separate it from a template

- **The architecture is decided before the numbers.** A modelling-strategy stage classifies each
  segment's economics (capacity x utilisation x realisation, volume x price, order book, and so on)
  and which valuation methods fit, and can refuse a company outright (banks, NBFCs, insurers).
- **Every assumption carries a page citation and a confidence level**, or is declared "not enough
  evidence" instead of being guessed.
- **The valuation is dated and the terminal value is funded.** Cash flows are discounted from the
  date of the net-debt figure, with a stub for the rest of the first year, and equity is rolled to the
  cover date. The terminal value ties growth to the reinvestment that pays for it, at a return on new
  capital anchored to the company's own recent ROIC.
- **The DCF has to fund itself.** It discounts the free cash flow of a linked P&amp;L, balance sheet
  and cash flow that tie every year, and each scenario re-runs that model rather than nudging a
  margin. The Excel model carries the same calculation as live formulas.
- **Methods are reconciled, not averaged.** Where the DCF and the multiples disagree, the report
  says why; a reverse DCF shows what the price assumes.
- **Forensic screens are interpreted, not printed**: accruals, cash conversion, capitalised interest,
  Altman Z' and Piotroski with the failed tests named.
- **The loop closes.** Each call is logged with falsifiers and a review date; update notes score it.

---

## Repository layout

```
skills/
  equity-research-report/        orchestrator: phases, model.py, charts, render, QA gates
  annual-report-kb/              PDF -> page-cited knowledge base
  modeling-strategy/             segment architecture and valuation-method gate
  financial-model-assumptions/   evidence-cited forecast assumptions
  financial-model/               linked three-statement model (live-formula Excel)
  peer-comps/                    comps table, relative-valuation bands, peer betas
  india-macro-pack/              dated macro figures with staleness audit
  research-note-update/          quarterly update notes that score the standing call
reports/
  NMDC/                          report PDF, Excel model, charts, audit trail
  TRENT/                         report PDF, Excel model, charts, audit trail
  JSWINFRA/                      report PDF, Excel model, charts, audit trail
  ADANIPORTS/                    report PDF, Excel model, charts, audit trail
docs/img/                        report previews
```

Source documents (annual reports, Screener exports) and the derived knowledge bases are not
included: they are third-party material. The audit files cite them by page.

## Running it

Requirements: Claude Code, Python 3.12 with `marker-pdf`, `pypdfium2`, `openpyxl`, `matplotlib`,
`pillow`; WeasyPrint for the PDF (native, or inside WSL on Windows); Node.js for the chart renderer;
LibreOffice Calc with `python3-uno` to recalculate and verify the Excel model (inside WSL on Windows).

```bash
# install the skills where Claude Code can find them
cp -r skills/* ~/.claude/skills/
# chart renderer dependencies
cd ~/.claude/skills/equity-research-report/scripts/erip && npm install
```

Then, in Claude Code: `/equity-research-report <company name>` and follow the phase checkpoints.

---

## Disclaimer

These reports are academic research projects prepared to demonstrate equity research methodology.
They are **not** recommendations to buy, sell or hold any security, are not investment advice, and
do not take account of any person's objectives or circumstances. Figures come from the companies'
public filings and other sources believed reliable, but accuracy is not guaranteed, and the reports
are dated: they do not reflect results or events after their cover dates. The author holds no
position in the securities discussed.

**Author:** Vivek Rathod · vivekrathod107@gmail.com

---

© 2026 Vivek Rathod. All rights reserved. This repository is published for viewing and evaluation. No part of the code or
reports may be reused, modified or redistributed without written permission. For licensing or engagements:
vivekrathod107@gmail.com
