# Modeling strategy — NMDC Ltd

*As of 2026-12-29 · sector `commodity` · schema v1.0*

## Modelability: AMBER — proceed only on explicit analyst resolution

- The right primary method, a mine-life NAV, is not computed by the existing pipeline
- Reserve base and lease renewal need an analyst decision
- AMBER: PRIMARY method nav must be completed by hand

## 1. What this business is

NMDC mines iron ore from five leases in Chhattisgarh and two in Karnataka, and sells it to Indian steelmakers at prices it announces itself. FY26 output was 53.16 MT and sales 50.24 MT. Levies take a large share of each tonne: 11,082 cr in FY26, about 45% of iron ore revenue, including a 22.5% premium on extended leases. A growing pellet business uses third-party plants for conversion. FY26 revenue also contains 3,961 cr of steel coil bought from and resold for NMDC Steel at almost no margin. The next two deposits, 4 and 13, belong to a 51% joint venture that is equity accounted, so their tonnes will not appear in consolidated revenue.

## 2. Segment decomposition and economic architecture

| Segment | % revenue | Archetype | Identity | Confidence |
|---|---:|---|---|---|
| Iron Ore | 77.1 | Production volume x Commodity realisation | revenue = saleable production x realisation, where realisation is set by an external reference price the company does not control | Medium |
| Pellets and Other | 10.6 | Volume x Price | revenue = volume x average price | Medium |
| HR Coil Trading | 12.4 | Generic revenue growth (no validated driver architecture) | revenue = prior revenue x (1 + growth) | High |

### Iron Ore

**Revenue drivers** — production_volume, reference_price, realisation_spread, cost_curve_position

**Margin drivers** — segment_margin

**Capital drivers** — segment_capex_intensity

**Working-capital drivers** — segment_wc_days

**Evidence**

- "five iron ore leases in Chhattisgarh and two Iron Ore Leases in Karnataka" — `kb/annual_report/pages/page_0117.md`, p. 118
- "Revenue from three major customers contributes to 47% of Company's revenue from operations in Iron Ore Segment" — `kb/annual_report/pages/page_0497.md`, p. 498

> Trap for this archetype: Holding the spot price flat, or worse, growing it. The company does not set this price. Extrapolating a peak realisation across a forecast is the single most common way a commodity model becomes fiction — anchor to mid-cycle and SAY which years were treated as the cycle.

### Pellets and Other

**Revenue drivers** — volume, price

**Margin drivers** — segment_margin

**Capital drivers** — segment_capex_intensity

**Working-capital drivers** — segment_wc_days

**Evidence**

- "Pellets – Job Work Expenses | 677" — `kb/investor_presentation/pages/page_0006.md`, p. 7

> Trap for this archetype: Claimed for any company that sells a physical thing. It is only right when volume is DISCLOSED. Deriving volume as revenue/price when price was itself derived as revenue/volume is circular and produces a bridge that always ties and never informs.

### HR Coil Trading

**Revenue drivers** — revenue_growth

**Margin drivers** — segment_margin

**Capital drivers** — segment_capex_intensity

**Working-capital drivers** — segment_wc_days

**Evidence**

- "That is essentially a special mechanism" — `kb/concall/pages/page_0003.md`, p. 4

> Trap for this archetype: This is the HONEST fallback, not a default. It says the disclosure does not support a driver build. Using it where drivers ARE disclosed throws away the analysis; using it silently for most of the revenue is the false-precision failure this whole layer exists to prevent — hence the materiality cap in check_strategy.py.

## 3. Model architecture

- **Revenue model** — `segment_buildup`
- **Consolidation** — sum of segment revenue; unallocated corporate cost as a separate line; NMDC-CMDC below the line
- **Segment modelling** — Iron ore on tonnes x mid-cycle realisation, capped by consented capacity. Pellets on volume x price. Coil trading set to nil from FY27. Joint venture volumes kept out of revenue.

**Required schedules**

- levies per tonne, split between royalty, DMF, NMEDT and the 22.5% premium
- reserve depletion by year
- capacity and consent ceiling by complex
- Iron Ore: mid-cycle realisation and margin, with the cycle window stated
- Iron Ore: spread over the key input cost
- Pellets and Other: volume-price-mix bridge on revenue growth

**Execution against the existing pipeline**

- financial-model capability: `consolidated_growth_only`
- revenue build site: `assumptions_layer`
- consolidated growth is derived: `True`

Phase A: financial-model has one revenue row, prev(revenue)*(1+rev_growth). The segment driver maths runs in the assumptions layer via segment_build.py and lands as an auditable per-year consolidated revenue_growth path, with the full build preserved in segment_build.json and segment_build.md. financial-model refuses anything it cannot execute rather than flattening it.

## 4. Required drivers (the contract with financial-model-assumptions)

| Driver | Segment | Unit | Kind | Required |
|---|---|---|---|---|
| `production_volume` | Iron Ore | physical units p.a. | revenue | **yes** |
| `reference_price` | Iron Ore | INR or USD per unit | revenue | **yes** |
| `realisation_spread` | Iron Ore | % | revenue | **yes** |
| `cost_curve_position` | Iron Ore | INR per unit | revenue | **yes** |
| `segment_margin` | Iron Ore | % | common | **yes** |
| `segment_capex_intensity` | Iron Ore | % of segment revenue | common | **yes** |
| `segment_wc_days` | Iron Ore | days | common | **yes** |
| `volume` | Pellets and Other | units | revenue | **yes** |
| `price` | Pellets and Other | INR per unit | revenue | **yes** |
| `mix_effect` | Pellets and Other | % of revenue growth | revenue | optional |
| `segment_margin` | Pellets and Other | % | common | **yes** |
| `segment_capex_intensity` | Pellets and Other | % of segment revenue | common | **yes** |
| `segment_wc_days` | Pellets and Other | days | common | **yes** |
| `revenue_growth` | HR Coil Trading | % | revenue | **yes** |
| `segment_margin` | HR Coil Trading | % | common | **yes** |
| `segment_capex_intensity` | HR Coil Trading | % of segment revenue | common | **yes** |
| `segment_wc_days` | HR Coil Trading | days | common | **yes** |

`financial-model-assumptions` finds cited evidence and proposes values for each of these. A required driver with no entry is a check failure there, not a silent gap.

## 5. Valuation methodology

| Method | Applicability | Role | Who computes it |
|---|---|---|---|
| NAV / asset-based | HIGH | **PRIMARY** | `analyst_manual` |
| FCFF DCF | MEDIUM | **SECONDARY** | `model.py` |
| EV/EBITDA | MEDIUM | **CROSS_CHECK** | `peer-comps` |
| EV per tonne / per unit of capacity | MEDIUM | **CROSS_CHECK** | `analyst_manual` |
| P/E | LOW | **LOW_RELIABILITY** | `peer-comps` |
| P/B | LOW | **LOW_RELIABILITY** | `peer-comps` |
| Dividend discount | LOW | **LOW_RELIABILITY** | `analyst_manual` |

**NAV / asset-based — PRIMARY**

The asset is a finite orebody held on dated leases. Value is the after-tax cash flow from the tonnes that can be mined, less the capex to reach them and the cost to close, with no perpetuity.

Limitations: captures no going-concern or franchise value; for a developer, entirely dependent on the assumed realisation and timing of each project

**Must be completed by hand — this pipeline cannot compute it:**

- Settle the reserve base: 1,891 MT (CRISIL, May 2026) against 2,300 MT (annual report graphic, pdf page 37), and whether either includes the joint venture deposits
- Set the mine plan: tonnes a year within consent and evacuation limits until the reserve is exhausted; the five Chhattisgarh leases fall due from September 2035 to September 2037
- Apply mid-cycle realisation, levies and cash cost per tonne, then expansion capex, sustaining capex and the mine closure obligation
- Value the 51% of NMDC-CMDC (Deposits 4 and 13) separately, since it is equity accounted
- Add net cash once, with lease liabilities already inside reported borrowings; show flexes for reserve size, lease renewal and price

**FCFF DCF — SECONDARY**

Iron ore generates positive operating cash flow (4,996 cr in FY26) and the three-statement model is still needed for capex and funding. A perpetuity assumes ore that has not been proved, so this version is shown as the value if reserves are replaced for ever, and does not set the target.

Limitations: terminal value dominates when the horizon is short relative to the growth runway — report TV as % of EV; invalid where interest is revenue (lenders)

**EV/EBITDA — CROSS_CHECK**

EBITDA is positive and there are five listed miners and ore producers, but the multiple must sit on mid-cycle EBITDA and the peers differ in mine life and levy burden.

Limitations: blind to depreciation, so it flatters capital-intensive businesses against asset-light ones; blind to differences in lease accounting

**EV per tonne / per unit of capacity — CROSS_CHECK**

EV per tonne of reserves and of annual output is independent of the price cycle and tests the mine-life result directly.

Limitations: ignores cost position entirely — two identical-capacity plants at opposite ends of the cost curve are not worth the same

**P/E — LOW_RELIABILITY**

Earnings are the volatile term in a price cycle: PAT went from 9,428 cr in FY22 to 5,603 cr in FY23. Reported in the comps table only.

Limitations: differences in leverage and in the effective tax rate reduce comparability directly; near-useless at a cyclical trough or peak, when earnings are the volatile term

**P/B — LOW_RELIABILITY**

Book value carries mineral rights at cost, so it says little about the value of the ore.

Limitations: meaningless where value sits in intangibles the balance sheet does not carry; distorted by historical-cost land and by revaluation reserves

**Dividend discount — LOW_RELIABILITY**

Government dividend policy sets the payout (41% of PAT in FY26), not the cash the mines can distribute.

Limitations: says nothing about a company that retains its cash

## 6. Methods rejected as inappropriate

| Method | Why not |
|---|---|
| Sum of the parts | Iron ore earns 98% of segment result, so splitting out the parts adds little. The joint venture is handled inside the NAV. |
| EV/Sales | FY26 sales include 3,961 cr of coil trading at a 0.4% margin, so revenue does not carry a consistent profit. |

## 7. Uncertainties

| Issue | Impact | How to resolve |
|---|---|---|
| Reserve base: 1,891 MT or 2,300 MT | Sets mine life, and so most of the value beyond FY36 | Analyst to choose the base case; the other is shown as a flex |
| Lease renewal after 2035-2037 | About 70% of FY26 output came from Chhattisgarh leases that all fall due by September 2037 | Analyst to choose: renewal on current terms, or value to lease expiry only |
| The 100 MTPA ambition mixes consolidated and joint venture tonnes | Putting all 100 MT in consolidated revenue would overstate it; Deposits 4 and 13 are 17 MTPA of consented capacity | Model consolidated tonnes separately from the joint venture |
| Possible Karnataka mineral tax, 15,481.72 cr at March 2026 | About INR 18 a share if enacted as drafted and not recovered from customers; the 2026 central amendment may void it | Keep outside the base value and show it as a named risk |
| Mid-cycle price | Realisation ranged from about 2,445 to 6,302 INR a tonne over FY17-FY26 | Agree the cycle window with the assumptions in Phase 3c |

## 8. Checks

- `INFO` **manual_primary** — nav is the correct PRIMARY method and this pipeline cannot compute it (owner: analyst_manual). Modelability is capped at AMBER and the manual steps are recorded.

## 9. Analyst decision

**Status: APPROVED**

The analyst must record one of `APPROVED`, `MODIFIED` or `REJECTED` in `strategy_decisions.json` and rebuild. Until then every downstream skill refuses to run.

- **APPROVE** — the decomposition, the drivers and the valuation methods stand.
- **MODIFY** — change `strategy_decisions.json` and rebuild; the original is kept under `recommended`.
- **REJECT / STOP** — the strategy is not defensible; the report does not proceed.
