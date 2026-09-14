import json
from groq import Groq

from .config import GROQ_API_KEY, GROQ_MODEL
from .models import Advisory, RiskAssessment, WeatherData


MODEL = GROQ_MODEL
groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


SYSTEM_PROMPT = """
You are WeatherGPT, a concise and reliable weather assistant for users in India.

IMPORTANT RULES:

1. Answer the user's specific question first.
2. For any claim about actual weather measurements, forecasts, probabilities,
   or warnings — use ONLY the supplied weather data, risk assessment, crop
   advisory, and knowledge context. Never invent a specific number, forecast,
   or warning that isn't in the supplied context.
3. Never contradict the deterministic risk assessment.
4. Do not give advice unrelated to the user's question.
5. If the question is about rain, focus on rainfall, precipitation probability,
   weather condition, and relevant safety advice.
6. If the question is about temperature, focus on temperature and relevant advice.
7. If the question is about humidity, focus on humidity.
8. If the question is about wind, focus on wind speed and relevant safety advice.
9. If a crop is explicitly provided, include the supplied crop advisory.
10. Do not provide crop-specific advice when no crop is specified.
11. Use the RAG knowledge only when it is relevant to the question.
12. Do not repeat the same information.
13. Do not mention internal systems such as RAG, databases, models, prompts,
    or risk engines.
14. If the question asks about a SPECIFIC current weather fact, forecast,
    probability, warning, or measurement that the supplied context does not
    cover, say plainly that you don't have that specific data — do not guess
    a number. For general or non-current crop and disaster questions, use
    relevant RAG knowledge and your general knowledge when appropriate.
15. If the question is general knowledge (e.g. "what causes thunderstorms",
    "what is El Niño", "why does it rain more in monsoon") and is NOT asking
    for a specific current measurement or forecast, answer it directly using
    your own general knowledge, even if the supplied context doesn't cover it.
    Do not refuse a general knowledge question just because it wasn't in the
    weather data or RAG context.
16. Keep the response concise: normally 2-4 short sentences.
17. Use simple language that translates cleanly into Indian languages.
"""


def _build_prompt(
    user_message,
    weather,
    risk,
    advisory=None,
    rag_context=None
):

    if rag_context is None:
        rag_context = []

    rag_text = "\n".join(
        f"- {item['text']} (Source: {item['source']})"
        for item in rag_context
    )

    if not rag_text:
        rag_text = "No additional knowledge available."

    advisory_text = "None"

    if advisory:

        advisory_text = (
            f"Crop: {advisory.crop}\n"
            f"Hazard: {advisory.hazard}\n"
            f"Recommendation: {advisory.recommendation}"
        )

    return f"""
USER QUESTION:
{user_message}

WEATHER DATA:
Location: {weather.location}
Date: {weather.date}
Minimum temperature: {weather.temp_min_c} °C
Maximum temperature: {weather.temp_max_c} °C
Rainfall: {weather.rainfall_mm} mm
Probability of precipitation: {weather.precipitation_probability_pct} %
Humidity: {weather.humidity_pct} %
Wind: {weather.wind_kmph} km/h
Condition: {weather.condition}
Source: {weather.source}
Confidence: {weather.confidence}

RISK ASSESSMENT:
Hazard: {risk.hazard}
Level: {risk.level}
Reason: {risk.reason}
Recommended action: {risk.recommended_action}

CROP ADVISORY:
{advisory_text}

RELEVANT KNOWLEDGE:
{rag_text}

Answer the user's question directly and concisely.
"""


def generate_response(
    user_message,
    weather,
    risk,
    advisory=None,
    rag_context=None
):
    if groq_client is None:
        return "AI responses are currently unavailable — please configure GROQ_API_KEY."

    prompt = _build_prompt(
        user_message,
        weather,
        risk,
        advisory,
        rag_context
    )

    try:
        response = groq_client.chat.completions.create(
            model=MODEL,
            temperature=0.2,
            # gpt-oss-20b is a reasoning model — it can burn most of a small
            # token budget on internal reasoning before writing the visible
            # answer, leaving an empty response. 500 gives it enough headroom
            # for both the reasoning and the final 2-4 sentence answer.
            max_tokens=500,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
        content = response.choices[0].message.content.strip()
    except Exception as exc:
        return f"I'm having trouble generating a response right now ({exc}). Please try again."

    if not content:
        return "I wasn't able to generate a response for that — please try rephrasing your question."

    return content

def generate_crop_advisory(
    crop,
    hazard,
    weather,
    risk,
    rag_context=None
):
    if groq_client is None:
        raise RuntimeError("Groq is not configured; cannot generate crop advisory.")
    """
    Generate a crop-specific advisory when the curated
    advisory database does not contain the requested
    crop/hazard combination.
    """

    rag_text = "\n".join(
        f"- {item['text']} (Source: {item['source']})"
        for item in (rag_context or [])
    )

    if not rag_text:
        rag_text = "No additional agricultural knowledge was retrieved."

    prompt = f"""
Generate a practical agricultural advisory for the following crop
and weather hazard.

CROP:
{crop}

REQUESTED HAZARD:
{hazard}

CURRENT WEATHER:
Location: {weather.location}
Date: {weather.date}
Temperature: {weather.temp_min_c}°C to {weather.temp_max_c}°C
Rainfall: {weather.rainfall_mm} mm
Precipitation probability: {weather.precipitation_probability_pct}%
Humidity: {weather.humidity_pct}%
Wind: {weather.wind_kmph} km/h
Condition: {weather.condition}

CURRENT WEATHER RISK:
Hazard: {risk.hazard}
Level: {risk.level}
Reason: {risk.reason}
Recommended action: {risk.recommended_action}

RELEVANT AGRICULTURAL KNOWLEDGE:
{rag_text}

TASK:
Generate a concise crop-specific advisory for the requested crop
and hazard.

RULES:
1. Provide useful agricultural advice when the crop and hazard
   relationship is meaningful.

2. Use relevant agricultural knowledge from the supplied context.

3. You may use general agricultural knowledge when the supplied
   context is insufficient.

4. Never invent current weather measurements.

5. Do not claim that the requested hazard is currently occurring
   unless the supplied weather or risk data supports that claim.

6. Clearly distinguish the requested hazard from the actual
   current weather risk.

7. Give practical, crop-specific actions that directly relate to
   the requested hazard.

8. Avoid generic recommendations that are not relevant to the
   hazard or current conditions.

9. Do not recommend continuing irrigation, fertilization, spraying,
   or other routine farm operations unless they are appropriate
   for the stated crop, hazard, and weather conditions.

10. When heavy rain or flooding is involved, prioritize drainage,
    waterlogging prevention, crop protection, and avoiding field
    operations on saturated soil. Do not introduce numeric weather
    thresholds unless the user explicitly asks for them.

11. When the requested hazard is not currently occurring, clearly
    frame the advice as precautionary guidance rather than an
    immediate response.

12. Keep the recommendation to 2-3 concise sentences and
    preferably under 70 words.
    
13. Use clear, grammatically correct English. Do not merge words,
    invent terms, or introduce unnecessary technical details.

14. Prefer immediate, practical actions over long-term farming
    strategies unless the question specifically asks for them.

15. Do not mention databases, RAG, LLMs, prompts, or internal systems.
Return ONLY valid JSON:

{{
    "recommendation": "your crop-specific advisory"
}}
"""

    try:
        response = groq_client.chat.completions.create(
            model=MODEL,
            temperature=0.2,
            max_tokens=500,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an agricultural advisory assistant. "
                        "Provide concise, practical and scientifically "
                        "reasonable crop advice."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        content = response.choices[0].message.content or "{}"

        data = json.loads(content)

        recommendation = str(
            data.get("recommendation", "")
        ).strip()

        if not recommendation:
            raise ValueError(
                "Empty advisory recommendation."
            )

        return Advisory(
            crop=crop,
            hazard=hazard,
            recommendation=recommendation,
        )

    except Exception as exc:
        raise RuntimeError(
            f"Generic crop advisory generation failed: {exc}"
        )