# International country evidence

Retrieved **27 November 2026**. The international layer contains **70 countries,
14 indicators and 19,507 non-null observations**. Observation years span
2000–2025, depending on the indicator and country; retrieval in 2026 does not
mean the observations describe 2026.

## Geography

There are 45 European countries, 22 MENA countries including Türkiye, plus
Canada, Japan and a US national reference. Membership is explicit in
`scripts/build_international_dataset.py`. Europe and MENA are navigation groups,
not weighted regional estimates or universal political classifications. The
country selector also covers small countries absent from the simplified map.
Canada and Japan are national observations, not provinces or prefectures.

## Sources and latest observed periods

The [World Bank Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures)
supplies the World Development Indicators snapshot, with original publisher,
indicator definitions and source notes preserved in the downloadable JSON.
The source release reports an update of 11 November 2026.

| Indicator | Latest year anywhere in the selected panel | Source |
| --- | --- | --- |
| Population | 2025 | UN/national statistical agencies via WDI |
| Life expectancy | 2024 | UN/national statistics/Eurostat via WDI |
| Diabetes, ages 20–79 | 2024 | [IDF Diabetes Atlas via WDI](https://data.worldbank.org/indicator/SH.STA.DIAB.ZS) |
| Probability of death, ages 30–70, from four major NCDs | 2021 | [WHO via WDI](https://data.worldbank.org/indicator/SH.DYN.NCOM.ZS) |
| Health expenditure per capita, nominal USD and PPP | 2024 | [WHO GHED via WDI](https://data.worldbank.org/indicator/SH.XPD.CHEX.PC.CD) |
| Health expenditure / GDP and out-of-pocket share | 2024 | WHO GHED via WDI |
| Physicians, nurses/midwives and hospital beds per 1,000 | 2023 | WHO/national reporting via WDI |
| UHC service coverage index | 2023 | [WHO/World Bank revised series SH_UHC_SCI](https://data.worldbank.org/indicator/SH_UHC_SCI) |
| Current tobacco use, age standardized, ages 15+ | 2024 | WHO estimates via WDI |
| Population-weighted PM2.5 exposure | 2023 | Source model documented in WDI metadata |

These are panel maxima, not a promise of that year for every country. The rotating main globe displays supported countries directly. The top data-view
selector switches between US states, England regions, Europe, MENA, Canada, Japan
and all countries. Country clicks update the same globe and indicator controls. The UI
shows the selected country's latest observation, selected comparison year,
same-year coverage and missing countries. A lag exceeding three years is
flagged; this is a descriptive freshness threshold, not a validity judgement.

## Comparability

Comparisons use the **same indicator and year**, with no forward fill,
interpolation or synthetic gap filling. Null source values remain absent
observations and display as missing; zero remains a legitimate value.
International diabetes estimates are distinct from US diagnosed adult BRFSS
prevalence and England QOF register prevalence. Sparse IDF editions are shown
as points with no connected annual trend or forecast.

Current UHC series `SH_UHC_SCI` replaces the retired
`SH.UHC.SRVS.CV.XD`; their histories are not spliced. Workforce and bed coverage
can still vary by national definition. Nominal USD is affected by exchange
rates; PPP values are current international dollars, not constant-price series.
NCD mortality is a probability over ages 30–70, not annual disease prevalence.
There is no composite international risk score or causal interpretation.

## Audit and rebuild

`data/official/international_health_history.csv` contains the normalized
observations; `international_coverage.csv` reports availability and lag.
`international_manifest.json` stores exact API URLs, source update dates,
response counts and SHA-256 hashes of every raw response. Full source notes and
observation status flags are retained in `docs/assets/international_data.json`.
Raw responses are cached in ignored `data/raw/international/`.

```bash
python scripts/build_international_dataset.py --extract-date YYYY-MM-DD
# Reproduce the downloaded snapshot without network access:
python scripts/build_international_dataset.py --offline --extract-date YYYY-MM-DD
```

The UI exports every observed indicator/history in the selected group as CSV,
with source URLs and retrieval date. The full JSON is also downloadable. Source
metadata labels these WDI indicators CC BY 4.0; original publisher conditions
remain authoritative.

## US update

The regional US lens now uses official [BRFSS age-adjusted](https://data.cdc.gov/d/d2rk-yvas)
and [crude prevalence](https://data.cdc.gov/d/dttw-5yxu), with current question IDs
kept stable inside each series. Latest observations are 2025 in 48 states/DC.
California, Mississippi and Nevada end in 2024, or 2023 for hypertension.
COPD starts in 2021 under `CHCCOPD3`, hypertension in 2021 under `_RFHYPE6`;
the other selected question IDs start in 2019. Previous CDI histories are
replaced, not appended to another definition. Missing state-years remain gaps.
Peer distributions read the selected state's observation year for every peer.

The burden estimate multiplies crude prevalence by same-year Census Vintage
2025 adult resident population. Age-adjusted rates are never multiplied by
population. Census residents are an approximation to the BRFSS civilian,
noninstitutionalized population, so these are planning estimates, not cases.
The interval propagates prevalence uncertainty only, not population uncertainty.
Per-metric denominators are recorded in `us_burden_denominators.csv`.

```bash
python scripts/refresh_us_health.py --extract-date YYYY-MM-DD
```

The US care directories retain their August 2026 snapshot. CMS state-of-residence
health expenditure still ends in 2020: the official ZIP was checked and still
contains the 2020 state release. New national spending through 2024 is in the
international view and is not substituted for state spending. OHID regional QOF
was re-downloaded on 27 November 2026 and still ends in 2024/25 under these seven
definitions; selected values were unchanged. Newer NHS national/administrative
region publications are not silently substituted for English statistical regions.
