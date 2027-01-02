# Macro pack — NMDC

Built 2027-01-02 by `india-macro-pack`. Horizon: 2025A / 2026P / 2027P.

Every figure below is quotable as written — value, source and observation period travel together. Figures that could not be sourced are listed in §6, not silently omitted.

## 1. Global economy — blueprint page 2

Real GDP growth, % y-o-y.

| Geography | 2025A | 2026P | 2027P | Source |
|---|---|---|---|---|
| World | 3.5 | 3.1 | 3.4 | IMF WEO 2026-10 |
| Advanced economies | 2.0 | 2.1 | 1.8 | IMF WEO 2026-10 |
| Emerging market and developing economies | 4.5 | 3.7 | 4.4 | IMF WEO 2026-10 |
| United States | 2.3 | 2.3 | 2.3 | IMF WEO 2026-10 |
| Euro area | 1.2 | 1.1 | 1.2 | IMF WEO 2026-10 |
| China | 5.0 | 4.5 | 4.0 | IMF WEO 2026-10 |
| Japan | 1.2 | 0.7 | 0.7 | IMF WEO 2026-10 |
| India | 7.8 | 7.0 | 7.0 | IMF WEO 2026-10 |

Exhibit: `macro_global_gdp` (`bar_grouped`, horizontal) — already written into `data/macro_charts.json`.

## 2. Indian economy — blueprint page 3

KPI strip (`.kpis` block):

| Metric | Value | As of | Source |
|---|---|---|---|
| RBI policy repo rate | 6.0% | 2026-12-04 | RBI Monetary Policy Committee, 2-4 December 2026: raised 50 bp from 5.50%; rate confirmed on rbi.org.in, 2 January 2027 |
| India 10-year G-sec yield | 7.3% | 2026-12-29 | Trading Economics, India 10-year government bond yield, close of 29 December 2026 (28 December 7.271%; 1 January 2027 7.333%) |
| USD/INR reference rate | Rs 93.64 | 2026-12-29 | FBIL/RBI reference rate published by NSE, 29 December 2026 (30 December 93.6496) |
| India CPI inflation, y-o-y | 6.2% | 2026-11 | MoSPI CPI release for November 2026, 14 December 2026 (provisional; October 6.09%; food 9.04%) |
| India WPI inflation, y-o-y | 11.9% | 2026-11 | Office of the Economic Adviser, WPI release for November 2026, 14 December 2026 (provisional), as reported by ETV Bharat (October 12.29%; fuel and power 31.22%) |

Real economy:

| Metric | Value | Period | Source |
|---|---|---|---|
| India real GDP growth, latest full FY | 7.7% | 2026-03 | MoSPI, Provisional Estimates of Annual GDP for 2025-26, June 2026 (base 2022-23; FY25 7.1%; nominal GDP +8.9%) |
| India real GVA growth, latest full FY | 7.9% | 2026-03 | MoSPI, Provisional Estimates of Annual GDP for 2025-26, June 2026 (real GVA at basic prices; FY25 7.3%) |
| India real GDP growth, latest quarter | 7.9% | 2026-09 | MoSPI/NSO, Quarterly Estimates of GDP, Q2 FY27, 30 November 2026, as reported by ETV Bharat (Q1 7.8%) |
| India IIP growth, y-o-y | 2.8% | 2026-11 | MoSPI IIP release for November 2026, 28 December 2026 (quick estimate; mining -4.7%, manufacturing +2.8%; April-November +7.1%, mining -2.5%) |

IMF forecast for India, **fiscal-year basis**: FY26 7.8%, FY27 7.0%, FY28 7.0% (IMF WEO 2026-10).

> WEO labels India by the calendar year its fiscal year *starts*, so WEO 2026 is FY27. Write the FY label in the report, never the bare WEO year — a reader will otherwise take it as a calendar year and the whole forecast reads one year early.

NSO's actual print is 7.7% (2026-03, MoSPI, Provisional Estimates of Annual GDP for 2025-26, June 2026 (base 2022-23; FY25 7.1%; nominal GDP +8.9%)). It will not equal the IMF figure for the overlapping year; cite NSO for what happened and IMF for what is forecast, and say which is which.

## 3. Cross-check (not for citation)

World Bank WDI, India. Used only to catch a mirror serving bad data — the report cites MoSPI/RBI/IMF, never this.

| Series | Year | World Bank | IMF WEO |
|---|---|---|---|
| cpi | 2023 | 5.6% | — |
| cpi | 2024 | 5.0% | — |
| cpi | 2025 | 2.4% | — |
| gdp | 2023 | 7.3% | — |
| gdp | 2024 | 7.2% | — |
| gdp | 2025 | 7.8% | 7.8% |

## 4. Industry layer — blueprint pages 4–9

| Figure | Value | Period | Forecast yr | Body | Source |
|---|---|---|---|---|---|
| India crude steel output, April-November 2026 | 113.70 Mt | 2026-11 | — | Ministry of Steel | Ministry of Steel provisional data via DD News, 24 December 2026 |
| India finished steel consumption, April-November 2026 | 113.50 Mt | 2026-11 | — | Ministry of Steel | Ministry of Steel provisional data via DD News, 24 December 2026 |
| Iron ore, 61% Fe CFR China, 2027 forecast | 91.10 USD/dmt | 2026-12 | 2027 | S&P Global | S&P Global via SteelOrbis, 15 December 2026 |
| Iron ore, 62% Fe, China import, year-end 2026 | 88.11 USD/t | 2026-12-31 | — | Trading Economics | Trading Economics iron ore daily series, 31 December 2026 |
| Seaborne iron ore surplus, 2027 forecast | 23.00 Mt | 2026-12 | 2027 | S&P Global | S&P Global via SteelOrbis, 15 December 2026 |
| NMDC iron ore output, April-December 2026 | 44.07 Mt | 2026-12 | — | Company (NMDC) | NMDC exchange filing of 1 January 2027, via Blacklitt |
| NMDC iron ore sales, April-December 2026 | 34.92 Mt | 2026-12 | — | Company (NMDC) | NMDC exchange filing of 1 January 2027, via Blacklitt |
| Simandou (Guinea) output, 2027 forecast | 64.90 Mt | 2026-12 | 2027 | S&P Global | S&P Global via SteelOrbis, 15 December 2026 |
| India steel demand, 2026 | 172.40 Mt | 2026-10 | 2026 | worldsteel | worldsteel Short Range Outlook, 12 October 2026 |
| India steel demand, 2027 forecast | 186.20 Mt | 2026-10 | 2027 | worldsteel | worldsteel Short Range Outlook, 12 October 2026 |
| World steel demand, 2027 forecast | 1,752.00 Mt | 2026-10 | 2027 | worldsteel | worldsteel Short Range Outlook, 12 October 2026 |
| China steel demand growth, 2027 forecast | -1.0% | 2026-10 | 2027 | worldsteel | worldsteel Short Range Outlook, 12 October 2026 |

**Never state a market size without its source and its forecast year.** A market-size number with no forecast year is unfalsifiable and will not survive being argued with.

## 5. Provenance — every figure in this pack

| Key | Value | Period | Age | Method | Source |
|---|---|---|---|---|---|
| `apparel_tier2_plus_share_fy25` | 69.5% | 2025-03 | 642d **OVER** **carried forward** | carried_forward | Wazir Advisors FY2025 city-tier analysis as cited by Indian Retailer (September 2026): total ~INR 9.5 trn, Tier II ~2.0 trn, Tier III and beyond ~4.6 trn |
| `apsez_all_india_cargo_share_fy26` | 27.1% | 2026-03 | 277d **OVER** **carried forward** | carried_forward | APSEZ FY26 media release, 30 April 2026 |
| `apsez_cargo_h1fy27` | 280.00 MMT | 2026-09 | 94d **carried forward** | carried_forward | APSEZ September 2026 business update: H1 FY27 cargo 280 MMT, +15% YoY |
| `apsez_container_share_fy26` | 45.5% | 2026-03 | 277d **OVER** **carried forward** | carried_forward | APSEZ FY26 media release, 30 April 2026 |
| `bank_credit_growth` | 19.5% | 2026-12-15 | 18d | manual | RBI Weekly Statistical Supplement, 1 January 2027, fortnight ended 15 December 2026 |
| `brent_crude` | US$88.1/bbl | 2026-12-29 | 4d | manual | EIA Europe Brent spot price FOB, 29 December 2026 (release of 30 December; 99.13 on 30 November) |
| `cad_pct_gdp` | 2.0% | 2026-09 | 94d | manual | RBI, Developments in India's Balance of Payments, Q2 FY27, 1 December 2026 (US$19.2 billion; H1 1.4%) |
| `cpi_advanced_2025` | 2.5% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `cpi_advanced_2026` | 3.1% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `cpi_advanced_2027` | 2.7% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `cpi_emde_2025` | 5.2% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `cpi_emde_2026` | 5.7% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `cpi_emde_2027` | 5.1% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `cpi_world_2025` | 4.1% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `cpi_world_2026` | 4.7% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `cpi_world_2027` | 4.1% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `forex_reserves` | US$702bn | 2026-12-25 | 8d | manual | RBI Weekly Statistical Supplement, 1 January 2027, week ended 25 December 2026 |
| `gdp_advanced_2025` | 2.0% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_advanced_2026` | 2.1% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_advanced_2027` | 1.8% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `gdp_china_2025` | 5.0% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_china_2026` | 4.5% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_china_2027` | 4.0% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `gdp_emde_2025` | 4.5% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_emde_2026` | 3.7% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_emde_2027` | 4.4% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `gdp_euro_2025` | 1.2% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_euro_2026` | 1.1% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_euro_2027` | 1.2% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `gdp_india_2025` | 7.8% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_india_2026` | 7.0% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_india_2027` | 7.0% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `gdp_japan_2025` | 1.2% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_japan_2026` | 0.7% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_japan_2027` | 0.7% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `gdp_us_2025` | 2.3% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_us_2026` | 2.3% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_us_2027` | 2.3% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `gdp_world_2025` | 3.5% | 2025 | 63d | manual | IMF WEO 2026-10 |
| `gdp_world_2026` | 3.1% | 2026 | 63d | manual | IMF WEO 2026-10 |
| `gdp_world_2027` | 3.4% | 2027 | 63d | manual | IMF WEO 2026-10 |
| `india_10y_gsec` | 7.3% | 2026-12-29 | 4d | manual | Trading Economics, India 10-year government bond yield, close of 29 December 2026 (28 December 7.271%; 1 January 2027 7.333%) |
| `india_apparel_market_fy25` | 9.30 INR lakh cr | 2025-03 | 642d **OVER** **carried forward** | carried_forward | CareEdge Ratings, 'India's Apparel Retail Market to Touch ~Rs 16 Lakh Crore by FY30', 14 January 2026 |
| `india_apparel_market_fy30` | 16.00 INR lakh cr | 2026-01 | 336d **OVER** **carried forward** | carried_forward | CareEdge Ratings, 14 January 2026 (~INR 16 lakh cr, US$176-193 bn depending on the rupee rate assumed) |
| `india_container_traffic_cagr` | 8.00 % CAGR | 2026-03 | 277d **OVER** **carried forward** | carried_forward | Container traffic to grow 7-9% as major ports outpace, industry report 2026 |
| `india_cpi` | 6.2% | 2026-11 | 33d | manual | MoSPI CPI release for November 2026, 14 December 2026 (provisional; October 6.09%; food 9.04%) |
| `india_crude_steel_ytd` | 113.70 Mt | 2026-11 | 33d | manual | Ministry of Steel provisional data via DD News, 24 December 2026 |
| `india_freight_modal_share` | 65.0% | 2026-03 | 277d **OVER** **carried forward** | carried_forward | JSW Infrastructure investor presentation, August 2026, p.10 (road 65%, rail 27%, others 8%) |
| `india_gdp_fy_actual` | 7.7% | 2026-03 | 277d | manual | MoSPI, Provisional Estimates of Annual GDP for 2025-26, June 2026 (base 2022-23; FY25 7.1%; nominal GDP +8.9%) |
| `india_gdp_latest_q` | 7.9% | 2026-09 | 94d | manual | MoSPI/NSO, Quarterly Estimates of GDP, Q2 FY27, 30 November 2026, as reported by ETV Bharat (Q1 7.8%) |
| `india_gva_fy_actual` | 7.9% | 2026-03 | 277d | manual | MoSPI, Provisional Estimates of Annual GDP for 2025-26, June 2026 (real GVA at basic prices; FY25 7.3%) |
| `india_iip` | 2.8% | 2026-11 | 33d | manual | MoSPI IIP release for November 2026, 28 December 2026 (quick estimate; mining -4.7%, manufacturing +2.8%; April-November +7.1%, mining -2.5%) |
| `india_port_capacity_fy26` | 2,810.00 MTPA | 2026-03 | 277d **OVER** **carried forward** | carried_forward | JSW Infrastructure investor presentation, August 2026, p.10 |
| `india_steel_consump_ytd` | 113.50 Mt | 2026-11 | 33d | manual | Ministry of Steel provisional data via DD News, 24 December 2026 |
| `india_wpi` | 11.9% | 2026-11 | 33d | manual | Office of the Economic Adviser, WPI release for November 2026, 14 December 2026 (provisional), as reported by ETV Bharat (October 12.29%; fuel and power 31.22%) |
| `iron_ore_fc_2027` | 91.10 USD/dmt | 2026-12 | 2d | manual | S&P Global via SteelOrbis, 15 December 2026 |
| `iron_ore_price_62fe` | 88.11 USD/t | 2026-12-31 | 2d | manual | Trading Economics iron ore daily series, 31 December 2026 |
| `iron_ore_surplus_2027` | 23.00 Mt | 2026-12 | 2d | manual | S&P Global via SteelOrbis, 15 December 2026 |
| `jswinfra_share_all_india_fy26` | 7.3% | 2026-03 | 277d **OVER** **carried forward** | carried_forward | JSWINFRA FY26 cargo 122 MT (annual report p.12) over the ~1,664 MMT all-India total implied by APSEZ's FY26 disclosure (451.0 MMT = 27.1%) |
| `major_port_leaders_fy26` | 160.11 MMT | 2026-03 | 277d **OVER** **carried forward** | carried_forward | IBEF, major ports FY26 performance |
| `major_ports_cargo_fy26` | 915.17 MMT | 2026-03 | 277d **OVER** **carried forward** | carried_forward | Major ports handle record 915 million tonnes cargo in FY26, IBEF news, 2026 |
| `nmdc_output_9m_fy27` | 44.07 Mt | 2026-12 | 2d | manual | NMDC exchange filing of 1 January 2027, via Blacklitt |
| `nmdc_sales_9m_fy27` | 34.92 Mt | 2026-12 | 2d | manual | NMDC exchange filing of 1 January 2027, via Blacklitt |
| `rai_apparel_growth_aug26` | 10.0% | 2026-08 | 124d **carried forward** | carried_forward | RAI Business Survey Round 74, August 2026 (via IBEF / Economic Times, 24 September 2026); overall retail +10%, footwear +8% |
| `repo_rate` | 6.0% | 2026-12-04 | 29d | manual | RBI Monetary Policy Committee, 2-4 December 2026: raised 50 bp from 5.50%; rate confirmed on rbi.org.in, 2 January 2027 |
| `simandou_2027` | 64.90 Mt | 2026-12 | 2d | manual | S&P Global via SteelOrbis, 15 December 2026 |
| `steel_demand_india_2026` | 172.40 Mt | 2026-10 | 63d | manual | worldsteel Short Range Outlook, 12 October 2026 |
| `steel_demand_india_2027` | 186.20 Mt | 2026-10 | 63d | manual | worldsteel Short Range Outlook, 12 October 2026 |
| `steel_demand_world_2027` | 1,752.00 Mt | 2026-10 | 63d | manual | worldsteel Short Range Outlook, 12 October 2026 |
| `steel_growth_china_2027` | -1.0% | 2026-10 | 63d | manual | worldsteel Short Range Outlook, 12 October 2026 |
| `usdinr` | Rs 93.64 | 2026-12-29 | 4d | manual | FBIL/RBI reference rate published by NSE, 29 December 2026 (30 December 93.6496) |

## 6. NOT in this pack — go and get these

_Nothing refused._

Never attempted this run (no manual entry supplied):

- `fiscal_deficit_pct_gdp` — Union fiscal deficit · https://www.indiabudget.gov.in/
- `india_cpi_core` — India core CPI inflation, y-o-y · https://www.mospi.gov.in/cpi
- `india_gdp_per_capita` — India GDP per capita · https://www.mospi.gov.in/data

Carried forward from a previous run — re-read before quoting:

`apparel_tier2_plus_share_fy25`, `apsez_all_india_cargo_share_fy26`, `apsez_cargo_h1fy27`, `apsez_container_share_fy26`, `india_apparel_market_fy25`, `india_apparel_market_fy30`, `india_container_traffic_cagr`, `india_freight_modal_share`, `india_port_capacity_fy26`, `jswinfra_share_all_india_fy26`, `major_port_leaders_fy26`, `major_ports_cargo_fy26`, `rai_apparel_growth_aug26`

