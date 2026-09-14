"""
One-time loader: reads the Hyderabad historical temperature CSV, cleans it,
converts it to monthly natural-language chunks, and loads it into the
RAG engine's "historical" collection.

Run this once (or whenever the source CSV changes):
    python -m backend.scripts.load_historical_data
"""

from pathlib import Path

import pandas as pd

from backend.app.rag_engine import rag_engine

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "data" / "Daily_temp_hyd(1951-2024).csv"


def parse_date(val):
    val = str(val).strip()
    if val.isdigit() and len(val) == 5:  # stray Excel serial date
        return pd.to_datetime("1899-12-30") + pd.to_timedelta(int(val), unit="D")
    return pd.to_datetime(val, format="%d-%m-%Y", errors="coerce")


def row_to_sentence(row):
    return (
        f"On {row['Date'].strftime('%B %d, %Y')}, Hyderabad recorded "
        f"{row['Rain']}mm rainfall with a maximum temperature of "
        f"{row['Temp Max']:.1f}°C and minimum of {row['Temp Min']:.1f}°C."
    )


def build_monthly_chunks() -> list[dict]:
    df = pd.read_csv(CSV_PATH)

    df["Date"] = df["Date"].apply(parse_date)
    df = df.sort_values("Date")

    for col in ["Rain", "Temp Max", "Temp Min"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["Rain", "Temp Max", "Temp Min"])

    df["text"] = df.apply(row_to_sentence, axis=1)
    df["month"] = df["Date"].dt.to_period("M")

    monthly = df.groupby("month")["text"].apply(lambda x: " ".join(x)).reset_index()
    monthly["period"] = monthly["month"].astype(str)

    return [
        {
            "id": f"hyd_{row.period}",
            "text": row.text,
            "source": row.period,
            "type": "historical_weather",
        }
        for row in monthly.itertuples()
    ]


if __name__ == "__main__":
    print("Building monthly chunks from CSV...")
    chunks = build_monthly_chunks()
    print(f"Built {len(chunks)} chunks.")

    print("Loading into 'historical' collection...")
    rag_engine.add_documents(chunks, collection_name="historical")

    print("Historical collection count:", rag_engine.historical_collection.count())