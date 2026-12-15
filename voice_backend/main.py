import os
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client
from google import genai


# =====================================
# CONFIGURATION
# =====================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")

FRONTEND_ORIGIN = os.environ.get(
    "FRONTEND_ORIGIN",
    "http://localhost:8000"
)

MODEL_NAME = "gemini-4-live"

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise RuntimeError("Supabase configuration is missing")


# =====================================
# CLIENTS
# =====================================

gemini_client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options={"api_version": "v1beta"}
)

supabase_client = create_client(
    SUPABASE_URL,
    SUPABASE_ANON_KEY
)


# =====================================
# FASTAPI
# =====================================

app = FastAPI(
    title="Daily Journal Voice API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_ORIGIN,
        "http://localhost:8000"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


# =====================================
# REQUEST MODEL
# =====================================

class TokenRequest(BaseModel):
    voice: str = "Kore"


ALLOWED_VOICES = {
    "Kore",
    "Puck"
}


# =====================================
# HEALTH CHECK
# =====================================

@app.get("/")
def home():
    return {
        "status": "online",
        "service": "Daily Journal Voice API"
    }


# =====================================
# CREATE SECURE GEMINI TOKEN
# =====================================

@app.post("/api/live-token")
def create_live_token(
    request: TokenRequest,
    authorization: str = Header(default="")
):

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Login required."
        )

    access_token = authorization.replace(
        "Bearer ",
        "",
        1
    ).strip()

    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="Invalid access token."
        )

    # Verify Supabase user
    try:

        user_response = supabase_client.auth.get_user(
            access_token
        )

        user = user_response.user

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid user."
            )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Authentication failed."
        )

    # Validate voice
    if request.voice not in ALLOWED_VOICES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported voice."
        )

    # System instructions
    instructions = """
    You are Daily Journal AI Voice Assistant.

    You are a friendly, helpful personal journal assistant.

    Speak naturally in Bengali or English.
    Automatically understand the user's language.
    If the user speaks Bengali, reply in Bengali.
    If the user speaks English, reply in English.

    Help users discuss their daily experiences,
    emotions, memories, personal goals and journals.

    Be kind, respectful and supportive.

    Do not claim to access saved journal entries
    unless the user provides their content.

    Never reveal API keys, passwords or private data.
    Keep responses conversational and reasonably short.
    """

    now = datetime.now(timezone.utc)

    # Create a short-lived token
    try:

        token = gemini_client.auth_tokens.create(
            config={
                "uses": 1,

                "expire_time": (
                    now + timedelta(minutes=30)
                ),

                "new_session_expire_time": (
                    now + timedelta(minutes=1)
                ),

                "live_connect_constraints": {

                    "model": MODEL_NAME,

                    "config": {

                        "response_modalities": [
                            "AUDIO"
                        ],

                        "system_instruction": instructions,

                        "input_audio_transcription": {},

                        "output_audio_transcription": {},

                        "speech_config": {

                            "voice_config": {

                                "prebuilt_voice_config": {

                                    "voice_name": request.voice

                                }

                            }

                        }

                    }

                }

            }
        )

        return {
            "token": token.name,
            "model": MODEL_NAME,
            "voice": request.voice,
            "user_id": str(user.id)
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail="Gemini token creation failed: " + str(error)
        )
