"""
Refreshable loader: pulls the current 7-day Open-Meteo forecast for
Hyderabad and loads it into the RAG engine's "forecast" collection.

Unlike historical data, this should be rerun before each demo/session
since forecasts go stale daily. It always wipes and rebuilds the
forecast collection fresh.

Run:
    python -m backend.scripts.load_forecast_data
"""

import requests

from backend.app.rag_engine import rag_engine

HYDERABAD_LAT = 17.38
HYDERABAD_LON = 78.48


def fetch_forecast() -> dict:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": HYDERABAD_LAT,
        "longitude": HYDERABAD_LON,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "Asia/Kolkata",
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch forecast data: {exc}") from exc

    data = response.json()
    if "daily" not in data:
        raise RuntimeError("Forecast response missing expected 'daily' field.")

    return data["daily"]


def build_forecast_chunks(daily: dict) -> tuple[list[dict], list[dict]]:
    documents = []
    metadatas = []

    for i in range(len(daily["time"])):
        date = daily["time"][i]
        tmax = daily["temperature_2m_max"][i]
        tmin = daily["temperature_2m_min"][i]
        rain = daily["precipitation_sum"][i]

        text = (
            f"Forecast for {date} in Hyderabad: maximum temperature {tmax}°C, "
            f"minimum {tmin}°C, expected precipitation {rain}mm."
        )

        documents.append({"id": f"forecast_{date}", "text": text})
        metadatas.append({"source": date, "type": "forecast", "region": "Hyderabad"})

    return documents, metadatas


if __name__ == "__main__":
    print("Fetching live forecast from Open-Meteo...")
    daily = fetch_forecast()

    documents, metadatas = build_forecast_chunks(daily)
    print(f"Built {len(documents)} forecast chunks.")

    print("Rebuilding 'forecast' collection...")
    rag_engine.replace_collection("forecast", documents, metadatas)

    print("Forecast collection count:", rag_engine.forecast_collection.count())