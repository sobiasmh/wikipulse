"""Settings, read once from environment variables when the app starts."""

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONTACT = "https://github.com/sobiasmh/wikipulse"
SAMPLE_FILE = Path(__file__).parents[2] / "data" / "sample_events.jsonl"


@dataclass(frozen=True)
class Settings:
    stream_mode: str = "live"  # "live" or "replay"
    replay_speed: float = 1.0  # 5 means five times faster than the recording
    contact: str = DEFAULT_CONTACT  # sent to Wikimedia, so they can reach the owner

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

        return cls(stream_mode=stream_mode, replay_speed=replay_speed, contact=contact)
