import re


class WeatherQueryParser:

    def parse(self, query):

        query_lower = query.lower().strip()

        result = {
            "intent": "current_weather",
            "location": None,
            "date": "today",
            "weather_parameter": "general",
            "crop": None,
            "hazard": None
        }

        # -------------------------
        # Detect weather parameter
        # -------------------------

        if any(word in query_lower for word in [
            "rain", "raining", "rainfall", "precipitation"
        ]):
            result["intent"] = "rain"
            result["weather_parameter"] = "precipitation"

        elif any(word in query_lower for word in [
            "temperature", "hot", "cold", "degree", "degrees"
        ]):
            result["intent"] = "temperature"
            result["weather_parameter"] = "temperature"

        elif any(word in query_lower for word in [
            "humidity", "humid"
        ]):
            result["intent"] = "humidity"
            result["weather_parameter"] = "humidity"

        elif any(word in query_lower for word in [
            "wind", "windy"
        ]):
            result["intent"] = "wind"
            result["weather_parameter"] = "wind"

        elif any(word in query_lower for word in [
            "forecast", "weather"
        ]):
            result["intent"] = "forecast"
            result["weather_parameter"] = "general"

        # -------------------------
        # Detect crop
        # -------------------------

        # First detect common aliases explicitly.
        crop_aliases = {
            "paddy": "rice",
            "corn": "maize",
            "peanut": "groundnut",
            "sugar cane": "sugarcane",
        }

        for alias, crop_name in crop_aliases.items():
            if re.search(rf"\b{re.escape(alias)}\b", query_lower):
                result["crop"] = crop_name
                break

        # If no known alias was found, try to extract an arbitrary crop name
        # from common question patterns.
        if result["crop"] is None:

            crop_patterns = [
                # "affect wheat crops", "damage tomato crops"
                r"\b(?:affect|affects|damage|damages)\s+([a-zA-Z-]+)\s+(?:crop|crops)\b",

                # "drought affect wheat", "cyclone damages rice"
                r"\b(?:affect|affects|damage|damages)\s+([a-zA-Z-]+)\b",

                # "wheat crop", "tomato crops"
                r"\b([a-zA-Z-]+)\s+(?:crop|crops)\b",

                # "growing wheat", "farming wheat"
                r"\b(?:grow|growing|farming|farm)\s+(?:of\s+)?([a-zA-Z-]+)\b",

                # "for my wheat crop", "on tomato farming"
                r"\b(?:for|on)\s+(?:my\s+)?([a-zA-Z-]+)\s+(?:crop|crops|farming)\b",
            ]

            for pattern in crop_patterns:
                match = re.search(pattern, query_lower)

                if match:
                    result["crop"] = match.group(1).strip().lower()
                    break
        # -------------------------
        # Detect requested hazard
        # -------------------------

        hazard_aliases = {
            "heavy rain": "heavy_rain",
            "heavy rainfall": "heavy_rain",
            "excessive rain": "heavy_rain",
            "excess rainfall": "heavy_rain",
            "very heavy rain": "heavy_rain",

            "flood": "flood",
            "flooding": "flood",

            "heat wave": "heatwave",
            "heatwave": "heatwave",
            "extreme heat": "heatwave",

            "strong wind": "high_wind",
            "high wind": "high_wind",
            "windstorm": "high_wind",
            "storm": "high_wind",

            "cold wave": "coldwave",
            "coldwave": "coldwave",
            "extreme cold": "coldwave",

            # Additional disasters
            "cyclone": "cyclone",
            "hurricane": "cyclone",
            "typhoon": "cyclone",
            "drought": "drought",
            "hailstorm": "hailstorm",
            "hail": "hailstorm",
            "thunderstorm": "thunderstorm",
            "lightning": "lightning",
            "frost": "frost",
            "landslide": "landslide",
            "dust storm": "dust_storm",
            "duststorm": "dust_storm",
        }

        # Longest phrases first prevents partial matches.
        for phrase in sorted(hazard_aliases, key=len, reverse=True):
            if re.search(rf"\b{re.escape(phrase)}\b", query_lower):
                result["hazard"] = hazard_aliases[phrase]
                break
        # -------------------------
        # Detect date
        # -------------------------

        if "day after tomorrow" in query_lower:
            result["date"] = "day_after_tomorrow"

        elif "tomorrow" in query_lower:
            result["date"] = "tomorrow"

        elif "today" in query_lower:
            result["date"] = "today"

        # -------------------------
        # Detect location
        # -------------------------

        location_patterns = [
            r"\bin\s+([a-zA-Z\s]+?)(?:\s+today|\s+tomorrow|\s+tonight|$)",
            r"\bat\s+([a-zA-Z\s]+?)(?:\s+today|\s+tomorrow|\s+tonight|$)",
            r"\bfor\s+([a-zA-Z\s]+?)(?:\s+today|\s+tomorrow|\s+tonight|$)"
        ]

        for pattern in location_patterns:

            match = re.search(pattern, query_lower)

            if match:
                location = match.group(1).strip()

                if location:
                    result["location"] = location.title()
                    break

        return result


if __name__ == "__main__":

    parser = WeatherQueryParser()

    query = "is it going to rain in hyderabad tomorrow"

    result = parser.parse(query)

    print("Query:")
    print(query)

    print("\nParsed result:")
    print(result)
