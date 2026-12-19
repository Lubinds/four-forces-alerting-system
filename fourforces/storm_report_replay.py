"""Replay archived NWS Miami flood reports through the Census county and road resolver.

Run from the repo root (needs network access to the Census TIGERweb service):

    uv run python fourforces/storm_report_replay.py
"""

import json
from datetime import datetime
from pathlib import Path

if __package__:
    from .storm_report_locations import locate_reports
else:
    from storm_report_locations import locate_reports

ARCHIVE = Path(__file__).with_name("storm_report_archive.json")
COUNTIES = {"miami-dade": "Miami-Dade", "broward": "Broward"}


def archived_reports(path=ARCHIVE) -> list[dict]:
    """Convert archived IEM features to the shape fetch_storm_reports returns."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    reports = []
    for index, feature in enumerate(data["features"]):
        props = feature["properties"]
        if "FLOOD" not in props.get("typetext", "").upper():
            continue
        observed = datetime.strptime(props["valid"], "%Y-%m-%dT%H:%M:%SZ")
        reports.append({
            # The archive has no ArcGIS object ID. Product ID plus position keeps
            # each record distinct, including repeats across products.
            "sourceId": f"{props['product_id']}#{index}",
            "productId": props["product_id"],
            "archiveCounty": props.get("county"),
            "event": props["typetext"].title(),
            "observedAt": observed.isoformat() + "+00:00",
            "location": props.get("city") or "",
            "remarks": props.get("remark") or "",
            "geometry": feature.get("geometry"),
        })
    return reports


def replay(reports=None) -> dict:
    """Resolve each county once and label every report with its outcome."""
    reports = archived_reports() if reports is None else reports
    rows = {}
    for county in COUNTIES:
        result = locate_reports(reports, county)
        for report in result["reports"]:
            outcome = "located" if report["mappedPoint"] else "text only"
            if report.get("locationStatus") == "unavailable":
                outcome = "text only (roads unavailable)"
            for source_id in report["sourceIds"]:
                rows[source_id] = {"county": COUNTIES[county], "outcome": outcome,
                                   "mappedPoint": report["mappedPoint"],
                                   "mergedWith": [s for s in report["sourceIds"] if s != source_id]}
        for report in result["unassigned"]:
            rows.setdefault(report["sourceId"], {"county": None, "outcome": "unassigned",
                                                 "mappedPoint": None, "mergedWith": []})
    for report in reports:
        rows.setdefault(report["sourceId"], {"county": None, "outcome": "outside both counties",
                                             "mappedPoint": None, "mergedWith": []})
    return rows


def main() -> None:
    reports = archived_reports()
    rows = replay(reports)
    for report in sorted(reports, key=lambda r: (r["archiveCounty"] or "", r["observedAt"])):
        row = rows[report["sourceId"]]
        point = row["mappedPoint"]["coordinates"] if row["mappedPoint"] else report["geometry"]["coordinates"]
        merged = f" · merged with {', '.join(row['mergedWith'])}" if row["mergedWith"] else ""
        print(f"{report['archiveCounty']:<10} {report['observedAt'][:16]} {report['location']:<22} "
              f"-> {row['county'] or '—':<10} {row['outcome']:<30} {point}{merged}")
        print(f"    {report['remarks'][:120]}")


if __name__ == "__main__":
    main()
