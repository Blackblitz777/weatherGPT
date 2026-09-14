from backend.app.risk_engine import assess_risk
from backend.app.models import WeatherData


def make_weather(**overrides):
    base = dict(
        location="X",
        date="2026-01-01",
        temp_min_c=20,
        temp_max_c=30,
        rainfall_mm=0,
        precipitation_probability_pct=0,
        humidity_pct=50,
        wind_kmph=10,
        condition="Clear",
        source="test",
        confidence=1.0,
    )
    base.update(overrides)
    return WeatherData(**base)


def test_extreme_rain_wins_over_heat():
    w = make_weather(rainfall_mm=250, temp_max_c=46)
    assert assess_risk(w).hazard == "extreme_rain"


def test_normal_conditions():
    w = make_weather()
    assert assess_risk(w).hazard == "none"
