import time
from fastapi import FastAPI, HTTPException, Header
from .config import ADMIN_KEY
from nlp.query_parser import WeatherQueryParser
from .groq_parser import parse_query

from .models import ChatRequest, ChatResponse
from .weather_service import (
    get_current_weather,
    get_forecast,
)
from .risk_engine import assess_risk
from .database import (
    init_db,
    get_advisory,
    list_known_crops,
    log_query,
    get_query_logs,
)
from .rag_engine import retrieve_context
from .llm_service import (
    generate_response,
    generate_crop_advisory,
)
from .translation_service import (
    translation_service,
    detect_language,
)

parser = WeatherQueryParser()

app = FastAPI(
    title="WeatherGPT",
    description="Multilingual AI weather assistant",
    version="1.0.0",
)


# ---------------------------------------------------------
# STARTUP
# ---------------------------------------------------------


@app.on_event("startup")
def startup():
    init_db()

    print("Loading translation models...")

    translation_service._load_indic_to_english()
    translation_service._load_english_to_indic()

    print("All translation models loaded successfully!")


# ---------------------------------------------------------
# BASIC ENDPOINTS
# ---------------------------------------------------------


@app.get("/")
def root():
    return {
        "name": "WeatherGPT",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }


# ---------------------------------------------------------
# LANGUAGE ENDPOINT
# ---------------------------------------------------------


@app.get("/languages")
def languages():
    return {
        "languages": {
            "en": "English",
            "hi": "Hindi",
            "mr": "Marathi",
            "ta": "Tamil",
            "te": "Telugu",
            "bn": "Bengali",
            "gu": "Gujarati",
            "kn": "Kannada",
            "pa": "Punjabi",
            "ml": "Malayalam",
            "ur": "Urdu",
            "or": "Odia",
        }
    }


# ---------------------------------------------------------
# CROP ENDPOINTS
# ---------------------------------------------------------


@app.get("/crops")
def crops():
    return {
        "crops": list_known_crops(),
    }


@app.get("/advisory/{crop}/{hazard}")
def advisory(crop: str, hazard: str):

    result = get_advisory(
        crop,
        hazard,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=(f"No advisory found for crop '{crop}' " f"and hazard '{hazard}'."),
        )

    return result


# ---------------------------------------------------------
# LOGGING ENDPOINT
# ---------------------------------------------------------


@app.get("/logs")
def logs(limit: int = 50, x_admin_key: str = Header(default="")):

    if not ADMIN_KEY or x_admin_key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Not authorized.")

    if limit < 1 or limit > 500:
        raise HTTPException(status_code=400, detail="Limit must be between 1 and 500.")

    return {"logs": get_query_logs(limit)}


# ---------------------------------------------------------
# FORECAST ENDPOINT
# ---------------------------------------------------------


@app.get("/forecast/{location}")
def forecast(
    location: str,
    days: int = 3,
):

    if days < 1 or days > 7:
        raise HTTPException(
            status_code=400,
            detail="Days must be between 1 and 7.",
        )

    try:
        return get_forecast(
            location,
            days,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=f"Could not find weather data for location '{location}'.",
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Weather forecast failed: {str(e)}",
        )


# ---------------------------------------------------------
# ALERT ENDPOINT
# ---------------------------------------------------------


@app.get("/alert/{location}")
def alert(location: str):

    try:
        t0 = time.perf_counter()
        weather = get_current_weather(
            location
        )
        print(f"⏱ Weather: {time.perf_counter() - t0:.2f}s")
        
        t0 = time.perf_counter()

        risk = assess_risk(
            weather
        )

        print(f"⏱ Risk: {time.perf_counter() - t0:.2f}s")

        return {
            "location": location,
            "risk": risk,
        }

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=f"Could not find weather data for location '{location}'.",
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Alert generation failed: {str(e)}",
        )


# ---------------------------------------------------------
# CHAT ENDPOINT
# ---------------------------------------------------------


@app.post(
    "/chat",
    response_model=ChatResponse,
)
def chat(request: ChatRequest):

    # -----------------------------------------------------
    # 1. Detect language
    # -----------------------------------------------------

    language = request.language

    if not language or language == "auto":
        language = detect_language(request.message)

    language = language.lower().strip()

    # -----------------------------------------------------
    # 2. Translate user query to English
    # -----------------------------------------------------

    try:

        english_query = translation_service.translate_to_english(
            request.message,
            language,
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(f"Input translation failed: {str(e)}"),
        )

    # -----------------------------------------------------
    # 3. Understand user query
    # -----------------------------------------------------

    # Primary query understanding using Groq GPT-OSS-120B.
    try:
        parsed_query = parse_query(english_query)
        print(
            f"Groq parsed query: {parsed_query}"
        )
    except Exception as e:
        print(f"Warning: Groq parser failed: {e}")
        print("Falling back to WeatherQueryParser.")
        parsed_query = parser.parse(english_query)
        
        

    target_date = parsed_query.get("date") or "today"
    # -----------------------------------------------------
    # 4. Get weather for requested date
    # -----------------------------------------------------

    try:

        weather = get_current_weather(
            request.location,
            target_date,
        )

    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=(
                f"Could not find weather data for location "
                f"'{request.location}'. Please check the spelling or try "
                f"a nearby major city."
            ),
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(f"Weather data retrieval failed: {str(e)}"),
        )

    # -----------------------------------------------------
    # 5. Assess weather risk
    # -----------------------------------------------------

    risk = assess_risk(weather)

    # -----------------------------------------------------
    # 6. Retrieve RAG knowledge
    # -----------------------------------------------------

    rag_query = f"{english_query} {risk.hazard}"

    t0 = time.perf_counter()
    rag_context = retrieve_context(
        rag_query,
        n_results=3,
    )
    print(f"⏱ RAG: {time.perf_counter() - t0:.2f}s")

    # -----------------------------------------------------
    # 7. Get crop advisory
    # -----------------------------------------------------

    advisory_crop = request.crop or parsed_query.get("crop")
    advisory_hazard = parsed_query.get("hazard") or risk.hazard

    advisory_result = None
    advisory_source = None

    if advisory_crop:

        # First try the curated advisory database.
        advisory_result = get_advisory(
            advisory_crop,
            advisory_hazard,
        )

        if advisory_result is not None:
            advisory_source = "WeatherGPT Crop Advisory Database"

        else:
            # No database match -> generate advisory using the LLM.
            try:
                advisory_result = generate_crop_advisory(
                    crop=advisory_crop,
                    hazard=advisory_hazard,
                    weather=weather,
                    risk=risk,
                    rag_context=rag_context,
                )

                advisory_source = "WeatherGPT AI Crop Advisory"

            except Exception as e:
                print(
                    f"Warning: generic crop advisory failed: {e}"
                )
                advisory_result = None

    # -----------------------------------------------------
    # 8. Generate grounded LLM response
    # -----------------------------------------------------

    try:
        t0 = time.perf_counter()
        english_reply = generate_response(
            english_query,
            weather,
            risk,
            advisory_result,
            rag_context,
        )
        print(f"⏱ Groq: {time.perf_counter() - t0:.2f}s")

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(f"AI response generation failed: {str(e)}"),
        )

    # -----------------------------------------------------
    # 9. Translate all output fields in one batch
    # -----------------------------------------------------

    localized_weather = weather
    localized_risk = risk
    localized_advisory = advisory_result

    disclaimer = (
        "Weather information is provided for "
        "informational purposes. Follow official "
        "weather and emergency advisories when applicable."
    )

    if language != "en":

        try:
            t0 = time.perf_counter()

            # Collect every English string that needs translation.
            texts = [
                english_reply,
                weather.condition,
                risk.reason,
                risk.recommended_action,
                disclaimer,
            ]

            advisory_index = None

            if advisory_result:
                advisory_index = len(texts)
                texts.append(advisory_result.recommendation)

            # One IndicTrans2 batch inference instead of
            # separate inference for every field.
            translated = translation_service.translate_batch_from_english(
                texts,
                language,
            )

            # Map translations back to their fields.
            final_reply = translated[0]

            localized_weather = weather.model_copy(
                update={
                    "condition": translated[1],
                }
            )

            localized_risk = risk.model_copy(
                update={
                    "reason": translated[2],
                    "recommended_action": translated[3],
                }
            )

            disclaimer = translated[4]

            if advisory_result and advisory_index is not None:
                localized_advisory = advisory_result.model_copy(
                    update={
                        "recommendation": translated[advisory_index],
                    }
                )

            print(
                f"⏱ English → {language}: "
                f"{time.perf_counter() - t0:.2f}s"
            )

        except Exception as e:

            raise HTTPException(
                status_code=500,
                detail=(
                    f"Output translation failed: {str(e)}"
                ),
            )

    else:

        # English requires no translation.
        final_reply = english_reply
    

    # -----------------------------------------------------
    # 10. Sources
    # -----------------------------------------------------

    sources = [
        weather.source,
        "WeatherGPT Risk Engine",
        "WeatherGPT ChromaDB Knowledge Base",
    ]

    if advisory_source:
        sources.append(advisory_source)

    

    # -----------------------------------------------------
    # 11. Create response
    # -----------------------------------------------------

    response = ChatResponse(
        reply=final_reply,
        reply_language=language,
        weather=localized_weather,
        risk=localized_risk,
        advisory=localized_advisory,
        sources=sources,
        disclaimer=disclaimer,
    )

    # -----------------------------------------------------
    # 12. Log interaction
    # -----------------------------------------------------

    try:

        log_query(
            message=request.message,
            language=language,
            location=request.location,
            crop=request.crop,
            intent=parsed_query["intent"],
            response=final_reply,
            user_id=request.user_id,
        )

    except Exception as e:

        # Logging failure should not prevent
        # the user from receiving the weather response.
        print(f"Warning: failed to log query: {e}")

    # -----------------------------------------------------
    # 13. Return response
    # -----------------------------------------------------

    return response
