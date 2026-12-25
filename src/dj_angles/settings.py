import re
from typing import Any

from django.conf import settings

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


def get_template_loaders(cached: bool | None = None) -> list[str] | list[tuple[str, list[str]]]:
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

    if is_module_available("django_components"):
        loaders.append("django_components.template_loader.Loader")

    if is_module_available("django_viewcomponent"):
        loaders.insert(0, "django_viewcomponent.loaders.ComponentLoader")

    if cached:
        return [("django.template.loaders.cached.Loader", loaders)]

    return loaders


def get_tag_prefix_pattern() -> re.Pattern:
    """Get what is before the name of a tag from the `initial_tag_regex` setting, e.g. `dj-`."""

    return re.compile(get_setting("initial_tag_regex", default=r"(dj-)") or "", flags=re.DOTALL)
