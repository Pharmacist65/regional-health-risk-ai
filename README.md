# Regional Preventive Health Analytics

**Updated 27 November 2026:** US BRFSS disease histories now extend to 2025 where published. Added country lenses directly to the main interactive 3D globe: **70 countries, 14 indicators, 19,507 observations**, covering Europe, MENA, Canada and Japan, plus a US national reference. Source dates, same-year comparisons, missingness, CSV export and provenance are visible. [International methodology](docs/international_methodology.md).

[![Tests](https://github.com/Pharmacist65/regional-health-risk-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/Pharmacist65/regional-health-risk-ai/actions/workflows/tests.yml)

A decision-oriented public-health analytics portfolio with two review paths:
an official England/USA regional evidence explorer and a synthetic Streamlit
prevention-planning MVP. The official explorer connects disease burden,
population, spending and healthcare access in one auditable regional view.

> Not affiliated with the NHS, CDC, CMS or any government agency. Not medical
> advice. No patient-level data. Forecasts are exploratory and contribution
> hypotheses are not causal findings.

[Open the live England/USA regional explorer](https://pharmacist65.github.io/regional-health-risk-ai/)
| [Watch the 107-second globe walkthrough](https://pharmacist65.github.io/regional-health-risk-ai/media/regional-health-atlas-motion-v2.mp4)

[![Regional signal atlas showing California adult obesity signals](docs/images/social_preview.jpg)](https://pharmacist65.github.io/regional-health-risk-ai/)

## Regional evidence explorer

The static GitHub Pages explorer provides:

- separate England and United States analytical views
- nine English statistical regions and all 50 US states plus District of Columbia
- official historical prevalence indicators with source definitions
- recorded or modelled population burden beside each selected prevalence rate
- official population estimates and healthcare capacity per 100,000 residents
- searchable hospital, primary-care and pharmacy directories for every area
- US primary-care shortage designations and selected operating-context signals
- nominal health-spending history in the source currency
- same-country peer distributions and selected-area trajectories
- transparent two-period recent-trend forecasts with diagnostics and an 80% exploratory band
- evidence-linked contribution hypotheses framed as questions for further research
- an interactive dotted WebGL globe with country, US state and England-region
  boundary hit testing plus a local dotted-canvas fallback

Run it from the repository root:

```bash
python -m http.server 8765 --directory docs
```

Then open [http://127.0.0.1:8765/](http://127.0.0.1:8765/). A web server is
required because the page loads its versioned JSON data bundle with `fetch()`.

The static app is published from the `docs/` directory at:

`https://pharmacist65.github.io/regional-health-risk-ai/`

## Data coverage

| View | Health history | Population and burden | Healthcare access | Spending history |
| --- | --- | --- | --- | --- |
| England | OHID/NHS England QOF registered prevalence, indicator-dependent 2012/13-2024/25 | ONS mid-2024 population; exact QOF register count and denominator | CQC hospital and Doctors/GP locations; NHSBSA community/LPS pharmacies | HM Treasury identifiable health expenditure per head, 2020/21-2024/25 |
| United States | CDC BRFSS age-adjusted adult prevalence, question-dependent 2019–2025 | Census Vintage 2025 population; latest crude prevalence applied to same-year 2023/2024/2025 adult population | CMS hospitals; HRSA health centers and primary-care HPSAs; active NPPES community/retail pharmacy organizations | CMS all-payer personal health care expenditure per capita, 1991-2020 |

US health, OHID regional health and CMS state spending were rechecked on 2026-11-27; access directories retain the 2026-08-13 snapshot.
The explorer uses every available observation for each selected current
indicator definition. It does not splice retired definitions or revised rolling
releases into one apparently continuous series.

The England and US health measures differ in denominator and method. Rankings
are therefore limited to the selected country and measure. Spending definitions,
currencies and periods also differ and are never ranked across countries.

The compact source snapshot, field definitions and rebuild command are in
[data/official/README.md](data/official/README.md). Research decisions and
comparability limits are in [docs/research_sources.md](docs/research_sources.md).

## Forecasting position

`src/regional_forecasting.py` fits ordinary least squares to at most the six most
recent observations and projects two periods. Every result preserves its
training window, slope, R-squared, rolling-origin MAE/sMAPE and bounded
residual-variation interval. Series with fewer than four observations are not
forecast.

This is an auditable portfolio baseline, not a clinical or budget prediction.
See [docs/forecasting_methodology.md](docs/forecasting_methodology.md).

## Contribution hypotheses

`src/regional_hypotheses.py` maps selected indicators to evidence-linked
investigation prompts such as age structure, detection, smoking history,
occupational exposure, obesity, activity, deprivation, screening and access.
The interface explicitly avoids claiming that any prompt explains an observed
regional pattern.

## Streamlit demo

[Open the existing Streamlit dashboard](https://regional-health-risk-ai-ikqhu3ynfpabw2emgxg6br.streamlit.app/)

The Streamlit path remains a reproducible synthetic-data product demonstration:
aggregate prescribing analytics, transparent prevention-prioritisation scoring,
map exploration and selected-area report export. The values are synthetic and
must not be interpreted as evidence about named places.

![Dashboard overview](docs/images/dashboard_overview.jpg)

![Regional report generator](docs/images/regional_report.jpg)

## Architecture

```text
Official health + spending        Population + care directories       Synthetic demo CSVs
OHID / ONS / HMT / CDC / CMS      ONS / CQC / NHSBSA / Census /       prescribing / context
              |                    CMS / HRSA / NPPES                         |
              v                              |                               v
 scripts/build_regional_dataset.py           v                      connectors + validation
              |                    scripts/build_access_dataset.py           |
              +------------------------------+                               v
                             |                                      transparent score
                             v                                              |
                  compact regional JSON +                                  v
                  lazy facility snapshots                          Streamlit dashboard
                             |
                             v
                  static HTML evidence explorer
```

The official-data builders read local source downloads and require no
credentials. Health outputs are aggregate; facility payloads contain a restricted
set of public organization/location fields. The Streamlit runtime continues to
use synthetic CSVs by default.

## Repository structure

```text
app/
  streamlit_app.py                 # synthetic-data interactive MVP
data/
  official/                        # compact official aggregate outputs + provenance
docs/
  index.html                       # static England/USA evidence explorer
  assets/                          # dashboard UI, regional JSON and facility snapshots
scripts/
  build_regional_dataset.py        # offline official-source transform
  build_access_dataset.py          # population, burden and care-access transform
  download_nppes_pharmacies.py     # bounded official NPPES snapshot client
  build_globe_geography.py         # public display-boundary transform
src/
  access_data.py                   # access definitions, normalization and payload build
  connectors.py                    # synthetic/open-data connector boundary
  open_data_mapping.py             # local aggregate schema mapping helpers
  regional_forecasting.py          # auditable short-horizon OLS baseline
  regional_hypotheses.py           # evidence-linked research prompts
  risk_model.py                    # synthetic MVP feature and score layer
  validation.py                    # aggregate input validation
tests/                              # model, mapping, governance and data checks
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

Run the Streamlit MVP:

```bash
streamlit run app/streamlit_app.py
```

Run the static explorer:

```bash
python -m http.server 8765 --directory docs
```

## Documentation

- [Architecture](docs/architecture.md)
- [Data governance](docs/data_governance.md)
- [Research sources and comparability](docs/research_sources.md)
- [Forecasting methodology](docs/forecasting_methodology.md)
- [Model card](docs/model_card.md)
- [Scoring methodology](docs/scoring_methodology.md)
- [Ethics and privacy](docs/ethics_privacy.md)
- [Bias review template](docs/bias_review_template.md)
- [Case study](docs/case_study.md)
- [Deployment](docs/deployment.md)
- [Changelog](CHANGELOG.md)

## Ethical boundaries

The project may support portfolio review and exploratory population-health
planning research. It must not be used for diagnosis, triage, treatment advice,
prescribing decisions, individual risk prediction or automated resource
allocation. Regional values can reflect age, detection, coding, denominator,
survey and service differences as well as underlying health patterns.

## Roadmap

- [x] Offline aggregate OpenPrescribing/OHID mapping helpers
- [x] Official England and US regional source snapshot
- [x] Historical health and spending views
- [x] Transparent short-horizon forecast with rolling diagnostics
- [x] Evidence-linked, non-causal investigation prompts
- [x] Population burden, care-capacity comparisons and regional facility directories
- [x] US primary-care shortage and England pharmacy operating-context signals
- [x] Static GitHub Pages-compatible explorer
- [ ] Add Scotland, Wales and Northern Ireland only through definition-preserving views
- [ ] Add inflation-adjusted spending alongside nominal values
- [ ] Compare OLS with naive, drift and hierarchical baselines
- [x] Publish the static explorer after visual and governance review
