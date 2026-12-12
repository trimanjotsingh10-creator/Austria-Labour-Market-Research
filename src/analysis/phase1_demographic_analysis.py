#!/usr/bin/env python3
"""Rebuild Phase 1 descriptive tables and figures from the DuckDB view."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[2]
COUNTRIES = {
    "AT": "Austria", "DE": "Germany", "CH": "Switzerland", "EU27_2020": "EU-27"
}
DEMOGRAPHIC_COLUMNS = [
    "country_code", "country_name", "year", "period", "indicator_code", "indicator_name",
    "value", "unit", "frequency", "age_group", "sex", "observation_type",
    "comparability_status", "source_provider", "source_dataset_id", "source_url",
    "yoy_absolute_change", "yoy_percent_change", "notes",
]
WORKFORCE_COLUMNS = [
    "country_code", "country_name", "year", "period", "indicator_code", "indicator_name",
    "value", "unit", "frequency", "age_group", "sex", "observation_type",
    "comparability_status", "source_provider", "source_dataset_id", "source_url",
    "yoy_change_percentage_points",
]


def fetch(con: duckdb.DuckDBPyConnection, view: str) -> list[dict]:
    cursor = con.execute(f"SELECT * FROM {view} ORDER BY country_code, year, indicator_code, age_group")
    names = [item[0] for item in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def make_row(source: dict, *, code: str, name: str | None = None, value: float | None = None,
             unit: str | None = None, observation_type: str | None = None,
             provider: str | None = None, dataset_id: str | None = None,
             notes: str = "") -> dict:
    return {
        "country_code": source["country_code"], "country_name": source["country_name"],
        "year": int(source["year"]), "period": str(source["period"]),
        "indicator_code": code, "indicator_name": name or source["indicator_name"],
        "value": source["value"] if value is None else value,
        "unit": unit or source["unit"], "frequency": source["frequency"],
        "age_group": source["age_group"], "sex": source["sex"],
        "observation_type": observation_type or source["observation_type"],
        "comparability_status": source["comparability_status"],
        "source_provider": provider or source["source_provider"],
        "source_dataset_id": dataset_id or source["source_dataset_id"],
        "source_url": source["source_url"], "yoy_absolute_change": None,
        "yoy_percent_change": None, "notes": notes,
    }


def build_demographic(population: list[dict], migration: list[dict]) -> list[dict]:
    pop_map = {}
    pop_codes = {"TOTAL": ("population_total", "Total population"),
                 "Y15-64": ("working_age_population", "Population aged 15–64"),
                 "Y_GE65": ("population_65_plus", "Population aged 65+")}
    rows = []
    for source in population:
        code, name = pop_codes[source["age_group"]]
        r = make_row(source, code=code, name=name,
                     notes="Population on 1 January; source age category retained.")
        rows.append(r)
        pop_map[(source["country_code"], int(source["year"]), source["age_group"])] = source

    # Derived age share and ratio use same-country, same-year source counts only.
    for (country, year, age), older in sorted(pop_map.items()):
        if age != "Y_GE65":
            continue
        total = pop_map.get((country, year, "TOTAL"))
        working = pop_map.get((country, year, "Y15-64"))
        if total and total["value"]:
            rows.append(make_row(older, code="population_65_plus_share",
                name="Population aged 65+ as share of total",
                value=older["value"] / total["value"] * 100, unit="percent",
                observation_type="Derived", provider="Derived from Eurostat",
                dataset_id="demo_pjanbroad",
                notes="65+ population / total population * 100; same country and year."))
        if working and working["value"]:
            rows.append(make_row(older, code="old_age_dependency_ratio_calc",
                name="Old-age dependency ratio (65+ per 100 aged 15–64)",
                value=older["value"] / working["value"] * 100,
                unit="per 100 persons aged 15–64", observation_type="Derived",
                provider="Derived from Eurostat", dataset_id="demo_pjanbroad",
                notes="Population aged 65+ / population aged 15–64 * 100; same country and year."))

    for source in migration:
        rows.append(make_row(source, code=source["indicator_code"],
            notes="Gross flow; not net migration."))
    mig_map = {(r["country_code"], int(r["year"]), r["indicator_code"]): r for r in migration}
    for (country, year, code), incoming in sorted(mig_map.items()):
        if code != "immigration":
            continue
        outgoing = mig_map.get((country, year, "emigration"))
        if outgoing is None:
            continue
        rows.append(make_row(incoming, code="net_migration_calculated",
            name="Net migration (immigration minus emigration)",
            value=incoming["value"] - outgoing["value"], unit="persons",
            observation_type="Derived", provider="Derived from Eurostat",
            dataset_id="migr_imm1ctz + migr_emi1ctz",
            notes="Immigration minus emigration; identical country/year scope and annual units."))

    # YoY calculations are limited to adjacent available years and each source series.
    series = {}
    for r in rows:
        if r["observation_type"] != "Derived" and r["indicator_code"] in {
            "population_total", "working_age_population", "population_65_plus", "immigration", "emigration"
        }:
            key = (r["country_code"], r["indicator_code"])
            series.setdefault(key, []).append(r)
    for points in series.values():
        points.sort(key=lambda r: r["year"])
        for previous, current in zip(points, points[1:]):
            if current["year"] == previous["year"] + 1 and previous["value"] != 0:
                current["yoy_absolute_change"] = current["value"] - previous["value"]
                current["yoy_percent_change"] = (current["value"] / previous["value"] - 1) * 100
    return sorted(rows, key=lambda r: (r["country_code"], r["year"], r["indicator_code"]))


def build_workforce(rows: list[dict]) -> list[dict]:
    rows = sorted(rows, key=lambda r: (r["country_code"], r["indicator_code"], r["year"]))
    previous = {}
    for row in rows:
        key = (row["country_code"], row["indicator_code"])
        last = previous.get(key)
        row["yoy_change_percentage_points"] = (
            row["value"] - last["value"] if last and row["year"] == last["year"] + 1 else None
        )
        previous[key] = row
    return sorted(rows, key=lambda r: (r["country_code"], r["indicator_code"], r["year"]))


def render_figures(demographic: list[dict], workforce: list[dict], figures: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figures.mkdir(parents=True, exist_ok=True)
    colors = {"AT": "#b51f24", "DE": "#2474b8", "CH": "#218c36", "EU27_2020": "#888888"}
    line_styles = {"population_total": "-", "working_age_population": "--", "population_65_plus": ":"}
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    fig.suptitle("Demographic trends, 2015–2025", fontsize=18, fontweight="bold")
    for indicator, style in line_styles.items():
        for country in COUNTRIES:
            data = sorted((r for r in demographic if r["country_code"] == country and r["indicator_code"] == indicator), key=lambda x: x["year"])
            if not data:
                continue
            base = data[0]["value"]
            axes[0].plot([r["year"] for r in data], [r["value"] / base * 100 for r in data],
                linestyle=style, color=colors[country], linewidth=2.6 if country == "AT" else 1.7,
                label=f"{COUNTRIES[country]} — {data[0]['indicator_name']}")
    axes[0].set_title("Population indices (2015 = 100)"); axes[0].set_ylabel("Index"); axes[0].set_xlabel("Year")
    axes[0].grid(alpha=.25); axes[0].legend(fontsize=7, ncol=1, loc="upper left")
    for country in COUNTRIES:
        data = sorted((r for r in demographic if r["country_code"] == country and r["indicator_code"] == "population_65_plus_share"), key=lambda x: x["year"])
        axes[1].plot([r["year"] for r in data], [r["value"] for r in data], marker="o",
            color=colors[country], linewidth=2.6 if country == "AT" else 1.7, label=COUNTRIES[country])
    axes[1].set_title("Population aged 65+ as share of total"); axes[1].set_ylabel("Percent"); axes[1].set_xlabel("Year")
    axes[1].grid(alpha=.25); axes[1].legend()
    fig.tight_layout(); fig.savefig(figures / "phase1_demographic_trends.png", dpi=180); plt.close(fig)

    titles = {"employment_rate": "Employment rate (ages 20–64)",
              "labour_force_participation_rate": "Labour-force participation (ages 20–64)",
              "unemployment_rate": "Unemployment rate (ages 15–74)"}
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5)); fig.suptitle("Workforce indicators by country, 2015–2025", fontsize=18, fontweight="bold")
    for ax, (indicator, title) in zip(axes, titles.items()):
        for country in COUNTRIES:
            data = sorted((r for r in workforce if r["country_code"] == country and r["indicator_code"] == indicator), key=lambda x: x["year"])
            ax.plot([r["year"] for r in data], [r["value"] for r in data], marker="o",
                color=colors[country], linewidth=2.7 if country == "AT" else 1.8, label=COUNTRIES[country])
        ax.set_title(title); ax.set_ylabel("Percent"); ax.set_xlabel("Year"); ax.grid(alpha=.25)
    axes[-1].legend(loc="upper right")
    fig.tight_layout(); fig.savefig(figures / "phase1_workforce_comparison.png", dpi=180); plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path("database/austria_research.duckdb"))
    parser.add_argument("--sql", type=Path, default=Path("sql/phase1_demographic_workforce.sql"))
    parser.add_argument("--tables-dir", type=Path, default=Path("outputs/tables"))
    parser.add_argument("--figures-dir", type=Path, default=Path("outputs/figures"))
    parser.add_argument("--skip-figures", action="store_true", help="Rebuild tables only (for validation without Matplotlib installed).")
    args = parser.parse_args()
    resolve = lambda p: p if p.is_absolute() else ROOT / p
    con = duckdb.connect(str(resolve(args.database)), read_only=True)
    try:
        initial = con.execute("SELECT count(*) FROM complete_labour_market_data").fetchone()[0]
        con.execute(resolve(args.sql).read_text(encoding="utf-8"))
        demographic = build_demographic(fetch(con, "p1_population"), fetch(con, "p1_migration"))
        workforce = build_workforce(fetch(con, "p1_workforce"))
        final = con.execute("SELECT count(*) FROM complete_labour_market_data").fetchone()[0]
    finally:
        con.close()
    if initial != final:
        raise RuntimeError(f"Source view row count changed: {initial} -> {final}")
    if len(demographic) != 340 or len(workforce) != 132:
        raise RuntimeError(f"Unexpected selected row counts: demographic={len(demographic)}, workforce={len(workforce)}")
    table_dir, figure_dir = resolve(args.tables_dir), resolve(args.figures_dir)
    write_csv(table_dir / "phase1_demographic_trends.csv", DEMOGRAPHIC_COLUMNS, demographic)
    write_csv(table_dir / "phase1_workforce_comparison.csv", WORKFORCE_COLUMNS, workforce)
    if not args.skip_figures:
        render_figures(demographic, workforce, figure_dir)
    print(f"Phase 1 outputs rebuilt from {initial:,} read-only source rows; demographic={len(demographic)}, workforce={len(workforce)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
