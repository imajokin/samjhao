"""Reads the settings and works out which keys are set.

Every setting is optional. With nothing set, the app still starts and the
home screen says that keys are not set. Keys are read here and nowhere else,
and no function in this file ever returns a key to the browser.
"""

import os
from dataclasses import dataclass

# The links shown on the no-keys screen. Reviewers start the app with no .env
# file, so these must live in the code. They are filled in before submission.
DEFAULT_LIVE_DEMO_URL = "https://samjhao.14061406.xyz"
DEFAULT_VIDEO_URL = "https://youtu.be/lLmkP5Le6P8"

# The judging model and OpenRouter's address. Shubham switched to Claude
# Sonnet 5.5 on 27 Nov 2026, after Haiku 5.5 credited a wrong explanation.
# Both can be changed with one setting if a model gets costly or is withdrawn.
DEFAULT_LLM_MODEL = "anthropic/claude-sonnet-5.5"
DEFAULT_LLM_BASE_URL = "https://openrouter.ai/api/v1"

# Sarvam speech. The regular speech-to-text model (not Dictate), and the two
# voices Shubham picked by ear on 27 Nov 2026.
DEFAULT_STT_MODEL = "saaras:v4"
DEFAULT_STT_MODE = "codemix"
DEFAULT_TTS_MODEL = "bulbul:v3"
DEFAULT_TTS_VOICE_MALE = "shubh"
DEFAULT_TTS_VOICE_FEMALE = "ritu"


def _text(name: str, default: str = "") -> str:
    """A setting as text. Blank or missing gives the default."""
    value = os.environ.get(name, "").strip()
    return value or default


def _key(name: str) -> str:
    """A secret key. The placeholder from .env.example counts as not set."""
    value = _text(name)
    return "" if value.startswith("your-") and value.endswith("-here") else value


def _number(name: str, default: int) -> int:
    """A setting as a whole number. A bad value gives the default, not a crash."""
    try:
        value = int(_text(name, str(default)))
    except ValueError:
        return default
    return value if value > 0 else default


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str
    llm_model: str
    llm_base_url: str
    llm_thinking: bool
    sarvam_api_key: str
    sarvam_stt_model: str
    sarvam_stt_mode: str
    sarvam_tts_model: str
    sarvam_tts_voice_male: str
    sarvam_tts_voice_female: str
    live_demo_url: str
    video_url: str
    session_ttl_minutes: int
    rate_limit_per_minute: int
    daily_request_cap: int
    daily_model_call_cap: int
    speak_max_chars: int
    dev_viewer: bool
    feedback_db: str  # where friends' ratings are kept (a file; on Railway, on a volume)
    feedback_key: str  # the password for the private feedback page; blank = page off

    @property
    def judging(self) -> bool:
        """True when the language model key is set."""
        return bool(self.openrouter_api_key)

    @property
    def speech(self) -> bool:
        """True when the speech key is set."""
        return bool(self.sarvam_api_key)

    def missing_keys(self) -> list[str]:
        """Names of the keys that are not set. Names only, never values."""
        missing = []
        if not self.judging:
            missing.append("OPENROUTER_API_KEY")
        if not self.speech:
            missing.append("SARVAM_API_KEY")
        return missing

    def public(self) -> dict:
        """What the browser is allowed to know. Contains no key."""
        from app.tutor.strings import LANGUAGES, STRINGS

        # The few fixed phrases the page itself shows, in each language.
        page_keys = (
            "thinking", "thinking_writing", "thinking_topic", "thinking_question", "thinking_hint",
            "new_topic_button", "rerecord_button", "not_heard", "give_up_button",
            "jump_button", "question_label", "recap_title", "recap_loading",
            "video_soon", "listen_button",
        )
        phrases = {
            lang: {key: STRINGS[key][lang] for key in page_keys} for lang in LANGUAGES
        }
        return {
            "phrases": phrases,
            "judging": self.judging,
            "speech": self.speech,
            "live_demo_url": self.live_demo_url,
            "video_url": self.video_url,
        }


def load_settings() -> Settings:
    return Settings(
        openrouter_api_key=_key("OPENROUTER_API_KEY"),
        llm_model=_text("LLM_MODEL", DEFAULT_LLM_MODEL),
        llm_base_url=_text("LLM_BASE_URL", DEFAULT_LLM_BASE_URL),
        # Off by default since 4 Dec 2026: "off" asks for the lightest thinking
        # level, which halved the wait per reply in testing. Only "on" gives full
        # thinking; anything else ("no", "false", a typo) stays on the fast setting.
        llm_thinking=_text("LLM_THINKING", "off").lower() == "on",
        sarvam_api_key=_key("SARVAM_API_KEY"),
        sarvam_stt_model=_text("SARVAM_STT_MODEL", DEFAULT_STT_MODEL),
        sarvam_stt_mode=_text("SARVAM_STT_MODE", DEFAULT_STT_MODE),
        sarvam_tts_model=_text("SARVAM_TTS_MODEL", DEFAULT_TTS_MODEL),
        sarvam_tts_voice_male=_text("SARVAM_TTS_VOICE_MALE", DEFAULT_TTS_VOICE_MALE),
        sarvam_tts_voice_female=_text("SARVAM_TTS_VOICE_FEMALE", DEFAULT_TTS_VOICE_FEMALE),
        live_demo_url=_text("LIVE_DEMO_URL", DEFAULT_LIVE_DEMO_URL),
        video_url=_text("VIDEO_URL", DEFAULT_VIDEO_URL),
        session_ttl_minutes=_number("SESSION_TTL_MINUTES", 30),
        rate_limit_per_minute=_number("RATE_LIMIT_PER_MINUTE", 30),
        daily_request_cap=_number("DAILY_REQUEST_CAP", 2000),
        # Paid model calls per day. One learner turn is usually one call.
        daily_model_call_cap=_number("DAILY_MODEL_CALL_CAP", 400),
        # Longest text turned into speech in one request.
        speak_max_chars=min(_number("SPEAK_MAX_CHARS", 600), 2500),
        # A page that shows the current conversations, for the developer only.
        # Off unless switched on. Never switch it on for the public link.
        dev_viewer=_text("DEV_VIEWER").lower() == "on",
        # Ratings and comments from people testing Samjhao. Nothing a learner
        # says is stored, only what they type into the feedback box.
        feedback_db=_text("FEEDBACK_DB", "data/feedback.sqlite3"),
        feedback_key=_key("FEEDBACK_KEY"),
    )
