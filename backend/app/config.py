import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load the backend environment file independently of the process working
# directory, while still allowing explicitly exported variables to win.
load_dotenv(BASE_DIR / ".env")

ADMIN_KEY = os.getenv("WEATHERGPT_ADMIN_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

# Backward-compatible aliases for callers that use the generic names.
LLM_API_KEY = GROQ_API_KEY
LLM_MODEL = GROQ_MODEL

WEATHER_PROVIDER = os.getenv("WEATHER_PROVIDER", "open-meteo")
TRANSLATION_PROVIDER = os.getenv("TRANSLATION_PROVIDER", "indictrans2")

SQLITE_PATH = os.getenv(
    "SQLITE_PATH",
    str(BASE_DIR / "data" / "weather_gpt.db"),
)

CHROMA_PATH = os.getenv(
    "CHROMA_PATH",
    str(BASE_DIR / "data" / "chroma"),
)

HEAVY_RAIN_MM = float(os.getenv("HEAVY_RAIN_MM", "64.5"))
VERY_HEAVY_RAIN_MM = float(os.getenv("VERY_HEAVY_RAIN_MM", "115.6"))
EXTREME_RAIN_MM = float(os.getenv("EXTREME_RAIN_MM", "204.5"))

HEATWAVE_TEMP_C = float(os.getenv("HEATWAVE_TEMP_C", "40"))
SEVERE_HEAT_TEMP_C = float(os.getenv("SEVERE_HEAT_TEMP_C", "45"))

COLDWAVE_TEMP_C = float(os.getenv("COLDWAVE_TEMP_C", "4"))

HIGH_WIND_KMPH = float(os.getenv("HIGH_WIND_KMPH", "40"))
DAMAGING_WIND_KMPH = float(os.getenv("DAMAGING_WIND_KMPH", "62"))
