# WeatherGPT

WeatherGPT is a multilingual weather assistant prototype for a hackathon. The
canonical demo uses the FastAPI backend with one of the Streamlit frontends.

## Setup

Activate the project environment and install dependencies:

```bash
source venv/bin/activate
pip install -r requirements.txt
```

Copy `backend/.env.example` to `backend/.env` and set `GROQ_API_KEY`.

## Run the Demo

Start the backend from the repository root:

```bash
uvicorn backend.app.main:app --reload
```

In a second terminal, start the preferred multilingual frontend:

```bash
streamlit run Frontend_UI_patched_multilingual.py
```

The frontend uses `http://127.0.0.1:8000` by default. For another backend
address, set `WEATHERGPT_BACKEND_URL` before starting Streamlit:

```bash
WEATHERGPT_BACKEND_URL=http://localhost:8000 \
streamlit run Frontend_UI_patched_multilingual.py
```

The alternate frontend remains available with:

```bash
streamlit run weathergpt_app_backend_connected.py
```

## Optional Utilities

Run the standalone CLI:

```bash
python weathergpt_cli.py
```

Refresh the Chroma forecast collection:

```bash
python -m backend.scripts.load_forecast_data
```

Load the historical temperature dataset:

```bash
python -m backend.scripts.load_historical_data
```

The CLI and data loaders are supporting utilities; the FastAPI plus Streamlit
path is the primary integrated demo.