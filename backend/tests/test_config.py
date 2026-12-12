from app.config import _poll_interval


def test_poll_interval_defaults_to_30_for_invalid_values():
    assert _poll_interval("not-a-number") == 30
    assert _poll_interval("") == 30


def test_poll_interval_keeps_minimum_of_10_seconds():
    assert _poll_interval("1") == 10
    assert _poll_interval("10") == 10


def test_poll_interval_accepts_valid_value():
    assert _poll_interval("45") == 45


def test_admin_token_validation():
    from app.config import admin_token_problem
    assert admin_token_problem("") is not None
    assert admin_token_problem("replace-with-a-long-random-secret") is not None
    assert "at least" in admin_token_problem("short")
    assert admin_token_problem("a" * 32) is None


def test_retention_days():
    from app.config import _retention_days
    assert _retention_days("x") == 30
    assert _retention_days("-5") == 0
    assert _retention_days("7") == 7
