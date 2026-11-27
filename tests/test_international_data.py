import json
from pathlib import Path

import pandas as pd
import pytest

from scripts.build_international_dataset import GROUPS, INDICATORS
from src.access_data import _add_metric_burden

ROOT = Path(__file__).resolve().parents[1]


def test_country_panel_is_complete_unique_and_preserves_real_years():
    data = json.loads((ROOT / "docs/assets/international_data.json").read_text())
    frame = pd.read_csv(ROOT / "data/official/international_health_history.csv")
    expected = {c for members in GROUPS.values() for c in members}
    assert len(expected) == sum(map(len, GROUPS.values())) == 70
    assert {e["code"] for e in data["entities"]} == expected
    assert set(data["indicators"]) == set(INDICATORS)
    assert len(frame) == data["meta"]["observation_count"] == 19507
    assert not frame.duplicated(["country_code", "indicator_code", "year"]).any()
    assert frame.value.notna().all()
    assert frame.year.between(2000, 2026).all()
    assert frame.source_url.str.startswith("https://data.worldbank.org/indicator/").all()
    for entity in data["entities"]:
        for indicator, metric in entity["metrics"].items():
            expected_rows = frame[(frame.country_code == entity["code"]) & (frame.indicator_code == indicator)]
            assert len(metric["history"]) == len(expected_rows)
            assert [p["year"] for p in metric["history"]] == expected_rows.year.tolist()
            assert [p["value"] for p in metric["history"]] == pytest.approx(expected_rows.value.tolist())
            assert metric["latest"] == (metric["history"][-1] if metric["history"] else None)


def test_coverage_reports_missing_and_stale_countries():
    data = json.loads((ROOT / "docs/assets/international_data.json").read_text())
    for row in data["coverage"]:
        points = [e["metrics"][row["indicator_code"]]["latest"] for e in data["entities"] if e["group"] == row["group"]]
        present = [p for p in points if p]
        assert row["countries"] == len(points)
        assert row["missing"] == sum(p is None for p in points)
        assert row["with_data"] == len(present)
        assert row["older_than_3_years"] == sum(2026 - p["year"] > 3 for p in present)
    assert any(row["missing"] > 0 for row in data["coverage"])
    assert "SH_UHC_SCI" in data["indicators"]
    assert "SH.UHC.SRVS.CV.XD" not in data["indicators"]


def test_provenance_has_raw_hashes_and_underlying_methodology():
    manifest = json.loads((ROOT / "data/official/international_manifest.json").read_text())
    assert manifest["retrieved_at"] == "2026-11-27"
    assert len(manifest["inputs"]) == 29
    assert all(len(i["sha256"]) == 64 and i["url"].startswith("https://api.worldbank.org/") for i in manifest["inputs"])
    payload = json.loads((ROOT / "docs/assets/international_data.json").read_text())
    assert all(m["source_note"] and m["source_name"] for m in payload["indicators"].values())


def test_us_latest_years_and_burden_denominators_match_snapshot():
    data = json.loads((ROOT / "docs/assets/regional_data.json").read_text())
    denominators = pd.read_csv(ROOT / "data/official/us_burden_denominators.csv").set_index(["area_code", "metric_key"])
    for entity in data["countries"]["USA"]["entities"]:
        for key, metric in entity["metrics"].items():
            year = int(metric["latest_period"])
            expected = (2023 if key == "hypertension" else 2024) if entity["area_code"] in {"CA", "MS", "NV"} else 2025
            assert year == expected
            denominator = denominators.loc[(entity["area_code"], key)]
            assert denominator.year == metric["burden"]["population_year"] == year
            assert denominator.adult_population == metric["burden"]["denominator"]
            assert len({p["year"] for p in metric["history"]}) == len(metric["history"])
            assert metric["source_id"] in {"DIABETE4", "CHCCOPD3", "ADDEPEV3", "_CASTHM1", "_RFHYPE6", "_BMI5CAT"}


def test_burden_rejects_mismatched_population_year():
    metric = {"latest_period": "2025", "latest_crude_value": 12, "burden": {"value": 99}}
    _add_metric_burden({"metrics": {"diabetes": metric}}, pd.Series({
        "burden_population_year": 2023, "burden_adult_population": 1000}), "USA")
    assert "burden" not in metric
