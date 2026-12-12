from app.config import _poll_interval


def test_poll_interval_defaults_to_30_for_invalid_values():
    assert _poll_interval("not-a-number") == 30
    assert _poll_interval("") == 30


def test_poll_interval_keeps_minimum_of_10_seconds():
    assert _poll_interval("1") == 10
    assert _poll_interval("10") == 10


def test_poll_interval_accepts_valid_value():
    assert _poll_interval("45") == 45
