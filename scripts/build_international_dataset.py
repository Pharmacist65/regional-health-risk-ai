"""Download and validate a country-level WDI health panel, retaining real years.

Use --offline to reproduce from the raw cache. No interpolation, forward fill,
synthetic observations, aggregate regions, or mixed-definition risk score.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import time

import requests

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "Europe": "ALB AND AUT BLR BEL BIH BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN ISL IRL ITA XKX LVA LIE LTU LUX MLT MDA MCO MNE NLD MKD NOR POL PRT ROU RUS SMR SRB SVK SVN ESP SWE CHE UKR GBR".split(),
    "MENA": "DZA BHR DJI EGY IRN IRQ ISR JOR KWT LBN LBY MRT MAR OMN PSE QAT SAU SYR TUN ARE YEM".split(),
    "Canada": ["CAN"], "Japan": ["JPN"], "United States": ["USA"],
}
# Explicit analytical membership, not a claim of one universal MENA definition.
# Cyprus is in Europe; Türkiye is in MENA for this project's navigation.
GROUPS["MENA"].append("TUR")
INDICATORS = {
    "SP.POP.TOTL": ("Population", "people", "Population", "Resident population; all ages.", 0, None),
    "SP.DYN.LE00.IN": ("Life expectancy", "years", "Outcomes", "Period life expectancy at birth; both sexes.", 0, 120),
    "SH.STA.DIAB.ZS": ("Diabetes prevalence", "% ages 20–79", "Disease", "IDF estimated prevalence among adults aged 20–79; not QOF or BRFSS diagnosed prevalence. Sparse editions are not an annual trend.", 0, 100),
    "SH.DYN.NCOM.ZS": ("Premature NCD mortality", "% probability", "Disease", "Probability of dying between exact ages 30 and 70 from cardiovascular disease, cancer, diabetes or chronic respiratory disease; WHO estimates.", 0, 100),
    "SH.XPD.CHEX.PC.CD": ("Health spending per capita", "current US$", "Spending", "Current health expenditure per capita; nominal US dollars, sensitive to exchange rates.", 0, None),
    "SH.XPD.CHEX.PP.CD": ("Health spending, PPP", "current international $", "Spending", "Current health expenditure per capita at purchasing power parity; current international dollars, not inflation adjusted.", 0, None),
    "SH.XPD.CHEX.GD.ZS": ("Health spending / GDP", "% of GDP", "Spending", "Current health expenditure as a share of gross domestic product.", 0, 100),
    "SH.XPD.OOPC.CH.ZS": ("Out-of-pocket spending", "% of health expenditure", "Spending", "Household out-of-pocket payments as a share of current health expenditure; not an individual cost estimate.", 0, 100),
    "SH.MED.PHYS.ZS": ("Physicians", "per 1,000 people", "Capacity", "Physicians per 1,000 residents; country reporting and workforce definitions can differ.", 0, None),
    "SH.MED.NUMW.P3": ("Nurses and midwives", "per 1,000 people", "Capacity", "Nursing and midwifery personnel per 1,000 residents; source definitions and reporting years vary.", 0, None),
    "SH.MED.BEDS.ZS": ("Hospital beds", "per 1,000 people", "Capacity", "Hospital beds per 1,000 people; ownership, setting and reporting coverage can differ.", 0, None),
    "SH_UHC_SCI": ("UHC service coverage", "index 0–100", "Access", "WHO/World Bank UHC service coverage index, current revised definition (SH_UHC_SCI); not spliced with retired SH.UHC.SRVS.CV.XD. Not a financial protection or patient-level access score.", 0, 100),
    "SH.PRV.SMOK": ("Tobacco use", "% ages 15+", "Risk factors", "Age-standardized prevalence of current tobacco use, ages 15+, both sexes; modelled WHO estimates.", 0, 100),
    "EN.ATM.PM25.MC.M3": ("PM2.5 exposure", "µg/m³", "Risk factors", "Population-weighted mean annual exposure to ambient fine particulate air pollution; modelled estimates.", 0, None),
}


def get_json(url, path, *, offline=False, ca_bundle=True):
    if not offline:
        for attempt in range(4):
            try:
                response = requests.get(url, timeout=(15, 75), verify=ca_bundle)
                response.raise_for_status()
                result = response.json()
                if not isinstance(result, list) or len(result) != 2 or not isinstance(result[1], list):
                    raise ValueError(f"Invalid WDI response: {url}")
                if int(result[0]["pages"]) != 1:
                    raise ValueError("Unexpected pagination; refusing a truncated snapshot")
                path.write_bytes(response.content)
                break
            except (requests.RequestException, ValueError):
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
    result = json.loads(path.read_text())
    return result, {"file": path.name, "url": url, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "last_updated": result[0].get("lastupdated"), "total": result[0]["total"]}


def build(cache, *, offline, ca_bundle, extract_date):
    cache.mkdir(parents=True, exist_ok=True)
    codes = sorted({c for countries in GROUPS.values() for c in countries})
    inputs = []
    country_data, provenance = get_json("https://api.worldbank.org/v2/country?format=json&per_page=400",
                                         cache / "countries.json", offline=offline, ca_bundle=ca_bundle)
    inputs.append(provenance)
    registry = {r["id"]: r for r in country_data[1] if r["id"] in codes and r["region"]["id"] != "NA"}
    if set(registry) != set(codes):
        raise ValueError(f"Missing country metadata: {set(codes) - set(registry)}")
    metrics, rows = {}, []

    def fetch_indicator(code):
        data_url = (f"https://api.worldbank.org/v2/country/{';'.join(codes)}/indicator/{code}"
                    f"?format=json&per_page=20000&date=2000:{extract_date[:4]}&source=2")
        observations, data_source = get_json(data_url, cache / f"{code}.json", offline=offline, ca_bundle=ca_bundle)
        metadata, meta_source = get_json(f"https://api.worldbank.org/v2/indicator/{code}?format=json&source=2",
                                        cache / f"{code}.metadata.json", offline=offline, ca_bundle=ca_bundle)
        return code, observations, metadata, data_source, meta_source

    with ThreadPoolExecutor(max_workers=4) as executor:
        for code, observations, metadata, data_source, meta_source in executor.map(fetch_indicator, INDICATORS):
            label, unit, category, definition, minimum, maximum = INDICATORS[code]
            meta = metadata[1][0]
            metrics[code] = dict(label=label, unit=unit, category=category, definition=definition,
                                 source_name=meta["sourceOrganization"], source_note=meta["sourceNote"],
                                 source_url=f"https://data.worldbank.org/indicator/{code}",
                                 api_last_updated=observations[0].get("lastupdated"),
                                 licence="CC BY 4.0; confirm underlying publisher terms")
            inputs.extend([data_source, meta_source])
            seen = set()
            for r in observations[1]:
                if r["value"] is None:
                    continue
                key = (r["countryiso3code"], code, int(r["date"]))
                if key in seen or key[0] not in registry:
                    raise ValueError(f"Invalid or duplicate key: {key}")
                seen.add(key)
                value = float(r["value"])
                if not math.isfinite(value) or value < minimum or (maximum is not None and value > maximum):
                    raise ValueError(f"Invalid observation: {key} = {value}")
                rows.append(dict(country_code=key[0], country_name=registry[key[0]]["name"],
                                 group=next(g for g, members in GROUPS.items() if key[0] in members),
                                 indicator_code=code, year=key[2], value=value, unit=unit,
                                 observation_status=r.get("obs_status", ""), source_url=metrics[code]["source_url"]))
    rows.sort(key=lambda r: (r["country_code"], r["indicator_code"], r["year"]))
    entities = []
    for code in codes:
        source = registry[code]
        entity = dict(code=code, name=source["name"], group=next(g for g, members in GROUPS.items() if code in members),
                      latitude=float(source["latitude"]) if source["latitude"] else None,
                      longitude=float(source["longitude"]) if source["longitude"] else None, metrics={})
        for indicator in metrics:
            history = [{"year": r["year"], "value": r["value"], "status": r["observation_status"]}
                       for r in rows if r["country_code"] == code and r["indicator_code"] == indicator]
            entity["metrics"][indicator] = {"history": history, "latest": history[-1] if history else None}
        entities.append(entity)
    coverage = []
    current_year = int(extract_date[:4])
    for group, members in GROUPS.items():
        for indicator in metrics:
            latest = [e["metrics"][indicator]["latest"] for e in entities if e["code"] in members]
            present = [p for p in latest if p is not None]
            coverage.append(dict(group=group, indicator_code=indicator, countries=len(members),
                                 with_data=len(present), missing=len(latest) - len(present),
                                 older_than_3_years=sum(current_year-p["year"] > 3 for p in present),
                                 earliest_latest_year=min((p["year"] for p in present), default=None),
                                 latest_year=max((p["year"] for p in present), default=None)))
    payload = dict(meta=dict(retrieved_at=extract_date, observation_window=f"2000–{current_year}",
                            country_count=len(entities), observation_count=len(rows),
                            geography_level="country", publisher="World Bank World Development Indicators; underlying WHO, IDF and national sources",
                            boundary="Official aggregate country data; source-specific estimates and reporting lags. No patient records. No interpolation or synthetic gap filling.",
                            comparability="Compare the same indicator and observation year. National workforce coverage and estimation methods vary. IDF diabetes estimates are separate from England QOF and US BRFSS.",
                            group_note="Europe and MENA membership is explicitly listed in the build script; Türkiye is included in MENA, Cyprus in Europe. Groups are navigation filters, not pooled regional estimates."),
                   groups=GROUPS, indicators=metrics, entities=sorted(entities, key=lambda e:e["name"]), coverage=coverage)
    official = ROOT / "data/official"
    for name, records in [("international_health_history.csv", rows), ("international_coverage.csv", coverage)]:
        with (official / name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader(); writer.writerows(records)
    (ROOT / "docs/assets/international_data.json").write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
    (official / "international_manifest.json").write_text(json.dumps({"retrieved_at": extract_date, "inputs": inputs,
        "country_count":len(entities), "observation_count":len(rows), "indicator_count":len(metrics)}, indent=2) + "\n")
    print(f"Built {len(rows)} observations, {len(entities)} countries, {len(metrics)} indicators", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/raw/international")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--ca-bundle", default=True)
    parser.add_argument("--extract-date", default=date.today().isoformat())
    args = parser.parse_args()
    build(args.cache, offline=args.offline, ca_bundle=args.ca_bundle, extract_date=args.extract_date)
