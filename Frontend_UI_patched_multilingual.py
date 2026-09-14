"""
WeatherGPT — multilingual weather dashboard, backend-connected AI assistant.

This file merges two earlier versions of the app:
  - The original rule-based prototype's clean chat-bubble presentation
    (st.chat_message user/assistant bubbles, chat history rendered right
    under the input box).
  - The backend-connected version's full logic: Open-Meteo geocoding +
    weather, the WeatherGPT FastAPI backend for chat (Groq + RAG + weather
    context + risk analysis + crop advisory), and 6-language UI.

Every reply from the backend (weather snapshot, risk assessment, crop
advisory) is rendered *inside* its own chat bubble, right under the
assistant's text reply — instead of being dumped into separate cards after
the whole conversation. That's the "visually proclaimed and included"
chatbox behaviour this merge was asked for.

Features:
- Open-Meteo geocoding and live weather data
- Current conditions + 7-day forecast
- Celsius/Fahrenheit display
- English, Hindi, Telugu, Tamil, Kannada and Malayalam UI
- AI-powered chat through the WeatherGPT FastAPI backend
- Backend uses Groq + RAG + weather context + risk analysis + crop advisory
- Each chat reply carries its own weather / risk / advisory detail cards
- Optional voice recording input when supported by Streamlit

Run:
    streamlit run Frontend_UI_merged.py

Env:
    WEATHERGPT_BACKEND_URL   (defaults to http://127.0.0.1:8000)
"""

from datetime import datetime
from html import escape
import os

import requests
import streamlit as st


# =============================================================
# PAGE CONFIG — must be the first Streamlit call, and only once
# =============================================================

st.set_page_config(
    page_title="WeatherGPT",
    page_icon="🌤️",
    layout="wide",
)


# =============================================================
# UI TRANSLATIONS
# =============================================================

LANGUAGES = {
    "English": {
        "search_location": "📍 Search location",
        "temperature": "🌡️ Temperature",
        "celsius": "Celsius (°C)",
        "fahrenheit": "Fahrenheit (°F)",
        "current_weather": "CURRENT WEATHER",
        "feels_like": "Feels like",
        "todays_high": "Today's High",
        "todays_low": "Today's Low",
        "weather_details": "📊 Weather Details",
        "humidity": "💧 Humidity",
        "wind": "💨 Wind",
        "rain": "🌧️ Rain",
        "pressure": "🔵 Pressure",
        "forecast": "📅 7-Day Forecast",
        "today": "Today",
        "assistant": "🤖 WeatherGPT",
        "assistant_desc": "Ask me anything about the weather.",
        "chat_placeholder": "Ask about today's weather...",
        "voice_received": "🎙️ Voice recording received. Connect a speech-to-text API to convert this recording into a weather question.",
        "city_not_found": "❌ City not found. Please enter a valid city.",
        "weather_error": "❌ Unable to get weather data. Please try again.",
        "weather_update": "🌤️ Weather Update",
        "condition": "Condition",
        "main_title": "WeatherGPT 🌤️",
        "main_subtitle": "Your intelligent weather companion",
        "footer": "WeatherGPT • AI-powered weather assistant • Hackathon Prototype",
        "enter_city": "Enter city...",
        "language": "🌐 Language",
        "loading_weather": "Loading weather...",
        "hackathon": "Hackathon Prototype",
        "weather_ai": "Weather + AI",
        "unknown": "Unknown",
        "backend_unavailable": "⚠️ AI backend unavailable. Please start the WeatherGPT backend and try again.",
    },
    "Hindi": {
        "search_location": "📍 स्थान खोजें", "temperature": "🌡️ तापमान",
        "celsius": "सेल्सियस (°C)", "fahrenheit": "फ़ारेनहाइट (°F)",
        "current_weather": "वर्तमान मौसम", "feels_like": "महसूस होने वाला तापमान",
        "todays_high": "आज का अधिकतम", "todays_low": "आज का न्यूनतम",
        "weather_details": "📊 मौसम की जानकारी", "humidity": "💧 नमी",
        "wind": "💨 हवा", "rain": "🌧️ बारिश", "pressure": "🔵 वायुदाब",
        "forecast": "📅 7-दिन का मौसम पूर्वानुमान", "today": "आज",
        "assistant": "🤖 WeatherGPT", "assistant_desc": "मौसम के बारे में कुछ भी पूछें।",
        "chat_placeholder": "आज के मौसम के बारे में पूछें...",
        "voice_received": "🎙️ आवाज़ की रिकॉर्डिंग प्राप्त हुई। इसे मौसम के प्रश्न में बदलने के लिए Speech-to-Text API जोड़ें।",
        "city_not_found": "❌ शहर नहीं मिला। कृपया सही शहर दर्ज करें।",
        "weather_error": "❌ मौसम की जानकारी प्राप्त नहीं हो सकी। कृपया पुनः प्रयास करें।",
        "weather_update": "🌤️ मौसम अपडेट", "condition": "स्थिति",
        "main_title": "WeatherGPT 🌤️", "main_subtitle": "आपका बुद्धिमान मौसम सहायक",
        "footer": "WeatherGPT • AI मौसम सहायक • हैकाथॉन प्रोटोटाइप",
        "enter_city": "शहर दर्ज करें...", "language": "🌐 भाषा",
        "loading_weather": "मौसम लोड हो रहा है...", "hackathon": "हैकाथॉन प्रोटोटाइप",
        "weather_ai": "मौसम + AI", "unknown": "अज्ञात",
        "backend_unavailable": "⚠️ AI बैकएंड उपलब्ध नहीं है। कृपया WeatherGPT बैकएंड शुरू करके फिर प्रयास करें।",
    },
    "Telugu": {
        "search_location": "📍 ప్రదేశాన్ని వెతకండి", "temperature": "🌡️ ఉష్ణోగ్రత",
        "celsius": "సెల్సియస్ (°C)", "fahrenheit": "ఫారెన్‌హీట్ (°F)",
        "current_weather": "ప్రస్తుత వాతావరణం", "feels_like": "అనిపించే ఉష్ణోగ్రత",
        "todays_high": "ఈరోజు గరిష్ఠం", "todays_low": "ఈరోజు కనిష్ఠం",
        "weather_details": "📊 వాతావరణ వివరాలు", "humidity": "💧 తేమ",
        "wind": "💨 గాలి", "rain": "🌧️ వర్షం", "pressure": "🔵 వాయు పీడనం",
        "forecast": "📅 7 రోజుల వాతావరణ అంచనా", "today": "ఈరోజు",
        "assistant": "🤖 WeatherGPT", "assistant_desc": "వాతావరణం గురించి ఏదైనా అడగండి.",
        "chat_placeholder": "ఈరోజు వాతావరణం గురించి అడగండి...",
        "voice_received": "🎙️ వాయిస్ రికార్డింగ్ అందింది. దీన్ని వాతావరణ ప్రశ్నగా మార్చడానికి Speech-to-Text APIని కనెక్ట్ చేయండి.",
        "city_not_found": "❌ నగరం కనుగొనబడలేదు. దయచేసి సరైన నగరాన్ని నమోదు చేయండి.",
        "weather_error": "❌ వాతావరణ సమాచారం పొందలేకపోయాము. దయచేసి మళ్లీ ప్రయత్నించండి.",
        "weather_update": "🌤️ వాతావరణ సమాచారం", "condition": "పరిస్థితి",
        "main_title": "WeatherGPT 🌤️", "main_subtitle": "మీ తెలివైన వాతావరణ సహాయకుడు",
        "footer": "WeatherGPT • AI వాతావరణ సహాయకుడు • హ్యాకథాన్ ప్రోటోటైప్",
        "enter_city": "నగరాన్ని నమోదు చేయండి...", "language": "🌐 భాష",
        "loading_weather": "వాతావరణం లోడ్ అవుతోంది...", "hackathon": "హ్యాకథాన్ ప్రోటోటైప్",
        "weather_ai": "వాతావరణం + AI", "unknown": "తెలియదు",
        "backend_unavailable": "⚠️ AI బ్యాకెండ్ అందుబాటులో లేదు. దయచేసి WeatherGPT బ్యాకెండ్‌ను ప్రారంభించి మళ్లీ ప్రయత్నించండి.",
    },
    "Tamil": {
        "search_location": "📍 இடத்தைத் தேடுங்கள்", "temperature": "🌡️ வெப்பநிலை",
        "celsius": "செல்சியஸ் (°C)", "fahrenheit": "ஃபாரன்ஹீட் (°F)",
        "current_weather": "தற்போதைய வானிலை", "feels_like": "உணரப்படும் வெப்பநிலை",
        "todays_high": "இன்றைய அதிகபட்சம்", "todays_low": "இன்றைய குறைந்தபட்சம்",
        "weather_details": "📊 வானிலை விவரங்கள்", "humidity": "💧 ஈரப்பதம்",
        "wind": "💨 காற்று", "rain": "🌧️ மழை", "pressure": "🔵 காற்றழுத்தம்",
        "forecast": "📅 7 நாள் வானிலை முன்னறிவிப்பு", "today": "இன்று",
        "assistant": "🤖 WeatherGPT", "assistant_desc": "வானிலை பற்றி எதையும் கேளுங்கள்.",
        "chat_placeholder": "இன்றைய வானிலை பற்றி கேளுங்கள்...",
        "voice_received": "🎙️ குரல் பதிவு பெறப்பட்டது. இதை வானிலை கேள்வியாக மாற்ற Speech-to-Text API-ஐ இணைக்கவும்.",
        "city_not_found": "❌ நகரம் கிடைக்கவில்லை. சரியான நகரத்தை உள்ளிடவும்.",
        "weather_error": "❌ வானிலைத் தகவலைப் பெற முடியவில்லை. மீண்டும் முயற்சிக்கவும்.",
        "weather_update": "🌤️ வானிலை தகவல்", "condition": "நிலை",
        "main_title": "WeatherGPT 🌤️", "main_subtitle": "உங்கள் அறிவார்ந்த வானிலை துணை",
        "footer": "WeatherGPT • AI வானிலை உதவியாளர் • ஹேக்கத்தான் முன்மாதிரி",
        "enter_city": "நகரத்தை உள்ளிடவும்...", "language": "🌐 மொழி",
        "loading_weather": "வானிலை ஏற்றப்படுகிறது...", "hackathon": "ஹேக்கத்தான் முன்மாதிரி",
        "weather_ai": "வானிலை + AI", "unknown": "தெரியவில்லை",
        "backend_unavailable": "⚠️ AI பின்தளம் கிடைக்கவில்லை. WeatherGPT பின்தளத்தைத் தொடங்கி மீண்டும் முயற்சிக்கவும்.",
    },
    "Kannada": {
        "search_location": "📍 ಸ್ಥಳ ಹುಡುಕಿ", "temperature": "🌡️ ತಾಪಮಾನ",
        "celsius": "ಸೆಲ್ಸಿಯಸ್ (°C)", "fahrenheit": "ಫ್ಯಾರನ್‌ಹೀಟ್ (°F)",
        "current_weather": "ಪ್ರಸ್ತುತ ಹವಾಮಾನ", "feels_like": "ಅನುಭವವಾಗುವ ತಾಪಮಾನ",
        "todays_high": "ಇಂದಿನ ಗರಿಷ್ಠ", "todays_low": "ಇಂದಿನ ಕನಿಷ್ಠ",
        "weather_details": "📊 ಹವಾಮಾನ ವಿವರಗಳು", "humidity": "💧 ತೇವಾಂಶ",
        "wind": "💨 ಗಾಳಿ", "rain": "🌧️ ಮಳೆ", "pressure": "🔵 ವಾಯು ಒತ್ತಡ",
        "forecast": "📅 7 ದಿನಗಳ ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ", "today": "ಇಂದು",
        "assistant": "🤖 WeatherGPT", "assistant_desc": "ಹವಾಮಾನದ ಬಗ್ಗೆ ಏನು ಬೇಕಾದರೂ ಕೇಳಿ.",
        "chat_placeholder": "ಇಂದಿನ ಹವಾಮಾನದ ಬಗ್ಗೆ ಕೇಳಿ...",
        "voice_received": "🎙️ ಧ್ವನಿ ರೆಕಾರ್ಡಿಂಗ್ ಸ್ವೀಕರಿಸಲಾಗಿದೆ. ಇದನ್ನು ಹವಾಮಾನ ಪ್ರಶ್ನೆಯಾಗಿ ಪರಿವರ್ತಿಸಲು Speech-to-Text API ಸಂಪರ್ಕಿಸಿ.",
        "city_not_found": "❌ ನಗರ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಸರಿಯಾದ ನಗರವನ್ನು ನಮೂದಿಸಿ.",
        "weather_error": "❌ ಹವಾಮಾನ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "weather_update": "🌤️ ಹವಾಮಾನ ಮಾಹಿತಿ", "condition": "ಸ್ಥಿತಿ",
        "main_title": "WeatherGPT 🌤️", "main_subtitle": "ನಿಮ್ಮ ಬುದ್ಧಿವಂತ ಹವಾಮಾನ ಸಹಾಯಕ",
        "footer": "WeatherGPT • AI ಹವಾಮಾನ ಸಹಾಯಕ • ಹ್ಯಾಕಥಾನ್ ಪ್ರೋಟೋಟೈಪ್",
        "enter_city": "ನಗರವನ್ನು ನಮೂದಿಸಿ...", "language": "🌐 ಭಾಷೆ",
        "loading_weather": "ಹವಾಮಾನ ಲೋಡ್ ಆಗುತ್ತಿದೆ...", "hackathon": "ಹ್ಯಾಕಥಾನ್ ಪ್ರೋಟೋಟೈಪ್",
        "weather_ai": "ಹವಾಮಾನ + AI", "unknown": "ತಿಳಿದಿಲ್ಲ",
        "backend_unavailable": "⚠️ AI ಬ್ಯಾಕೆಂಡ್ ಲಭ್ಯವಿಲ್ಲ. WeatherGPT ಬ್ಯಾಕೆಂಡ್ ಅನ್ನು ಪ್ರಾರಂಭಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    },
    "Malayalam": {
        "search_location": "📍 സ്ഥലം തിരയുക", "temperature": "🌡️ താപനില",
        "celsius": "സെൽഷ്യസ് (°C)", "fahrenheit": "ഫാരൻഹീറ്റ് (°F)",
        "current_weather": "നിലവിലെ കാലാവസ്ഥ", "feels_like": "അനുഭവപ്പെടുന്ന താപനില",
        "todays_high": "ഇന്നത്തെ ഉയർന്ന താപനില", "todays_low": "ഇന്നത്തെ കുറഞ്ഞ താപനില",
        "weather_details": "📊 കാലാവസ്ഥാ വിവരങ്ങൾ", "humidity": "💧 ഈർപ്പം",
        "wind": "💨 കാറ്റ്", "rain": "🌧️ മഴ", "pressure": "🔵 മർദ്ദം",
        "forecast": "📅 7 ദിവസത്തെ കാലാവസ്ഥാ പ്രവചനം", "today": "ഇന്ന്",
        "assistant": "🤖 WeatherGPT", "assistant_desc": "കാലാവസ്ഥയെക്കുറിച്ച് എന്തും ചോദിക്കാം.",
        "chat_placeholder": "ഇന്നത്തെ കാലാവസ്ഥയെക്കുറിച്ച് ചോദിക്കുക...",
        "voice_received": "🎙️ ശബ്ദ റെക്കോർഡിംഗ് ലഭിച്ചു. ഇത് കാലാവസ്ഥാ ചോദ്യമാക്കി മാറ്റാൻ Speech-to-Text API ബന്ധിപ്പിക്കുക.",
        "city_not_found": "❌ നഗരം കണ്ടെത്താനായില്ല. സാധുവായ നഗരം നൽകുക.",
        "weather_error": "❌ കാലാവസ്ഥാ വിവരങ്ങൾ ലഭ്യമാക്കാൻ കഴിഞ്ഞില്ല. വീണ്ടും ശ്രമിക്കുക.",
        "weather_update": "🌤️ കാലാവസ്ഥാ അപ്‌ഡേറ്റ്", "condition": "അവസ്ഥ",
        "main_title": "WeatherGPT 🌤️", "main_subtitle": "നിങ്ങളുടെ ബുദ്ധിമാനായ കാലാവസ്ഥാ സഹായി",
        "footer": "WeatherGPT • AI കാലാവസ്ഥാ സഹായി • ഹാക്കത്തോൺ പ്രോട്ടോടൈപ്പ്",
        "enter_city": "നഗരം നൽകുക...", "language": "🌐 ഭാഷ",
        "loading_weather": "കാലാവസ്ഥ ലോഡ് ചെയ്യുന്നു...", "hackathon": "ഹാക്കത്തോൺ പ്രോട്ടോടൈപ്പ്",
        "weather_ai": "കാലാവസ്ഥ + AI", "unknown": "അജ്ഞാതം",
        "backend_unavailable": "⚠️ AI ബാക്കെൻഡ് ലഭ്യമല്ല. WeatherGPT ബാക്കെൻഡ് ആരംഭിച്ച് വീണ്ടും ശ്രമിക്കുക.",
    },
    "Marathi": {
    "search_location": "📍 स्थान शोधा",
    "temperature": "🌡️ तापमान",
    "celsius": "सेल्सिअस (°C)",
    "fahrenheit": "फॅरेनहाइट (°F)",
    "current_weather": "सध्याचे हवामान",
    "feels_like": "जाणवणारे तापमान",
    "todays_high": "आजचे कमाल",
    "todays_low": "आजचे किमान",
    "weather_details": "📊 हवामान तपशील",
    "humidity": "💧 आर्द्रता",
    "wind": "💨 वारा",
    "rain": "🌧️ पाऊस",
    "pressure": "🔵 हवेचा दाब",
    "forecast": "📅 7-दिवसांचा हवामान अंदाज",
    "today": "आज",
    "assistant": "🤖 WeatherGPT",
    "assistant_desc": "हवामानाबद्दल काहीही विचारा.",
    "chat_placeholder": "आजच्या हवामानाबद्दल विचारा...",
    "voice_received": "🎙️ आवाजाची नोंद प्राप्त झाली. ती हवामानाच्या प्रश्नात रूपांतरित करण्यासाठी Speech-to-Text API जोडा.",
    "city_not_found": "❌ शहर सापडले नाही. कृपया वैध शहराचे नाव प्रविष्ट करा.",
    "weather_error": "❌ हवामानाची माहिती मिळू शकली नाही. कृपया पुन्हा प्रयत्न करा.",
    "weather_update": "🌤️ हवामान अपडेट",
    "condition": "स्थिती",
    "main_title": "WeatherGPT 🌤️",
    "main_subtitle": "तुमचा बुद्धिमान हवामान सहाय्यक",
    "footer": "WeatherGPT • AI-सक्षम हवामान सहाय्यक • हॅकाथॉन प्रोटोटाइप",
    "enter_city": "शहर प्रविष्ट करा...",
    "language": "🌐 भाषा",
    "loading_weather": "हवामान लोड होत आहे...",
    "hackathon": "हॅकाथॉन प्रोटोटाइप",
    "weather_ai": "हवामान + AI",
    "unknown": "अज्ञात",
    "backend_unavailable": "⚠️ AI बॅकएंड उपलब्ध नाही. कृपया WeatherGPT बॅकएंड सुरू करून पुन्हा प्रयत्न करा.",
    },
}


# =============================================================
# WEATHER-CODE TRANSLATIONS — Open-Meteo WMO codes
# =============================================================

WEATHER_TRANSLATIONS = {
    "English": {
        0: ("☀️", "Clear Sky"), 1: ("🌤️", "Mainly Clear"),
        2: ("⛅", "Partly Cloudy"), 3: ("☁️", "Cloudy"),
        45: ("🌫️", "Foggy"), 48: ("🌫️", "Foggy"),
        51: ("🌦️", "Light Drizzle"), 53: ("🌦️", "Drizzle"),
        55: ("🌧️", "Heavy Drizzle"), 61: ("🌧️", "Light Rain"),
        63: ("🌧️", "Rain"), 65: ("🌧️", "Heavy Rain"),
        71: ("🌨️", "Light Snow"), 73: ("❄️", "Snow"),
        75: ("❄️", "Heavy Snow"), 80: ("🌦️", "Rain Showers"),
        81: ("🌧️", "Rain Showers"), 82: ("⛈️", "Heavy Rain Showers"),
        95: ("⛈️", "Thunderstorm"), 96: ("⛈️", "Thunderstorm"),
        99: ("⛈️", "Thunderstorm"),
    },
    "Hindi": {
        0: ("☀️", "साफ आसमान"), 1: ("🌤️", "मुख्यतः साफ"),
        2: ("⛅", "आंशिक बादल"), 3: ("☁️", "बादल छाए हुए"),
        45: ("🌫️", "कोहरा"), 48: ("🌫️", "कोहरा"),
        51: ("🌦️", "हल्की बूंदाबांदी"), 53: ("🌦️", "बूंदाबांदी"),
        55: ("🌧️", "तेज़ बूंदाबांदी"), 61: ("🌧️", "हल्की बारिश"),
        63: ("🌧️", "बारिश"), 65: ("🌧️", "तेज़ बारिश"),
        71: ("🌨️", "हल्की बर्फबारी"), 73: ("❄️", "बर्फबारी"),
        75: ("❄️", "तेज़ बर्फबारी"), 80: ("🌦️", "बारिश की बौछारें"),
        81: ("🌧️", "बारिश की बौछारें"), 82: ("⛈️", "तेज़ बारिश की बौछारें"),
        95: ("⛈️", "आंधी-तूफान"), 96: ("⛈️", "आंधी-तूफान"),
        99: ("⛈️", "आंधी-तूफान"),
    },
    "Telugu": {
        0: ("☀️", "ఆకాశం నిర్మలంగా ఉంది"), 1: ("🌤️", "ప్రధానంగా నిర్మలంగా ఉంది"),
        2: ("⛅", "పాక్షికంగా మేఘావృతం"), 3: ("☁️", "మేఘావృతం"),
        45: ("🌫️", "పొగమంచు"), 48: ("🌫️", "పొగమంచు"),
        51: ("🌦️", "తేలికపాటి జల్లులు"), 53: ("🌦️", "జల్లులు"),
        55: ("🌧️", "భారీ జల్లులు"), 61: ("🌧️", "తేలికపాటి వర్షం"),
        63: ("🌧️", "వర్షం"), 65: ("🌧️", "భారీ వర్షం"),
        71: ("🌨️", "తేలికపాటి మంచు"), 73: ("❄️", "మంచు"),
        75: ("❄️", "భారీ మంచు"), 80: ("🌦️", "వర్షపు జల్లులు"),
        81: ("🌧️", "వర్షపు జల్లులు"), 82: ("⛈️", "భారీ వర్షపు జల్లులు"),
        95: ("⛈️", "ఉరుములతో కూడిన వర్షం"), 96: ("⛈️", "ఉరుములతో కూడిన వర్షం"),
        99: ("⛈️", "ఉరుములతో కూడిన వర్షం"),
    },
    "Tamil": {
        0: ("☀️", "தெளிவான வானம்"), 1: ("🌤️", "பெரும்பாலும் தெளிவு"),
        2: ("⛅", "ஓரளவு மேகமூட்டம்"), 3: ("☁️", "மேகமூட்டம்"),
        45: ("🌫️", "மூடுபனி"), 48: ("🌫️", "மூடுபனி"),
        51: ("🌦️", "லேசான தூறல்"), 53: ("🌦️", "தூறல்"),
        55: ("🌧️", "கனமான தூறல்"), 61: ("🌧️", "லேசான மழை"),
        63: ("🌧️", "மழை"), 65: ("🌧️", "கனமழை"),
        71: ("🌨️", "லேசான பனிப்பொழிவு"), 73: ("❄️", "பனிப்பொழிவு"),
        75: ("❄️", "கனமான பனிப்பொழிவு"), 80: ("🌦️", "மழைத்தூறல்"),
        81: ("🌧️", "மழைத்தூறல்"), 82: ("⛈️", "கனமான மழைத்தூறல்"),
        95: ("⛈️", "இடியுடன் கூடிய மழை"), 96: ("⛈️", "இடியுடன் கூடிய மழை"),
        99: ("⛈️", "இடியுடன் கூடிய மழை"),
    },
    "Kannada": {
        0: ("☀️", "ಸ್ವಚ್ಛ ಆಕಾಶ"), 1: ("🌤️", "ಮುಖ್ಯವಾಗಿ ಸ್ವಚ್ಛ"),
        2: ("⛅", "ಭಾಗಶಃ ಮೋಡ ಕವಿದಿದೆ"), 3: ("☁️", "ಮೋಡ ಕವಿದಿದೆ"),
        45: ("🌫️", "ಮಂಜು"), 48: ("🌫️", "ಮಂಜು"),
        51: ("🌦️", "ಲಘು ತುಂತುರು ಮಳೆ"), 53: ("🌦️", "ತುಂತುರು ಮಳೆ"),
        55: ("🌧️", "ಭಾರಿ ತುಂತುರು ಮಳೆ"), 61: ("🌧️", "ಲಘು ಮಳೆ"),
        63: ("🌧️", "ಮಳೆ"), 65: ("🌧️", "ಭಾರಿ ಮಳೆ"),
        71: ("🌨️", "ಲಘು ಹಿಮಪಾತ"), 73: ("❄️", "ಹಿಮಪಾತ"),
        75: ("❄️", "ಭಾರಿ ಹಿಮಪಾತ"), 80: ("🌦️", "ಮಳೆಯ ತುಂತುರು"),
        81: ("🌧️", "ಮಳೆಯ ತುಂತುರು"), 82: ("⛈️", "ಭಾರಿ ಮಳೆಯ ತುಂತುರು"),
        95: ("⛈️", "ಗುಡುಗು ಸಹಿತ ಮಳೆ"), 96: ("⛈️", "ಗುಡುಗು ಸಹಿತ ಮಳೆ"),
        99: ("⛈️", "ಗುಡುಗು ಸಹಿತ ಮಳೆ"),
    },
    "Malayalam": {
        0: ("☀️", "തെളിഞ്ഞ ആകാശം"), 1: ("🌤️", "പ്രധാനമായും തെളിഞ്ഞത്"),
        2: ("⛅", "ഭാഗികമായി മേഘാവൃതം"), 3: ("☁️", "മേഘാവൃതം"),
        45: ("🌫️", "മൂടൽമഞ്ഞ്"), 48: ("🌫️", "മൂടൽമഞ്ഞ്"),
        51: ("🌦️", "നേരിയ ചാറ്റൽമഴ"), 53: ("🌦️", "ചാറ്റൽമഴ"),
        55: ("🌧️", "ശക്തമായ ചാറ്റൽമഴ"), 61: ("🌧️", "നേരിയ മഴ"),
        63: ("🌧️", "മഴ"), 65: ("🌧️", "ശക്തമായ മഴ"),
        71: ("🌨️", "നേരിയ മഞ്ഞുവീഴ്ച"), 73: ("❄️", "മഞ്ഞുവീഴ്ച"),
        75: ("❄️", "ശക്തമായ മഞ്ഞുവീഴ്ച"), 80: ("🌦️", "മഴച്ചാറ്റൽ"),
        81: ("🌧️", "മഴച്ചാറ്റൽ"), 82: ("⛈️", "ശക്തമായ മഴച്ചാറ്റൽ"),
        95: ("⛈️", "ഇടിമിന്നലോടുകൂടിയ മഴ"), 96: ("⛈️", "ഇടിമിന്നലോടുകൂടിയ മഴ"),
        99: ("⛈️", "ഇടിമിന്നലോടുകൂടിയ മഴ"),
    },
}


# =============================================================
# DAY TRANSLATIONS
# =============================================================

DAY_TRANSLATIONS = {
    "English": {"Monday": "Monday", "Tuesday": "Tuesday", "Wednesday": "Wednesday",
        "Thursday": "Thursday", "Friday": "Friday", "Saturday": "Saturday", "Sunday": "Sunday"},
    "Hindi": {"Monday": "सोमवार", "Tuesday": "मंगलवार", "Wednesday": "बुधवार",
        "Thursday": "गुरुवार", "Friday": "शुक्रवार", "Saturday": "शनिवार", "Sunday": "रविवार"},
    "Telugu": {"Monday": "సోమవారం", "Tuesday": "మంగళవారం", "Wednesday": "బుధవారం",
        "Thursday": "గురువారం", "Friday": "శుక్రవారం", "Saturday": "శనివారం", "Sunday": "ఆదివారం"},
    "Tamil": {"Monday": "திங்கள்", "Tuesday": "செவ்வாய்", "Wednesday": "புதன்",
        "Thursday": "வியாழன்", "Friday": "வெள்ளி", "Saturday": "சனி", "Sunday": "ஞாயிறு"},
    "Kannada": {"Monday": "ಸೋಮವಾರ", "Tuesday": "ಮಂಗಳವಾರ", "Wednesday": "ಬುಧವಾರ",
        "Thursday": "ಗುರುವಾರ", "Friday": "ಶುಕ್ರವಾರ", "Saturday": "ಶನಿವಾರ", "Sunday": "ಭಾನುವಾರ"},
    "Malayalam": {"Monday": "തിങ്കളാഴ്ച", "Tuesday": "ചൊവ്വാഴ്ച", "Wednesday": "ബുധനാഴ്ച",
        "Thursday": "വ്യാഴാഴ്ച", "Friday": "വെള്ളിയാഴ്ച", "Saturday": "ശനിയാഴ്ച", "Sunday": "ഞായറാഴ്ച"},
}


# =============================================================
# BACKEND RESPONSE LABELS (weather / risk / advisory cards)
# =============================================================

BACKEND_DETAIL_LABELS = {
    "English": {
        "details": "Weather Snapshot", "location": "Location", "date": "Date",
        "temperature": "Temperature", "rainfall": "Rainfall",
        "precip_probability": "Precipitation probability", "humidity": "Humidity",
        "wind": "Wind", "condition": "Condition", "risk": "Risk Assessment",
        "hazard": "Hazard", "level": "Level", "reason": "Reason",
        "action": "Recommended action", "advisory": "Crop Advisory", "crop": "Crop",
        "recommendation": "Recommendation", "none": "None", "low": "Low",
        "moderate": "Moderate", "high": "High", "critical": "Critical",
        "extreme_rain": "Extreme rain", "very_heavy_rain": "Very heavy rain",
        "heavy_rain": "Heavy rain", "severe_heat": "Severe heat", "heatwave": "Heatwave",
        "coldwave": "Coldwave", "damaging_wind": "Damaging wind", "high_wind": "High wind",
    },
    "Hindi": {
        "details": "मौसम स्नैपशॉट", "location": "स्थान", "date": "तारीख",
        "temperature": "तापमान", "rainfall": "वर्षा",
        "precip_probability": "वर्षा की संभावना", "humidity": "नमी", "wind": "हवा",
        "condition": "स्थिति", "risk": "जोखिम आकलन", "hazard": "खतरा", "level": "स्तर",
        "reason": "कारण", "action": "अनुशंसित कार्रवाई", "advisory": "फसल सलाह",
        "crop": "फसल", "recommendation": "सिफारिश", "none": "कोई नहीं", "low": "कम",
        "moderate": "मध्यम", "high": "उच्च", "critical": "गंभीर",
        "extreme_rain": "अत्यधिक वर्षा", "very_heavy_rain": "बहुत भारी वर्षा",
        "heavy_rain": "भारी वर्षा", "severe_heat": "भीषण गर्मी", "heatwave": "लू",
        "coldwave": "शीत लहर", "damaging_wind": "हानिकारक तेज़ हवा", "high_wind": "तेज़ हवा",
    },
    "Telugu": {
        "details": "వాతావరణ స్నాప్‌షాట్", "location": "ప్రదేశం", "date": "తేదీ",
        "temperature": "ఉష్ణోగ్రత", "rainfall": "వర్షపాతం",
        "precip_probability": "వర్షపాతం సంభావ్యత", "humidity": "తేమ", "wind": "గాలి",
        "condition": "పరిస్థితి", "risk": "ప్రమాద అంచనా", "hazard": "ప్రమాదం",
        "level": "స్థాయి", "reason": "కారణం", "action": "సిఫార్సు చేసిన చర్య",
        "advisory": "పంట సలహా", "crop": "పంట", "recommendation": "సిఫార్సు",
        "none": "ఏదీ లేదు", "low": "తక్కువ", "moderate": "మధ్యస్థం", "high": "అధికం",
        "critical": "తీవ్రమైనది", "extreme_rain": "అత్యంత భారీ వర్షం",
        "very_heavy_rain": "చాలా భారీ వర్షం", "heavy_rain": "భారీ వర్షం",
        "severe_heat": "తీవ్రమైన వేడి", "heatwave": "వడగాలులు", "coldwave": "చలి గాలులు",
        "damaging_wind": "నష్టకరమైన బలమైన గాలి", "high_wind": "బలమైన గాలి",
    },
    "Tamil": {
        "details": "வானிலை சுருக்கம்", "location": "இடம்", "date": "தேதி",
        "temperature": "வெப்பநிலை", "rainfall": "மழைப்பொழிவு",
        "precip_probability": "மழைக்கான வாய்ப்பு", "humidity": "ஈரப்பதம்", "wind": "காற்று",
        "condition": "நிலை", "risk": "ஆபத்து மதிப்பீடு", "hazard": "ஆபத்து", "level": "நிலை",
        "reason": "காரணம்", "action": "பரிந்துரைக்கப்பட்ட நடவடிக்கை",
        "advisory": "பயிர் ஆலோசனை", "crop": "பயிர்", "recommendation": "பரிந்துரை",
        "none": "எதுவுமில்லை", "low": "குறைவு", "moderate": "மிதமான", "high": "அதிகம்",
        "critical": "மிகவும் தீவிரம்", "extreme_rain": "மிகவும் கனமழை",
        "very_heavy_rain": "மிக கனமழை", "heavy_rain": "கனமழை",
        "severe_heat": "கடுமையான வெப்பம்", "heatwave": "வெப்ப அலை", "coldwave": "குளிர் அலை",
        "damaging_wind": "சேதம் ஏற்படுத்தும் பலத்த காற்று", "high_wind": "பலத்த காற்று",
    },
    "Kannada": {
        "details": "ಹವಾಮಾನ ಸ್ನ್ಯಾಪ್‌ಶಾಟ್", "location": "ಸ್ಥಳ", "date": "ದಿನಾಂಕ",
        "temperature": "ತಾಪಮಾನ", "rainfall": "ಮಳೆ", "precip_probability": "ಮಳೆಯ ಸಾಧ್ಯತೆ",
        "humidity": "ತೇವಾಂಶ", "wind": "ಗಾಳಿ", "condition": "ಸ್ಥಿತಿ",
        "risk": "ಅಪಾಯದ ಮೌಲ್ಯಮಾಪನ", "hazard": "ಅಪಾಯ", "level": "ಮಟ್ಟ", "reason": "ಕಾರಣ",
        "action": "ಶಿಫಾರಸು ಮಾಡಿದ ಕ್ರಮ", "advisory": "ಬೆಳೆ ಸಲಹೆ", "crop": "ಬೆಳೆ",
        "recommendation": "ಶಿಫಾರಸು", "none": "ಯಾವುದೂ ಇಲ್ಲ", "low": "ಕಡಿಮೆ",
        "moderate": "ಮಧ್ಯಮ", "high": "ಹೆಚ್ಚು", "critical": "ತೀವ್ರ",
        "extreme_rain": "ಅತ್ಯಂತ ಭಾರಿ ಮಳೆ", "very_heavy_rain": "ತುಂಬಾ ಭಾರಿ ಮಳೆ",
        "heavy_rain": "ಭಾರಿ ಮಳೆ", "severe_heat": "ತೀವ್ರ ಬಿಸಿ", "heatwave": "ಬಿಸಿಗಾಳಿ",
        "coldwave": "ಚಳಿಗಾಳಿ", "damaging_wind": "ಹಾನಿಕಾರಕ ಬಲವಾದ ಗಾಳಿ", "high_wind": "ಬಲವಾದ ಗಾಳಿ",
    },
    "Malayalam": {
        "details": "കാലാവസ്ഥാ സ്നാപ്പ്‌ഷോട്ട്", "location": "സ്ഥലം", "date": "തീയതി",
        "temperature": "താപനില", "rainfall": "മഴ", "precip_probability": "മഴയ്ക്കുള്ള സാധ്യത",
        "humidity": "ഈർപ്പം", "wind": "കാറ്റ്", "condition": "അവസ്ഥ",
        "risk": "അപകട വിലയിരുത്തൽ", "hazard": "അപകടം", "level": "നില", "reason": "കാരണം",
        "action": "ശുപാർശ ചെയ്യുന്ന നടപടി", "advisory": "വിള ഉപദേശം", "crop": "വിള",
        "recommendation": "ശുപാർശ", "none": "ഒന്നുമില്ല", "low": "കുറവ്",
        "moderate": "മിതമായ", "high": "ഉയർന്ന", "critical": "ഗുരുതരം",
        "extreme_rain": "അതിശക്തമായ മഴ", "very_heavy_rain": "വളരെ ശക്തമായ മഴ",
        "heavy_rain": "ശക്തമായ മഴ", "severe_heat": "കടുത്ത ചൂട്", "heatwave": "ഉഷ്ണതരംഗം",
        "coldwave": "ശീതതരംഗം", "damaging_wind": "നാശനഷ്ടമുണ്ടാക്കുന്ന ശക്തമായ കാറ്റ്",
        "high_wind": "ശക്തമായ കാറ്റ്",
    },
}


# =============================================================
# CSS
# =============================================================

st.markdown(
    """
    <style>
    .stApp { background-color: #0f172a; }
    .block-container { padding-top: 1.5rem; }

    .top-chat {
        background: linear-gradient(135deg, #172554, #1e3a8a);
        padding: 18px;
        border-radius: 20px;
        border: 1px solid #2563eb;
    }
    .top-chat h2 { margin: 0; color: white; font-size: 1.7rem; }
    .top-chat p { color: #dbeafe; margin-top: 5px; }

    .forecast-icon {
        font-size: 56px;
        line-height: 1.2;
        margin: 8px 0 10px 0;
        filter: drop-shadow(0 0 8px rgba(255, 255, 255, 0.10));
    }

    .big-temperature { font-size: 52px; font-weight: bold; }

    .centered-header { text-align: center; margin-bottom: 10px; }
    .centered-header h1 { margin-bottom: 0; }
    .centered-header p { color: #94a3b8; margin-top: 2px; }

    /* Detail cards rendered inline, inside a chat bubble */
    .bubble-card {
        border-radius: 16px;
        padding: 14px 18px;
        margin-top: 12px;
        border: 1px solid rgba(148, 163, 184, 0.22);
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.18);
    }
    .bubble-card-weather {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.16), rgba(30, 64, 175, 0.06));
        border-color: rgba(56, 189, 248, 0.35);
    }
    .bubble-card-risk {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.16), rgba(120, 53, 15, 0.05));
        border-color: rgba(245, 158, 11, 0.35);
    }
    .bubble-card-advisory {
        background: linear-gradient(135deg, rgba(34, 197, 94, 0.16), rgba(6, 78, 59, 0.05));
        border-color: rgba(34, 197, 94, 0.35);
    }
    .bubble-card-title {
        font-weight: 700;
        margin-bottom: 10px;
        font-size: 1.05rem;
        display: flex;
        align-items: center;
        gap: 8px;
        color: #f8fafc;
    }
    .bubble-icon {
        font-size: 1.7rem;
        line-height: 1;
        filter: drop-shadow(0 0 6px rgba(255, 255, 255, 0.12));
    }
    .bubble-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 20px;
        font-size: 0.92rem;
        color: #e2e8f0;
        margin-top: 4px;
    }
    .bubble-item {
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .bubble-item-emoji { font-size: 1.15rem; }
    .bubble-row b { color: #f8fafc; }
    .bubble-pill {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 3px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .bubble-pill-none, .bubble-pill-low { background: rgba(34, 197, 94, 0.20); color: #4ade80; }
    .bubble-pill-moderate { background: rgba(245, 158, 11, 0.22); color: #fbbf24; }
    .bubble-pill-high { background: rgba(239, 68, 68, 0.22); color: #f87171; }
    .bubble-pill-critical { background: rgba(239, 68, 68, 0.32); color: #fca5a5; }
    </style>
    """,
    unsafe_allow_html=True,
)


# =============================================================
# WEATHER API HELPERS — Open-Meteo, no API key required
# =============================================================

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

BACKEND_URL = os.getenv(
    "WEATHERGPT_BACKEND_URL", "http://127.0.0.1:8000"
).rstrip("/")

BACKEND_LANGUAGE_CODES = {
    "English": "en", "Hindi": "hi", "Telugu": "te",
    "Tamil": "ta", "Kannada": "kn", "Malayalam": "ml",
    "Marathi": "mr",
}


@st.cache_data(ttl=3600, show_spinner=False)
def get_coordinates(city: str):
    city = (city or "").strip()
    if not city:
        return None
    params = {"name": city, "count": 1, "language": "en", "format": "json"}
    try:
        response = requests.get(GEOCODE_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        return None
    results = data.get("results") or []
    if not results:
        return None
    result = results[0]
    try:
        return {
            "latitude": float(result["latitude"]),
            "longitude": float(result["longitude"]),
            "name": str(result["name"]),
            "country": str(result.get("country", "")),
        }
    except (KeyError, TypeError, ValueError):
        return None


@st.cache_data(ttl=600, show_spinner=False)
def get_weather(latitude: float, longitude: float):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,weather_code,surface_pressure,wind_speed_10m"
        ),
        "daily": (
            "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max,wind_speed_10m_max"
        ),
        "forecast_days": 7,
        "timezone": "auto",
    }
    try:
        response = requests.get(FORECAST_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        return None
    if not isinstance(data, dict) or "current" not in data or "daily" not in data:
        return None
    return data


def weather_description(code, language: str):
    table = WEATHER_TRANSLATIONS.get(language, WEATHER_TRANSLATIONS["English"])
    fallback = ("🌤️", LANGUAGES.get(language, LANGUAGES["English"])["unknown"])
    try:
        normalized_code = int(float(code))
    except (TypeError, ValueError):
        normalized_code = -1
    return table.get(normalized_code, fallback)


def safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value, default=0):
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def convert_temperature(value, unit_is_fahrenheit: bool):
    value = safe_float(value)
    return value * 9 / 5 + 32 if unit_is_fahrenheit else value


# =============================================================
# BACKEND CHAT — Groq + RAG + weather context + risk + advisory
# =============================================================

def ask_weathergpt_backend(question: str, city: str, language: str):
    """Send the user's question to the WeatherGPT FastAPI backend."""
    payload = {
        "message": question,
        "location": city,
        "language": BACKEND_LANGUAGE_CODES.get(language, "en"),
    }
    try:
        response = requests.post(f"{BACKEND_URL}/chat", json=payload, timeout=180)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        return {"error": str(exc)}
    except ValueError:
        return {"error": "Backend returned an invalid response."}


def _backend_text(language, key):
    return BACKEND_DETAIL_LABELS.get(language, BACKEND_DETAIL_LABELS["English"]).get(key, key)


def _backend_value(language, value):
    if value is None:
        return ""
    key = str(value).strip().lower()
    return BACKEND_DETAIL_LABELS.get(language, BACKEND_DETAIL_LABELS["English"]).get(key, value)


def render_backend_reply(result: dict, language: str, city: str, t: dict):
    """
    Render one backend reply *inside its own chat bubble*: the text answer,
    followed by compact inline cards for weather / risk / advisory context
    if the backend returned them. This is what keeps each answer visually
    self-contained instead of dumping details below the whole conversation.
    """
    if "error" in result:
        st.error(t["backend_unavailable"])
        return

    st.write(result.get("reply", t["weather_error"]))

    weather = result.get("weather") or {}
    risk = result.get("risk") or {}
    advisory = result.get("advisory")

    if weather:
        st.markdown(
            f"""
            <div class="bubble-card bubble-card-weather">
                <div class="bubble-card-title"><span class="bubble-icon">🌦️</span> {escape(_backend_text(language, 'details'))}</div>
                <div class="bubble-row">
                    <span class="bubble-item"><span class="bubble-item-emoji">📍</span><b>{escape(_backend_text(language, 'location'))}:</b> {escape(str(weather.get('location', city)))}</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">📅</span><b>{escape(_backend_text(language, 'date'))}:</b> {escape(str(weather.get('date', 'N/A')))}</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">🌡️</span><b>{escape(_backend_text(language, 'temperature'))}:</b> {safe_float(weather.get('temp_min_c')):.1f}°C – {safe_float(weather.get('temp_max_c')):.1f}°C</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">☁️</span><b>{escape(_backend_text(language, 'condition'))}:</b> {escape(str(weather.get('condition', t['unknown'])))}</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">🌧️</span><b>{escape(_backend_text(language, 'rainfall'))}:</b> {safe_float(weather.get('rainfall_mm')):.1f} mm</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">🌦️</span><b>{escape(_backend_text(language, 'precip_probability'))}:</b> {safe_float(weather.get('precipitation_probability_pct')):.0f}%</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">💧</span><b>{escape(_backend_text(language, 'humidity'))}:</b> {safe_float(weather.get('humidity_pct')):.0f}%</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">💨</span><b>{escape(_backend_text(language, 'wind'))}:</b> {safe_float(weather.get('wind_kmph')):.1f} km/h</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if risk:
        hazard = escape(str(_backend_value(language, risk.get("hazard", "none"))))
        level_raw = str(risk.get("level", "low")).strip().lower()
        level_display = escape(str(_backend_value(language, risk.get("level", "low"))))
        pill_class = level_raw if level_raw in {"low", "moderate", "high", "critical"} else "none"
        reason = escape(str(risk.get("reason", "")))
        action = escape(str(risk.get("recommended_action", "")))
        st.markdown(
            f"""
            <div class="bubble-card bubble-card-risk">
                <div class="bubble-card-title"><span class="bubble-icon">⚠️</span> {escape(_backend_text(language, 'risk'))}</div>
                <div class="bubble-row">
                    <span class="bubble-item"><span class="bubble-item-emoji">🚨</span><b>{escape(_backend_text(language, 'hazard'))}:</b> {hazard}</span>
                    <span class="bubble-pill bubble-pill-{pill_class}">{escape(_backend_text(language, 'level'))}: {level_display}</span>
                </div>
                <div class="bubble-row" style="margin-top:8px;">
                    <span class="bubble-item"><span class="bubble-item-emoji">📝</span><b>{escape(_backend_text(language, 'reason'))}:</b> {reason}</span>
                </div>
                <div class="bubble-row" style="margin-top:4px;">
                    <span class="bubble-item"><span class="bubble-item-emoji">✅</span><b>{escape(_backend_text(language, 'action'))}:</b> {action}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if advisory:
        crop = escape(str(advisory.get("crop", "")))
        adv_hazard = escape(str(_backend_value(language, advisory.get("hazard", ""))))
        recommendation = escape(str(advisory.get("recommendation", "")))
        st.markdown(
            f"""
            <div class="bubble-card bubble-card-advisory">
                <div class="bubble-card-title"><span class="bubble-icon">🌾</span> {escape(_backend_text(language, 'advisory'))}</div>
                <div class="bubble-row">
                    <span class="bubble-item"><span class="bubble-item-emoji">🌱</span><b>{escape(_backend_text(language, 'crop'))}:</b> {crop}</span>
                    <span class="bubble-item"><span class="bubble-item-emoji">⚠️</span><b>{escape(_backend_text(language, 'hazard'))}:</b> {adv_hazard}</span>
                </div>
                <div class="bubble-row" style="margin-top:8px;">
                    <span class="bubble-item"><span class="bubble-item-emoji">💡</span><b>{escape(_backend_text(language, 'recommendation'))}:</b> {recommendation}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# =============================================================
# SESSION STATE
# =============================================================

if "language" not in st.session_state:
    st.session_state.language = "English"

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # list of {"question": str, "backend_result": dict}


# =============================================================
# LANGUAGE SELECTOR
# =============================================================

_, lang_col = st.columns([8, 2])

with lang_col:
    language_options = list(LANGUAGES.keys())
    selected_language = st.selectbox(
        "🌐 Language",
        language_options,
        index=language_options.index(st.session_state.language),
        key="language_selector",
    )

if selected_language != st.session_state.language:
    st.session_state.language = selected_language
    st.rerun()

language = st.session_state.language
t = LANGUAGES[language]


# =============================================================
# SIDEBAR
# =============================================================

with st.sidebar:
    st.title("🌤️ WeatherGPT")
    st.caption(t["assistant_desc"])
    st.divider()

    city = st.text_input(
        t["search_location"], value="Hyderabad", placeholder=t["enter_city"],
    ).strip()

    unit = st.selectbox(t["temperature"], [t["celsius"], t["fahrenheit"]])

    st.divider()
    st.caption(t["hackathon"])
    st.caption(t["weather_ai"])


# =============================================================
# FETCH LOCATION + WEATHER + COMPUTE EVERYTHING UP FRONT
# (computed above the chat UI so the reply has data ready immediately,
#  and everything below the chat box naturally renders after it)
# =============================================================

with st.spinner(t["loading_weather"]):
    location = get_coordinates(city)

if location is None:
    st.error(t["city_not_found"])
    st.stop()

with st.spinner(t["loading_weather"]):
    weather = get_weather(location["latitude"], location["longitude"])

if weather is None:
    st.error(t["weather_error"])
    st.stop()

current = weather.get("current", {})
daily = weather.get("daily", {})

daily_times = daily.get("time") or []
daily_codes = daily.get("weather_code") or []
daily_highs_raw = daily.get("temperature_2m_max") or []
daily_lows_raw = daily.get("temperature_2m_min") or []
daily_rain_raw = daily.get("precipitation_probability_max") or []
daily_wind_raw = daily.get("wind_speed_10m_max") or []

forecast_count = min(
    7, len(daily_times), len(daily_codes), len(daily_highs_raw),
    len(daily_lows_raw), len(daily_rain_raw), len(daily_wind_raw),
)

if forecast_count == 0:
    st.error(t["weather_error"])
    st.stop()

unit_is_fahrenheit = unit == t["fahrenheit"]
symbol = "°F" if unit_is_fahrenheit else "°C"

current_temp = convert_temperature(current.get("temperature_2m"), unit_is_fahrenheit)
feels_like = convert_temperature(current.get("apparent_temperature"), unit_is_fahrenheit)

highs = [convert_temperature(v, unit_is_fahrenheit) for v in daily_highs_raw[:forecast_count]]
lows = [convert_temperature(v, unit_is_fahrenheit) for v in daily_lows_raw[:forecast_count]]

current_code = safe_int(current.get("weather_code"))
icon, condition = weather_description(current_code, language)

current_humidity = safe_float(current.get("relative_humidity_2m"))
current_wind = safe_float(current.get("wind_speed_10m"))
current_precipitation = safe_float(current.get("precipitation"))
current_pressure = safe_float(current.get("surface_pressure"))

rain_chance_today = safe_int(daily_rain_raw[0])

location_name = escape(location["name"])
country_name = escape(location["country"])


# =============================================================
# TOP SECTION — CENTERED TITLE, CHATBOT CENTERED + WIDER BELOW IT
# =============================================================

st.markdown(
    f"""
    <div class="centered-header">
        <h1>{escape(t["main_title"])}</h1>
        <p>{escape(t["main_subtitle"])}</p>
        <p>📍 {location_name}, {country_name}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Wider centered column for the chatbot — narrow gutters on each side
# instead of a half-width side column, so it fills more of the screen.
_, chatbot_col, _ = st.columns([1, 10, 1])

with chatbot_col:
    st.markdown(
        f"""
        <div class="top-chat">
            <h2>{escape(t["assistant"])}</h2>
            <p>{escape(t["assistant_desc"])}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    chat_col, voice_col = st.columns([6, 1])

    with chat_col:
        question = st.chat_input(t["chat_placeholder"])

    with voice_col:
        if hasattr(st, "audio_input"):
            audio = st.audio_input("🎙️", label_visibility="collapsed")
        else:
            audio = None
            st.caption("🎙️")

    if audio:
        st.info(t["voice_received"])

    if question:
        backend_result = ask_weathergpt_backend(question, city, language)
        st.session_state.chat_history.append(
            {"question": question, "backend_result": backend_result}
        )

    # Render the conversation right here, directly under the input box —
    # this keeps replies "attached" to the chat box instead of falling to
    # the bottom of the page after the forecast section. Each assistant
    # bubble carries its own weather / risk / advisory cards inline.
    if st.session_state.chat_history:
        with st.container(height=500):
            for entry in st.session_state.chat_history:
                st.chat_message("user").write(entry["question"])
                with st.chat_message("assistant"):
                    render_backend_reply(entry["backend_result"], language, city, t)


# =============================================================
# CURRENT WEATHER  (renders below the chat box, pushed down naturally)
# =============================================================

with st.container(border=True):
    st.subheader(f"📍 {location_name}, {country_name}")
    st.divider()

    left, right = st.columns([2, 1])

    with left:
        st.caption(t["current_weather"])
        st.markdown(
            f'<div class="big-temperature">{current_temp:.1f}{symbol}</div>',
            unsafe_allow_html=True,
        )
        st.subheader(f"{icon} {condition}")
        st.write(f"{t['feels_like']} **{feels_like:.1f}{symbol}**")

    with right:
        if highs and lows:
            st.metric(t["todays_high"], f"{highs[0]:.1f}{symbol}")
            st.metric(t["todays_low"], f"{lows[0]:.1f}{symbol}")
        else:
            st.caption(t["weather_error"])

    st.divider()
    st.subheader(t["weather_details"])

    d1, d2, d3, d4 = st.columns(4)
    d1.metric(t["humidity"], f"{current_humidity:.0f}%")
    d2.metric(t["wind"], f"{current_wind:.1f} km/h")
    d3.metric(t["rain"], f"{current_precipitation:.1f} mm")
    d4.metric(t["pressure"], f"{current_pressure:.0f} hPa")


# =============================================================
# 7-DAY FORECAST
# =============================================================

st.write("")
st.subheader(t["forecast"])

forecast_columns = st.columns(forecast_count)
try:
    first_forecast_date = datetime.strptime(daily_times[0], "%Y-%m-%d").date()
except (TypeError, ValueError):
    st.error(t["weather_error"])
    st.stop()

for i, col in enumerate(forecast_columns):
    forecast_date = datetime.strptime(daily_times[i], "%Y-%m-%d").date()

    if forecast_date == first_forecast_date:
        day = t["today"]
    else:
        english_day = forecast_date.strftime("%A")
        day = DAY_TRANSLATIONS[language].get(english_day, english_day)

    formatted_date = forecast_date.strftime("%d %b %Y")
    day_icon, day_condition = weather_description(daily_codes[i], language)

    day_high = safe_float(highs[i])
    day_low = safe_float(lows[i])
    day_rain = safe_int(daily_rain_raw[i])
    day_wind = safe_float(daily_wind_raw[i])

    with col:
        with st.container(border=True):
            st.markdown(f"### {day}")
            st.caption(formatted_date)
            st.markdown(
                f"<div class='forecast-icon'>{escape(day_icon)}</div>",
                unsafe_allow_html=True,
            )
            st.write(day_condition)
            st.markdown(f"**{day_high:.1f}{symbol}**")
            st.caption(f"{t['todays_low']}: {day_low:.1f}{symbol}")
            st.write(f"☔ {t['rain']}: {day_rain}%")
            st.write(f"💨 {t['wind']}: {day_wind:.1f} km/h")


# =============================================================
# FOOTER
# =============================================================

st.divider()
st.caption(t["footer"])