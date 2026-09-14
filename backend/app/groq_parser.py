import json

from .llm_service import groq_client


PARSER_MODEL = "openai/gpt-oss-120b"


PARSER_SYSTEM_PROMPT = """
You are the query-understanding component of WeatherGPT.

Your task is to analyze the user's query and extract structured
information for a weather and agricultural assistant.

Return ONLY valid JSON with EXACTLY these fields:

{
    "intent": "...",
    "location": "...",
    "date": "...",
    "weather_parameter": "...",
    "crop": "...",
    "hazard": "..."
}

RULES:

1. Identify the user's primary intent.

Possible intents include:
- get_weather
- forecast
- weather_explanation
- agricultural_advice
- hazard_information
- general_question

2. Extract the location if the user explicitly provides one.

3. Extract the requested date or time period.
Examples:
- "today" → "today"
- "tomorrow" → "tomorrow"
- "next 3 days" → "next 3 days"
- "this week" → "this week"

Do not invent a date.

4. Extract weather_parameter only when the user asks about
a weather measurement, condition, or forecast parameter.

Examples:
- temperature
- rainfall
- precipitation
- humidity
- wind
- weather
- forecast

5. Extract crop names exactly when a crop is mentioned.

The crop field is OPEN-ENDED.
Do NOT restrict crops to a predefined list.

Examples:
- rice
- wheat
- tomato
- cotton
- barley
- maize
- chilli
- sugarcane

6. Extract agricultural or environmental hazards exactly when
the user mentions or clearly asks about one.

The hazard field is OPEN-ENDED.
Do NOT restrict hazards to a predefined list.

Examples:
- heavy rain
- cyclone
- flood
- drought
- heat wave
- frost
- locust infestation
- fungal disease
- pest attack
- waterlogging

7. IMPORTANT:
If something is an agricultural/environmental hazard, put it
in "hazard", NOT in "weather_parameter".

8. Do not invent crops, hazards, locations, dates, or parameters.

9. If a field is not present or cannot be determined, return null.

10. Keep extracted values concise.

11. Understand natural language, multilingual queries translated
into English, spelling variations, and complex queries.

12. For queries containing multiple requests, extract the most
important overall intent while still extracting all relevant
location, date, weather_parameter, crop, and hazard information.

13. Return ONLY the JSON object.
Do not include markdown.
Do not include explanations.
"""


def parse_query(query: str) -> dict:
    if groq_client is None:
        raise RuntimeError("Groq is not configured.")
    """
    Parse a user query using Groq GPT-OSS-120B.

    Returns a normalized dictionary containing:
    intent, location, date, weather_parameter, crop, hazard
    """

    response = groq_client.chat.completions.create(
        model=PARSER_MODEL,
        temperature=0,
        max_tokens=300,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": PARSER_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": query,
            },
        ],
    )

    content = response.choices[0].message.content or "{}"

    data = json.loads(content)

    fields = [
        "intent",
        "location",
        "date",
        "weather_parameter",
        "crop",
        "hazard",
    ]

    result = {}

    for field in fields:

        value = data.get(field)

        if isinstance(value, str):
            value = value.strip()

            if value.lower() in {
                "",
                "none",
                "null",
                "unknown",
            }:
                value = None

        result[field] = value

    return result