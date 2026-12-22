from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.template import Origin

    from dj_angles.tags import Tag


class InvalidEndTagError(Exception):
    """Indicates that a tag has been opened, but not closed correctly."""

    tag: "Tag"
    """Current tag that is being processed."""

    last_tag: "Tag | None"
    """The start tag that was expected to be closed. `None` if there isn't an open start tag."""

    def __init__(self, tag: "Tag", last_tag: "Tag | None" = None, origin: "Origin | None" = None):
        if last_tag is None:
            message = f"{tag} has no start tag"
        else:
            message = f"{tag} does not match {last_tag}"

        if origin is not None:
            message = f"{message} in {origin}"

        super().__init__(message)

        self.tag = tag
        self.last_tag = last_tag


class MissingAttributeError(Exception):
    """Indicates that an attribute could not be found."""

    name: str
    """The name of the attribute."""

    def __init__(self, name: str):
        super().__init__()

        self.name = name


class DuplicateAttributeError(Exception):
    """Indicates that an attribute would be duplicated."""

    name: str
    """The name of the attribute."""

    def __init__(self, name: str):
        super().__init__()

        self.name = name


class InvalidAttributeError(Exception):
    """Indicates that an attribute is invalid."""

    name: str
    """The name of the attribute."""

    def __init__(self, name: str, message: str | None = None):
        super().__init__(message)

        self.name = name
