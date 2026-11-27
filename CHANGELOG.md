# 2026-11-27

- Replaced US CDI health series with current, definition-preserving BRFSS histories through 2025 where published; recomputed forecasts and same-year crude burden.
- Added 70-country WDI evidence layer with 14 indicators, 19,507 observations, source metadata, gap/lag reporting, same-year comparisons, map and CSV export.
- Rechecked OHID statistical-region QOF and CMS state spending; retained actual latest published periods.
- Added download/rebuild scripts, source hashes, denominator audit and regression checks.

# Changelog

All notable changes to this portfolio MVP are documented here.

This project follows a lightweight release-note format rather than strict semantic versioning because it is a portfolio demonstration, not a production package.

## Unreleased

### Added

- Case study document covering product decisions, trade-offs, safety boundaries and interview narrative.
- Data quality report layer for aggregate input validation summaries in code, dashboard and docs.
- Static England/USA regional evidence explorer with a dotted WebGL atlas and local canvas fallback.
- Generalised Natural Earth, US Census and ONS display geography with provenance and integrity tests.
- Official aggregate England health, ONS context and HM Treasury spending histories.
- Official aggregate US state health and CMS spending histories.
- Transparent two-period recent-window OLS forecasts with rolling diagnostics and bounded exploratory intervals.
- Evidence-linked contribution hypotheses with explicit non-causal guardrails.
- Source, comparability, forecasting and official-data provenance documentation.
- Data-integrity tests for geography coverage, duplicate keys, value bounds, spending periods and forecast horizons.
- A 28-second 1280x720 product walkthrough and social-sharing preview asset.
- ONS and Census population denominators with exact England QOF register burden
  and modelled US adult burden intervals.
- Area-specific hospital, primary-care and pharmacy directories sourced from
  CQC, NHSBSA, CMS, HRSA and NPPES.
- Population-normalized care-capacity comparisons, pharmacy/emergency operating
  context and US primary-care shortage signals.
- Lazy-loaded facility payloads, directory search and access-layer integrity
  tests across all 60 geographies.

### Changed

- Expanded the portfolio architecture while preserving the synthetic Streamlit MVP as a separate review path.
- Added `openpyxl` for reproducible transformation of official ONS, HM Treasury and CMS workbooks.
- Replaced centroid markers with boundary-aware country, US-state and England-region hover and selection.
- Made selected indicator and spending coverage periods explicit in the live interface and forecast notes.
- Documented publisher freshness and the rule against stitching incompatible archived releases.
- Expanded the static explorer from disease history into a burden, capacity and
  access planning view while retaining source-specific definitions.

## v0.1.0 - 2026-05-20

First public portfolio MVP release.

### Added

- Live Streamlit dashboard deployment.
- Synthetic aggregate prescribing dataset with four medication classes:
  - NSAID
  - Antihypertensive
  - Lipid-lowering
  - Antidiabetic
- Synthetic public-health indicator dataset for area-level context.
- Streamlit dashboard with:
  - disclaimer and safe-use boundary
  - regional prevention-prioritisation ranking
  - geographic map view
  - risk-tier and primary-planning-signal map colouring
  - selected-area medication-class trend
  - score component breakdown
  - public-health indicator snapshot
  - non-clinical regional Markdown report export
- Transparent weighted composite scoring method.
- Primary planning-signal explanation layer for map and area review.
- Connector stubs for future OpenPrescribing-style and OHID/Fingertips-style aggregate data.
- Data validation checks for aggregate prescribing and public-health inputs.
- Test suite covering connector, validation, scoring, reporting and planning-signal logic.
- GitHub Actions workflow for pytest.
- Documentation set:
  - model card
  - architecture overview
  - scoring methodology
  - data governance notes
  - bias review template
  - ethics and privacy statement
  - deployment notes
  - portfolio pitch
  - demo walkthrough

### Safety boundaries

- Uses synthetic aggregate data by default.
- Does not process patient-level records.
- Does not provide diagnosis, treatment advice, dosing advice, supplement advice or prescribing recommendations.
- Does not claim NHS affiliation, endorsement or approval.
- Frames outputs as public-health planning signals for portfolio demonstration only.

### Known limitations

- Synthetic data cannot support real conclusions about named regions.
- The composite score is illustrative and not clinically validated.
- Connector functions do not make live API calls by default.
- The app does not include production authentication, audit logging, monitoring or deployment governance controls.

### Next candidates

- Optional local downloaded aggregate open-data mapping examples.
- More formal data-quality report output.
- Weight sensitivity analysis.
- GitHub release page with packaged release notes.
