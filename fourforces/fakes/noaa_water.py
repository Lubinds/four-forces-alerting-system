"""Synthetic NOAA observation responses, with current times supplied by tests."""


def observation_response(station, now):
    return {"metadata": {"id": station}, "data": [{"t": now.strftime("%Y-%m-%d %H:%M"),
            "v": "0.286" if station == "8723214" else "0.302", "f": "0,0,0,0", "q": "p", "s": "0.003"}]}


def prediction_response(station, start, end):
    from datetime import timedelta

    high = "0.626" if station == "8723214" else "0.774"
    return {"predictions": [{"t": (start + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M"),
                             "v": high if kind == "H" else "-0.043", "type": kind}
                            for hours, kind in [(2, "H"), (8, "L"), (14, "H"), (20, "L")]]}
