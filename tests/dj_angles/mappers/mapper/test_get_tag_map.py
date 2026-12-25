from unittest.mock import patch

import pytest

from dj_angles.mappers.mapper import TagMap, get_tag_map
from dj_angles.mappers.thirdparty import map_compress


def test_default():
    expected = "default_mapper"
    actual = get_tag_map()

    assert len(actual) == 30

    # Check for optional mappers
    assert "partial" in actual
    assert "bird" in actual
    assert "component" in actual

    # Check for default mapper
    assert actual[None].__name__ == expected


def test_none_default_mapper(settings):
    settings.ANGLES["default_mapper"] = None

    actual = get_tag_map()

    assert len(actual) == 29

    # Check for optional mappers
    assert "partial" in actual
    assert "bird" in actual
    assert "component" in actual

    # Check that there is no default mapper
    assert actual.get(None) is None


def test_django_6_version_enables_partial():
    with (
        patch("dj_angles.mappers.mapper.django.VERSION", (6, 0, 0)),
        patch("dj_angles.mappers.mapper.is_module_available", return_value=False),
    ):
        tag_map = TagMap()
        assert "partial" in tag_map


def test_django_old_version_disables_partial():
    with (
        patch("dj_angles.mappers.mapper.django.VERSION", (4, 2, 0)),
        patch("dj_angles.mappers.mapper.is_module_available", return_value=False),
    ):
        tag_map = TagMap()
        assert "partial" not in tag_map


@pytest.mark.parametrize("module", ["compressor", "dj_cinch"])
def test_compress_with_either_library(module):
    with patch(
        "dj_angles.mappers.mapper.is_module_available", side_effect=lambda name: name == module
    ):
        assert TagMap()["compress"] is map_compress


def test_no_compress_without_a_library():
    with patch("dj_angles.mappers.mapper.is_module_available", return_value=False):
        assert "compress" not in TagMap()
