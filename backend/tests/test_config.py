import pytest

from app.config import SAMPLE_FILE, Settings


def test_defaults():
    assert Settings.from_env({}) == Settings(stream_mode="live", replay_speed=1.0)


def test_values_are_read():
    env = {"STREAM_MODE": "replay", "REPLAY_SPEED": "2.5", "WIKIMEDIA_CONTACT": "me"}
    assert Settings.from_env(env) == Settings(
        stream_mode="replay", replay_speed=2.5, contact="me"
    )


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
    ],
)
def test_wrong_values_give_a_clear_error(name, value):
    with pytest.raises(ValueError, match=name):
        Settings.from_env({name: value})


def test_sample_file_exists():
    assert SAMPLE_FILE.is_file()
