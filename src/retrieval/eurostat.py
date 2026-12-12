"""Download Eurostat JSON-stat observations without fabricating failed data."""
from __future__ import annotations
import json, time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
import requests

ROOT = Path(__file__).resolve().parents[2]
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
# Dataset IDs are official Eurostat codes, confirmed against Eurostat metadata pages.
DATASETS = {
    "demo_pjanbroad": {"description": "Population on 1 January by broad age group and sex", "params": {"geo": ["AT", "DE", "CH", "EU27_2020"], "sex": ["T"], "age": ["TOTAL", "Y_LT15", "Y15-64", "Y_GE65"]}},
    "une_rt_a": {"description": "Unemployment rates by sex, age and citizenship", "params": {"geo": ["AT", "DE", "CH", "EU27_2020"], "sex": ["T"], "age": ["Y15-74"], "unit": ["PC_ACT"]}},
    "lfsi_emp_a": {"description": "Employment rates by sex, age and citizenship", "params": {"geo": ["AT", "DE", "CH", "EU27_2020"], "sex": ["T"], "age": ["Y20-64"]}},
    "jvs_a_rate_r2": {"description": "Job vacancy rates by NACE Rev. 2 activity", "params": {"geo": ["AT", "DE", "CH", "EU27_2020"]}},
    "edat_lfse_03": {"description": "Population by educational attainment level, sex, age and labour status", "params": {"geo": ["AT", "DE", "CH", "EU27_2020"], "sex": ["T"], "age": ["Y25-64"]}},
    "nama_10_gdp": {"description": "GDP and main components", "params": {"geo": ["AT", "DE", "CH", "EU27_2020"], "na_item": ["B1GQ"], "unit": ["CLV10_MEUR"]}},
}


def fetch(dataset_id: str, spec: dict, session=requests) -> tuple[bytes, dict]:
    params = {"sinceTimePeriod": "2015", "untilTimePeriod": "2025", "lang": "en"}
    for key, values in spec["params"].items():
        params[key] = values
    url = API + dataset_id
    last_error = None
    for attempt in range(1, 4):
        try:
            response = session.get(url, params=params, timeout=45)
            response.raise_for_status()
            payload = response.content
            # Reject HTML/error responses and malformed JSON before preserving.
            doc = json.loads(payload)
            if not isinstance(doc, dict) or "id" not in doc or "value" not in doc:
                raise ValueError("Response is not a JSON-stat dataset")
            return payload, {"url": response.url, "status": "retrieved", "http_status": response.status_code, "bytes": len(payload)}
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < 3:
                time.sleep(2 ** (attempt - 1))
    return b"", {"url": url + "?" + urlencode(params, doseq=True), "status": "failed", "error": last_error}


def main() -> int:
    raw = ROOT / "data/raw/eurostat"
    raw.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    records = []
    for dataset_id, spec in DATASETS.items():
        payload, result = fetch(dataset_id, spec)
        path = raw / f"{dataset_id}.json"
        if payload:
            # Do not overwrite an existing raw file: version each retrieval.
            if path.exists():
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                path = raw / f"{dataset_id}_{stamp}.json"
            path.write_bytes(payload)
        records.append({"provider": "Eurostat", "dataset_id": dataset_id, "description": spec["description"], "source_url": result["url"], "retrieval_date": retrieved_at, "geographical_coverage": "AT, DE, CH, EU-27 (where available)", "year_coverage_requested": "2015–2025", **result})
        print(f"{dataset_id}: {result['status']}" + (f" ({result.get('error')})" if result.get("error") else ""))
    out = ROOT / "data/metadata/retrieval_log_2026-12-12.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, indent=2), encoding="utf-8")
    return 0 if all(r["status"] == "retrieved" for r in records) else 2

if __name__ == "__main__":
    raise SystemExit(main())
