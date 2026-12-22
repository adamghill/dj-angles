import re
from functools import lru_cache
from typing import Any

from django.conf import settings

from dj_angles.htmls import TAG_CONTENT_REGEX
from dj_angles.modules import is_module_available


def get_setting(setting_name: str, key_path: str = "", default: Any = None) -> Any:
    """Get a setting from the `ANGLES` dictionary in settings.

    Args:
        param setting_name: The name of the setting.
        param key_path: The name of the sub-dictionary under `ANGLES`.
        param default: The value that should be returned if the setting is missing.
    """

    if not hasattr(settings, "ANGLES"):
        settings.ANGLES = {}

    data = settings.ANGLES

    if key_path:
        if key_path not in data:
            data[key_path] = {}

        data = data[key_path]

    if setting_name in data:
        return data[setting_name]

    return default


def get_template_loaders(cached: bool | None = None) -> list[str] | list[tuple[str, list[str]]]:  # noqa: FBT001
    """Get the correct template loaders based on the installed libraries.

    Args:
        cached: Whether to use the cached template loader.
            If None, it defaults to (not settings.DEBUG).
    """

    if cached is None:
        cached = not settings.DEBUG

    loaders = [
        "dj_angles.template_loader.Loader",
        "django.template.loaders.filesystem.Loader",
        "django.template.loaders.app_directories.Loader",
    ]

    if is_module_available("django_bird.loader"):
        # Removed in django-bird 0.14
        loaders.insert(1, "django_bird.loader.BirdLoader")

    if is_module_available("django_components"):
        loaders.append("django_components.template_loader.Loader")

    if is_module_available("django_viewcomponent"):
        loaders.insert(0, "django_viewcomponent.loaders.ComponentLoader")

    if cached:
        return [("django.template.loaders.cached.Loader", loaders)]

    return loaders


def get_tag_regex():
    """Gets a compiled regex based on the `initial_tag_regex` setting or default of r'(dj-)'."""

    initial_tag_regex = get_setting("initial_tag_regex", default=r"(dj-)")

    if initial_tag_regex is None:
        initial_tag_regex = ""

    # A `/` is part of the tag name unless it is the end of a self-closing tag
    tag_name_regex = r"(?P<tag_name>(?:[^\s>/]|/(?!>))+)"

    # `template_tag_args` includes the whitespace around the arguments because matching it separately
    # with `\s*` is very slow for a tag that is never closed
    tag_regex = rf"</?({initial_tag_regex}{tag_name_regex})(?P<template_tag_args>{TAG_CONTENT_REGEX}*?)/?>"

    @lru_cache(maxsize=32)
    def _compile_regex(_tag_regex):
        """Silly internal function to cache the compiled regex."""

        return re.compile(_tag_regex, re.DOTALL)

    return _compile_regex(tag_regex)
