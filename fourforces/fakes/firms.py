"""Synthetic NASA CSVs and simplified county polygons; never observations."""

import csv
import io
from datetime import timedelta

from shapely.geometry import box

from firms_detections import PRODUCTS, REQUIRED


def boundaries(now=None):
    return {"12086": box(-80.88, 25.12, -80.1, 25.96), "12011": box(-80.88, 25.96, -80.05, 26.36)}


def rows(product, now):
    observed = now - timedelta(minutes=20)
    base = {"scan": "0.42", "track": "0.39", "acq_date": observed.strftime("%Y-%m-%d"), "acq_time": observed.strftime("%H%M"),
            "satellite": PRODUCTS[product], "instrument": "VIIRS", "confidence": "n", "version": "2.0NRT", "frp": "3.7", "daynight": "D"}
    return [{**base, "latitude": "25.80", "longitude": "-80.20"}, {**base, "latitude": "26.10", "longitude": "-80.20"}]


def csv_text(records):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=sorted(REQUIRED))
    writer.writeheader()
    writer.writerows(records)
    return output.getvalue()


def response(product, now):
    return csv_text(rows(product, now))
