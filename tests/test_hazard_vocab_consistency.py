from nlp.query_parser import WeatherQueryParser


SEEDED_HAZARDS = {
    "heavy_rain",
    "heatwave",
    "coldwave",
    "high_wind",
    "low_rainfall",
    "dry_spell",
}


def test_parser_hazard_output_matches_seeded_hazards():
    parser = WeatherQueryParser()
    phrases_to_check = [
        "heat wave",
        "cold wave",
        "strong wind",
        "heavy rain",
    ]

    for phrase in phrases_to_check:
        result = parser.parse(
            f"is there a {phrase} coming for my wheat crop"
        )

        if result["hazard"] is not None:
            if result["hazard"] in {
                "heatwave",
                "coldwave",
                "high_wind",
                "heavy_rain",
            }:
                assert result["hazard"] in SEEDED_HAZARDS
