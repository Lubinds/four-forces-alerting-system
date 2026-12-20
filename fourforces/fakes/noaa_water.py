"""Synthetic NOAA observation responses, with current times supplied by tests."""


def observation_response(station, now):
    return {"metadata": {"id": station}, "data": [{"t": now.strftime("%Y-%m-%d %H:%M"),
            "v": "0.286" if station == "8723214" else "0.302", "f": "0,0,0,0", "q": "p", "s": "0.003"}]}
