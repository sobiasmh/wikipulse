"""Settings, read once from environment variables when the app starts."""

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONTACT = "https://github.com/sobiasmh/wikipulse"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
SAMPLE_FILE = Path(__file__).parents[2] / "data" / "sample_events.jsonl"


@dataclass(frozen=True)
class Settings:
    stream_mode: str = "live"  # "live" or "replay"
    replay_speed: float = 1.0  # 5 means five times faster than the recording
    contact: str = DEFAULT_CONTACT  # sent to Wikimedia, so they can reach the owner
    # repr=False keeps the key out of logs if the settings are ever printed.
    gemini_api_key: str = field(default="", repr=False)  # empty means use the fake AI
    gemini_model: str = DEFAULT_GEMINI_MODEL
    # A little below Gemini's free limits, which were 15 and 500 in December 2026.
    ai_calls_per_minute: int = 10
    ai_calls_per_day: int = 450

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "Settings":
        """Read the settings, failing straight away with a clear message if one is wrong."""
        stream_mode = env.get("STREAM_MODE", "live")
        if stream_mode not in ("live", "replay"):
            raise ValueError(f"STREAM_MODE must be 'live' or 'replay', not {stream_mode!r}")

        speed_text = env.get("REPLAY_SPEED", "1")
        try:
            replay_speed = float(speed_text)
        except ValueError:
            replay_speed = 0
        if not 0 < replay_speed < math.inf:
            raise ValueError(f"REPLAY_SPEED must be a number above 0, not {speed_text!r}")

        contact = env.get("WIKIMEDIA_CONTACT", DEFAULT_CONTACT).strip()
        if not contact:
            raise ValueError("WIKIMEDIA_CONTACT must not be empty")

        gemini_api_key = env.get("GEMINI_API_KEY", "").strip()
        if not gemini_api_key.isascii():
            # Do not show the value: it is a secret.
            raise ValueError("GEMINI_API_KEY contains characters that cannot be in a key")

        return cls(
            stream_mode=stream_mode,
            replay_speed=replay_speed,
            contact=contact,
            gemini_api_key=gemini_api_key,
            gemini_model=env.get("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL,
            ai_calls_per_minute=_whole_number(env, "AI_CALLS_PER_MINUTE", default=10),
            ai_calls_per_day=_whole_number(env, "AI_CALLS_PER_DAY", default=450),
        )


def _whole_number(env: Mapping[str, str], name: str, default: int) -> int:
    text = env.get(name, str(default))
    try:
        number = int(text)
    except ValueError:
        number = 0
    if number < 1:
        raise ValueError(f"{name} must be a whole number above 0, not {text!r}")
    return number
