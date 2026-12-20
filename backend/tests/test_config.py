import pytest

from app.config import SAMPLE_FILE, Settings


def test_defaults():
    assert Settings.from_env({}) == Settings(stream_mode="live", replay_speed=1.0)


def test_values_are_read():
    env = {
        "STREAM_MODE": "replay",
        "REPLAY_SPEED": "2.5",
        "WIKIMEDIA_CONTACT": "me",
        "GEMINI_API_KEY": "secret",
        "GEMINI_MODEL": "other-model",
        "AI_CALLS_PER_MINUTE": "3",
        "AI_CALLS_PER_DAY": "50",
    }
    assert Settings.from_env(env) == Settings(
        stream_mode="replay",
        replay_speed=2.5,
        contact="me",
        gemini_api_key="secret",
        gemini_model="other-model",
        ai_calls_per_minute=3,
        ai_calls_per_day=50,
    )


def test_key_is_hidden_when_settings_are_printed():
    assert "secret" not in repr(Settings(gemini_api_key="secret"))


def test_strange_key_is_rejected_without_showing_it():
    with pytest.raises(ValueError, match="GEMINI_API_KEY") as error:
        Settings.from_env({"GEMINI_API_KEY": "sécret"})
    assert "sécret" not in str(error.value)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("STREAM_MODE", "liev"),
        ("REPLAY_SPEED", "fast"),
        ("REPLAY_SPEED", "0"),
        ("REPLAY_SPEED", "-1"),
        ("REPLAY_SPEED", "nan"),
        ("REPLAY_SPEED", "inf"),
        ("WIKIMEDIA_CONTACT", " "),
        ("AI_CALLS_PER_MINUTE", "0"),
        ("AI_CALLS_PER_DAY", "many"),
    ],
)
def test_wrong_values_give_a_clear_error(name, value):
    with pytest.raises(ValueError, match=name):
        Settings.from_env({name: value})


def test_sample_file_exists():
    assert SAMPLE_FILE.is_file()
