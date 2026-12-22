from datetime import UTC, datetime

from dj_angles.templatetags.dj_angles import dateformat


def test_p():
    expected = "PM"

    dt = datetime(2025, 3, 15, 14, 3, 6, tzinfo=UTC)
    actual = dateformat(dt, "%p")

    assert actual == expected


def test_d():
    expected = "15"

    dt = datetime(2025, 3, 15, 14, 3, 6, tzinfo=UTC)
    actual = dateformat(dt, "%d")

    assert actual == expected
