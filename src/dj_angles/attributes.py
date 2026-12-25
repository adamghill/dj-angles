from collections.abc import Sequence
from typing import SupportsIndex

from dj_angles.exceptions import DuplicateAttributeError, MissingAttributeError
from dj_angles.tokenizer import yield_tokens

VALID_ATTRIBUTE_TOKEN_COUNT = 2


def _split_attributes(template_tag_args: str) -> list[str]:
    """Split a string at the spaces between attributes, but not around a `=`, e.g. `a = 'b'`."""

    parts: list[str] = []

    for part in yield_tokens(template_tag_args, " ", handle_django=True):
        part = part.strip()  # noqa: PLW2901

        if not part:
            continue

        if parts and "{%" not in parts[-1]:
            # A `=` at the end of a value, e.g. `href=/a?b=`, doesn't continue
            is_before_value = parts[-1].find("=") == len(parts[-1]) - 1
            is_after_key = part.startswith("=") and "=" not in parts[-1]

            if is_before_value or is_after_key:
                parts[-1] += part
                continue

        parts.append(part)

    return parts


class Attribute:
    """Encapsulates an attribute in an element. Attributes are a key-value pair, but the value can be
    `None`.

    Examples:
        - `<dj-include 'partial.html'>` has 1 attribute: `'partial.html'`. The value is `None`.
        - `<dj-include 'partial.html' shadow>` has 2 attributes: `'partial.html'` and `shadow`. The value is `None`.
        - `<dj-include 'partial.html' shadow test=True>` has 3 attributes: `'partial.html'`, `shadow`, `test`.\
            The first 2 attributes have a value of `None`, but `test` has a value of `True`.
        - `<dj-form {% if a %}hidden{% endif %}>` has 1 attribute, and the value is `None`. What is inside of a\
            Django tag, or directly next to it, is not parsed.
    """

    key: str
    """Key of the attribute. Always defined."""

    value: str | None = None
    """Optional value of the attribute. Defaults to `None`."""

    has_value: bool = False
    """Whether or not the attribute has a value."""

    def __init__(self, attribute: str):
        if attribute.startswith("{%"):
            self.key = attribute

            return

        tokens = tuple(yield_tokens(attribute, "=", handle_django=True))

        if not tokens:
            raise Exception("Invalid attribute")
        elif len(tokens) > VALID_ATTRIBUTE_TOKEN_COUNT and "{%" not in attribute:
            raise AssertionError(f"Invalid number of tokens in attribute: '{attribute}'")

        self.key = tokens[0]

        if len(tokens) > 1:
            # Everything after the first `=`, e.g. for `a='1'{% if b %}c='2'{% endif %}`
            self.value = attribute[len(self.key) + 1 :]
            self.has_value = True

    def __str__(self):
        """Return the attribute as a string."""

        if self.value is None:
            return self.key

        return f"{self.key}={self.value}"


class Attributes(Sequence):
    """A list of attributes, usually inside a :obj:`~dj_angles.tags.Tag`."""

    template_tag_args: str
    """The original attributes as an unparsed string."""

    def __init__(self, template_tag_args: str = ""):
        # The key is the attribute's key, or a unique tuple if it is repeated
        self._attributes: dict[str | tuple[str, int], Attribute] = {}

        self.template_tag_args = template_tag_args
        self.parse()

    def parse(self):
        """Parse the attributes string to generate a list of :obj:`~dj_angles.attributes.Attribute` objects."""

        # With a Django tag, e.g. `{% if a %} b='1' {% else %} b='2' {% endif %}`, a repeated attribute
        # isn't a duplicate
        has_django_tag = "{%" in self.template_tag_args

        for arg in _split_attributes(self.template_tag_args):
            attribute = Attribute(arg)

            if attribute.key not in self._attributes:
                self._attributes[attribute.key] = attribute
            elif has_django_tag or attribute.key.startswith("{{"):
                self._attributes[(attribute.key, len(self._attributes))] = attribute

    def has(self, name: str) -> bool:
        """Whether or not an there is an :obj:`~dj_angles.attributes.Attribute` by name.

        Args:
            param name: The name of the attribute.
        """

        return name in self._attributes

    def get(self, name: str) -> Attribute | None:
        """Get an :obj:`~dj_angles.attributes.Attribute` by name. Returns `None` if the attribute is missing.

        Args:
            param name: The name of the attribute.
            param default: What to return if the attribute is not available. Defaults to `None`.
        """

        return self._attributes.get(name)

    def remove(self, key: str) -> None:
        """Removes an attribute from the list.

        Args:
            param key: The key of the attribute to remove.

        Raises:
            :obj:`~dj_angles.exceptions.MissingAttributeError`: If the attribute is missing.
        """

        if key in self._attributes:
            del self._attributes[key]
        else:
            raise MissingAttributeError("Attribute was not found.")

    def pop_value(self, name: str) -> str | None:
        """Get the value of an :obj:`~dj_angles.attributes.Attribute` by name and remove the attribute from the tag
        attributes.

        Args:
            param name: The name of the attribute.
        """

        if (attribute := self.get(name)) is not None:
            del self._attributes[attribute.key]

            return attribute.value

        return None

    def pop(self, index: SupportsIndex) -> Attribute:
        """Remove and return the last attribute."""

        # Note: benchmarked next(iter()) for index=0 as an alternative; the
        # gain was too marginal to justify losing generality.
        key = list(self._attributes.keys())[index]
        return self._attributes.pop(key)

    def prepend(self, attribute_string: str) -> None:
        """Parse the attribute string as an `Attribute` and add it to the beginning of the list of attributes.

        Args:
            param attribute_string: The attribute as a string.

        Raises:
            :obj:`~dj_angles.exceptions.DuplicateAttributeError`: If the attribute conflicts with an existing attribute.
        """

        _attribute = Attribute(attribute_string)

        if _attribute.key in self._attributes:
            raise DuplicateAttributeError("Already existing attribute key")

        self._attributes = {_attribute.key: _attribute, **self._attributes}

    def append(self, attribute_string: str) -> None:
        """Parse the attribute string as an `Attribute` and add it to the end of the list of attributes.

        Args:
            param attribute_string: The attribute as a string.

        Raises:
            :obj:`~dj_angles.exceptions.DuplicateAttributeError`: If the attribute conflicts with an existing attribute.
        """

        _attribute = Attribute(attribute_string)

        if _attribute.key in self._attributes:
            raise DuplicateAttributeError("Already existing attribute key")

        self._attributes[_attribute.key] = _attribute

    def __getitem__(self, index):
        # Note: benchmarked next(iter(values())) for index=0 as an alternative;
        # the gain was too marginal to justify losing generality.
        return list(self._attributes.values())[index]

    def __iter__(self):
        return iter(self._attributes.values())

    def __len__(self):
        return len(self._attributes)

    def __str__(self):
        return " ".join(str(a) for a in self._attributes.values())
