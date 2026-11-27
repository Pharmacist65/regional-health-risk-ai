"""Refresh the US lens from current, definition-preserving CDC BRFSS series.

Downloads only aggregate estimates. Cached source files make offline rebuilds
possible; a SHA-256 ledger records the exact inputs. No CDI/BRFSS splicing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
import sys

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_regional_dataset import (
    STATE_NAMES, STATE_TO_REGION, _build_dashboard_payload, _forecast_records,
)
from src.access_data import US_STATE_FIPS_TO_CODE, _add_metric_burden

# Each key is a single current questionnaire definition, including its first year.
QUESTIONS = {
    "_CASTHM1": ("asthma", "Current asthma among adults", "RESP046"),
    "_RFHYPE6": ("hypertension", "High blood pressure among adults", "RESP046"),
    "CHCCOPD3": ("copd", "COPD among adults", "RESP046"),
    "DIABETE4": ("diabetes", "Diabetes among adults", "RESP046"),
    "ADDEPEV3": ("depression", "Depression among adults", "RESP046"),
    "_BMI5CAT": ("obesity", "Obesity among adults", "RESP039"),
}
CENSUS_URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/state/asrh/sc-est2025-alldata6.csv"


def download(url, path, *, params=None, ca_bundle=True):
    response = requests.get(url, params=params, timeout=90, verify=ca_bundle)
    response.raise_for_status()
    path.write_bytes(response.content)
    return response.url


def transform(adjusted, crude):
    keys = ["locationabbr", "questionid", "year", "responseid"]
    frames = []
    for records in (adjusted, crude):
        frame = pd.DataFrame(records)
        frame = frame[
            frame.locationabbr.isin(STATE_NAMES)
            & frame.break_out.eq("Overall") & frame.break_out_category.eq("Overall")
            & frame.apply(lambda r: r.questionid in QUESTIONS
                          and r.responseid == QUESTIONS[r.questionid][2], axis=1)
        ].copy()
        if frame.duplicated(keys).any():
            raise ValueError("Duplicate CDC estimate keys")
        frames.append(frame)
    selected = frames[0].merge(
        frames[1][keys + ["data_value", "confidence_limit_low", "confidence_limit_high"]],
        on=keys, how="left", validate="one_to_one", suffixes=("", "_crude"),
    )
    rows = []
    for r in selected.to_dict("records"):
        if pd.isna(r.get("data_value")):
            continue  # suppression is a gap, never a zero
        key, label, _ = QUESTIONS[r["questionid"]]
        point = r.get("geolocation") or {}
        row = dict(country="USA", area_code=r["locationabbr"], area_name=r["locationdesc"],
                   macro_region=STATE_TO_REGION[r["locationabbr"]],
                   latitude=float(point["latitude"]), longitude=float(point["longitude"]),
                   metric_key=key, metric_label=label, year=int(r["year"]), period=str(r["year"]),
                   unit="% age-adjusted prevalence", population="Adults aged 18+",
                   measure_type="BRFSS age-adjusted prevalence", source_id=r["questionid"],
                   source_name="CDC BRFSS Prevalence & Trends",
                   source_url="https://data.cdc.gov/d/d2rk-yvas")
        for target, field in {"value": "data_value", "lower_ci": "confidence_limit_low",
                              "upper_ci": "confidence_limit_high", "crude_value": "data_value_crude",
                              "crude_lower_ci": "confidence_limit_low_crude",
                              "crude_upper_ci": "confidence_limit_high_crude"}.items():
            row[target] = round(float(r[field]), 4) if pd.notna(r.get(field)) else None
        rows.append(row)
    output = pd.DataFrame(rows).sort_values(["area_code", "metric_key", "year"])
    if set(output.area_code) != set(STATE_NAMES):
        raise ValueError("Incomplete state coverage")
    if not output.value.between(0, 100).all():
        raise ValueError("Invalid prevalence")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/raw/us")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--ca-bundle", default=True)
    parser.add_argument("--extract-date", default=date.today().isoformat())
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    conditions = " OR ".join(f"(questionid='{q}' AND responseid='{v[2]}')" for q, v in QUESTIONS.items())
    params = {"$where": f"year >= 2019 AND break_out='Overall' AND break_out_category='Overall' AND ({conditions})",
              "$limit": 50000, "$order": "locationabbr,questionid,year"}
    inputs = []
    for name, url in [("adjusted.json", "https://data.cdc.gov/resource/d2rk-yvas.json"),
                      ("crude.json", "https://data.cdc.gov/resource/dttw-5yxu.json"),
                      ("population.csv", CENSUS_URL)]:
        path = args.cache / name
        prepared_url = requests.Request("GET", url, params=params if name.endswith("json") else None).prepare().url
        if not args.offline:
            download(url, path, params=params if name.endswith("json") else None, ca_bundle=args.ca_bundle)
        inputs.append({"file": name, "url": prepared_url, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    health = transform(json.loads((args.cache / "adjusted.json").read_text()),
                       json.loads((args.cache / "crude.json").read_text()))
    official = ROOT / "data/official"
    old = json.loads((ROOT / "docs/assets/regional_data.json").read_text())
    uk = pd.read_csv(official / "uk_regional_health_history.csv")
    forecasts = _forecast_records(pd.concat([uk, health], ignore_index=True))
    payload = _build_dashboard_payload(
        uk, health, pd.read_csv(official / "uk_regional_health_spending.csv"),
        pd.read_csv(official / "us_state_health_spending.csv"),
        pd.read_csv(official / "uk_health_index_history.csv"), forecasts, extract_date=args.extract_date,
    )
    population = pd.read_csv(args.cache / "population.csv")
    population = population[population.SUMLEV.eq(40) & population.SEX.eq(0) & population.ORIGIN.eq(0)]
    population["area_code"] = population.STATE.map(US_STATE_FIPS_TO_CODE)
    denominators = []
    for code, country in payload["countries"].items():
        previous = {e["area_code"]: e for e in old["countries"][code]["entities"]}
        for entity in country["entities"]:
            entity["access"] = previous[entity["area_code"]]["access"]
            if code == "UK":
                for key, metric in entity["metrics"].items():
                    metric["burden"] = previous[entity["area_code"]]["metrics"][key]["burden"]
                continue
            state_population = population[population.area_code.eq(entity["area_code"])]
            for metric in entity["metrics"].values():
                year = int(metric["latest_period"])
                column = f"POPESTIMATE{year}"
                if column not in state_population:
                    continue
                adults = int(state_population.loc[state_population.AGE.ge(18), column].sum())
                if adults <= 0:
                    raise ValueError("Missing adult denominator")
                _add_metric_burden({"metrics": {"selected": metric}}, pd.Series({
                    "burden_adult_population": adults, "burden_population_year": year}), "USA")
                denominators.append({"area_code": entity["area_code"], "metric_key": next(
                    k for k, m in entity["metrics"].items() if m is metric), "year": year, "adult_population": adults})
    # These sources and dates remain attached to the separate access snapshot.
    payload["meta"].update({k: v for k, v in old["meta"].items() if k not in payload["meta"]})
    payload["meta"]["regional_health_checked_at"] = args.extract_date
    payload["meta"]["access_extract_date"] = old["meta"].get("access_extract_date", "2026-08-13")
    payload["meta"]["regional_health_note"] = "US BRFSS observations extend to 2025; CA, MS and NV latest annual values are 2024 (hypertension 2023). England and access snapshots retain their own source periods."
    payload["meta"]["data_boundary"] = old["meta"]["data_boundary"]
    payload["sources"] = [s for s in old["sources"] if s["id"] != "us_cdc"] + [
        {"id": "us_brfss_adjusted", "url": "https://data.cdc.gov/d/d2rk-yvas"},
        {"id": "us_brfss_crude", "url": "https://data.cdc.gov/d/dttw-5yxu"}]
    health.to_csv(official / "us_state_health_history.csv", index=False)
    forecasts.to_csv(official / "regional_forecasts.csv", index=False)
    pd.DataFrame(denominators).to_csv(official / "us_burden_denominators.csv", index=False)
    (official / "us_refresh_manifest.json").write_text(json.dumps({
        "retrieved_at": args.extract_date, "inputs": inputs, "observations": len(health),
        "periods": health.groupby("metric_key").year.agg(["min", "max", "count"]).to_dict("index"),
        "note": "Single BRFSS question definition per series; no retired question backfill. CMS state expenditure remains 2020, the latest published state series verified separately."
    }, indent=2) + "\n")
    (ROOT / "docs/assets/regional_data.json").write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")
    print(f"Updated {len(health)} US observations across {health.area_code.nunique()} states/DC")


if __name__ == "__main__":
    main()
