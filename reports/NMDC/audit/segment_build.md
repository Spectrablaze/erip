# Segment revenue build — NMDC Ltd

*Base year FY26; strategy is APPROVED / AMBER*

Consolidated revenue is the sum of segment revenue, each built from its approved economic archetype on approved, cited drivers. The growth path below is DERIVED from that build — it is what financial-model's single revenue row consumes. Every figure traces back through segments[].rows to the drivers and their citations.

## Consolidated

| | FY26 | FY27 | FY28 | FY29 | FY30 | FY31 | FY32 | FY33 | FY34 | FY35 | FY36 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Revenue | 32,071 | 31,671 | 31,717 | 31,710 | 34,063 | 37,639 | 40,257 | 42,494 | 43,764 | 45,076 | 46,429 |
| **Derived growth %** | — | **-1.2** | **+0.1** | **-0.0** | **+7.4** | **+10.5** | **+7.0** | **+5.6** | **+3.0** | **+3.0** | **+3.0** |

This growth path is what `financial-model-assumptions` injects as `revenue_growth`, and what `financial-model`'s single revenue row executes.

## Iron Ore — production_realisation

`revenue = saleable production x realisation, where realisation is set by an external reference price the company does not control`

**Base-year tie-out:** calibrated — reported 24,723, rebuilt 24,723

> implied scale is a clean power of ten — a pure unit conversion

| Driver | FY26 | FY27 | FY28 | FY29 | FY30 | FY31 | FY32 | FY33 | FY34 | FY35 | FY36 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| production_volume | 50.2 | 51 | 54.5 | 57.5 | 61 | 65 | 68 | 70 | 70 | 70 | 70 |
| reference_price | 4.92e+03 | 5.46e+03 | 5.02e+03 | 4.69e+03 | 4.74e+03 | 4.89e+03 | 5.03e+03 | 5.18e+03 | 5.34e+03 | 5.5e+03 | 5.66e+03 |
| realisation_spread | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| net_realisation | 4.92e+03 | 5.46e+03 | 5.02e+03 | 4.69e+03 | 4.74e+03 | 4.89e+03 | 5.03e+03 | 5.18e+03 | 5.34e+03 | 5.5e+03 | 5.66e+03 |
| **Revenue** | **24,723** | **27,871** | **27,381** | **26,985** | **28,944** | **31,778** | **34,224** | **36,281** | **37,366** | **38,486** | **39,641** |
| Growth % | — | +12.7 | -1.8 | -1.4 | +7.3 | +9.8 | +7.7 | +6.0 | +3.0 | +3.0 | +3.0 |

## Pellets and Other — volume_price

`revenue = volume x average price`

**Base-year tie-out:** calibrated — reported 3,387, rebuilt 3,387

> implied scale is a clean power of ten — a pure unit conversion

| Driver | FY26 | FY27 | FY28 | FY29 | FY30 | FY31 | FY32 | FY33 | FY34 | FY35 | FY36 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| volume | 2.87 | 2.9 | 3.6 | 4.2 | 4.5 | 5 | 5 | 5 | 5 | 5 | 5 |
| price | 1.18e+04 | 1.31e+04 | 1.2e+04 | 1.13e+04 | 1.14e+04 | 1.17e+04 | 1.21e+04 | 1.24e+04 | 1.28e+04 | 1.32e+04 | 1.36e+04 |
| **Revenue** | **3,387** | **3,799** | **4,336** | **4,725** | **5,119** | **5,860** | **6,033** | **6,213** | **6,398** | **6,590** | **6,788** |
| Growth % | — | +12.2 | +14.1 | +9.0 | +8.3 | +14.5 | +3.0 | +3.0 | +3.0 | +3.0 | +3.0 |

## HR Coil Trading — generic_growth

`revenue = prior revenue x (1 + growth)`

**Base-year tie-out:** n/a

> generic_growth is anchored on reported base revenue by construction

| Driver | FY26 | FY27 | FY28 | FY29 | FY30 | FY31 | FY32 | FY33 | FY34 | FY35 | FY36 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| revenue_growth | 0 | -1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Revenue** | **3,961** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **0** |
| Growth % | — | -100.0 | — | — | — | — | — | — | — | — | — |
