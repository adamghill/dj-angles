"""Finds the HTML tags in a template.

A template is not HTML until Django renders it, so this can't be an HTML parser: a `>` in
`<p {% if a > b %}hidden{% endif %}>` doesn't end the tag. See `docs/adr/0001-shared-tokenizer.md`.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import lru_cache

from dj_angles.htmls import DJANGO_REGEX, VOID_ELEMENTS

# These read as many characters as possible at once, e.g. `[^"{]*+`, and only try the alternatives for a
# character that can start one of them. The `*+` never tries another way to match the same text, which
# would take exponentially long for a tag that is never closed.
_DOUBLE_QUOTED = rf'"[^"{{]*+(?:(?:{DJANGO_REGEX}|\{{)[^"{{]*+)*+"'
_SINGLE_QUOTED = rf"'[^'{{]*+(?:(?:{DJANGO_REGEX}|\{{)[^'{{]*+)*+'"

# A quote starts a value after a `=` or a space, so it doesn't in `title=it's`
_VALUE = rf"=\s*+(?:{_DOUBLE_QUOTED}|{_SINGLE_QUOTED})|(?<=\s)(?:{_DOUBLE_QUOTED}|{_SINGLE_QUOTED})"

# A quote after a `=` that is never closed in the rest of the template
_UNCLOSED = r"""=(?=\s*+(?:"(?![^"]*")|'(?![^']*')))"""

# The parts of the inside of a tag. A `/` before the `>` is not included, and a `<` means that this
# wasn't a tag, e.g. `a<b` in a script.
_PART = rf"[^<>=/\"'{{]++|{_VALUE}|=(?!\s*+[\"'])|/(?!>)|{DJANGO_REGEX}|\{{"
_BALANCED = rf"(?:{_PART})*+"
_WITH_STRAY_QUOTE = rf"(?:{_PART}|{_UNCLOSED}|[\"'])*+"

_NAME = rf"(?![\s!=\"'])(?:[^\s<>/{{]++|{DJANGO_REGEX}|\{{|/(?!>))++"

# A comment, a Django tag, or a HTML tag. Only a HTML tag has groups: the `/` of an end tag, the name, the
# attributes, and the `/` of a self-closing tag. Each alternative has to start with a plain character,
# because then Python skips to the next `<` or `{` instead of trying to match at every position.
_TOKEN_PATTERN = re.compile(
    rf"<!--.*?-->|{DJANGO_REGEX}"
    rf"|<(/?)({_NAME})({_BALANCED}(?=/?>)|{_WITH_STRAY_QUOTE})(/?)>",
    flags=re.DOTALL,
)
_VALUE_PATTERN = re.compile(rf"{DJANGO_REGEX}|{_VALUE}")
_ATTRIBUTE_PATTERN = re.compile(
    r"""(?P<name>[^\s=/"']+)(?:\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)'|(?P<unquoted>[^\s"'/]+)))?"""
)

RAW_TEXT_ELEMENTS = ("script", "style", "textarea")
"""Elements where the content isn't HTML."""

_RAW_TEXT_END_PATTERNS = {
    name: re.compile(rf"</{name}\s*>", flags=re.IGNORECASE) for name in RAW_TEXT_ELEMENTS
}

HTML_REGION = -1


@dataclass(slots=True)
class HtmlTag:
    """A start tag or an end tag. All positions are in the whole template."""

    html: str
    """The whole template."""

    name: str
    """The name as it is written, e.g. `dj-Card`."""

    attributes: str
    """What is after the name, without the `/` of a self-closing tag."""

    start: int
    attributes_start: int
    end: int
    is_end: bool
    is_self_closing: bool

    region: int
    """Where the text starts that the tag is in, or `HTML_REGION`.

    What looks like a tag in a script, a comment, a Django tag, or an attribute value is not a tag for the
    browser. It can't open or close an element that is outside of it.
    """

    @property
    def source(self) -> str:
        return self.html[self.start : self.end]

    def get_name_after(self, prefix: re.Pattern) -> str | None:
        """Get the name without a prefix, e.g. `include` for `dj-include`, or `None` if it isn't there."""

        name_end = self.attributes_start
        match = prefix.match(self.html, name_end - len(self.name))

        if match is None or match.end() >= name_end:
            return None

        return self.html[match.end() : name_end]

    @property
    def is_html(self) -> bool:
        return self.region == HTML_REGION

    @property
    def is_closed(self) -> bool:
        """Whether there isn't an end tag to look for."""

        return self.is_self_closing or self.name.lower() in VOID_ELEMENTS

    def get_attribute(self, name: str) -> str | None:
        for match in _ATTRIBUTE_PATTERN.finditer(self.attributes):
            if match["name"].lower() == name:
                return match["double"] or match["single"] or match["unquoted"] or ""

        return None

    def has_attribute_at(self, position: int) -> bool:
        """Whether a position is between the attributes, and not in a value or in a Django tag."""

        if not self.attributes_start <= position < self.end:
            return False

        return not any(start <= position < end for start, end in self._get_values())

    def _get_values(self) -> list[tuple[int, int]]:
        end = self.attributes_start + len(self.attributes)

        return [m.span() for m in _VALUE_PATTERN.finditer(self.html, self.attributes_start, end)]


def _find_tags(html: str, start: int, end: int, region: int) -> list[HtmlTag]:
    # This is most of the time that it takes to convert a template
    tags: list[HtmlTag] = []
    position: int | None = start

    while position is not None:
        matches = _TOKEN_PATTERN.finditer(html, position, end)
        position = None

        for match in matches:
            end_slash, name, attributes, slash = match.groups()
            tag_start, tag_end = match.span()

            if name is None:
                if html.find("<", tag_start + 1, tag_end) != -1:
                    tags.extend(_find_tags(html, tag_start + 1, tag_end, tag_start + 1))

                continue

            tag = HtmlTag(
                html,
                name,
                attributes,
                tag_start,
                tag_end - 1 - len(slash) - len(attributes),
                tag_end,
                bool(end_slash),
                bool(slash),
                region,
            )
            tags.append(tag)

            if "<" in attributes:
                for value_start, value_end in tag._get_values():
                    tags.extend(_find_tags(html, value_start, value_end, value_start))

            if not end_slash and not slash and name.lower() in RAW_TEXT_ELEMENTS:
                end_match = _RAW_TEXT_END_PATTERNS[name.lower()].search(html, tag_end, end)

                if end_match:
                    # Continue after the content, which has its own region
                    position = end_match.start()
                    tags.extend(_find_tags(html, tag_end, position, tag_end))
                    break

    return tags


@lru_cache(maxsize=4)
def get_html_tags(html: str) -> Sequence[HtmlTag]:
    """Get all tags in the order that they start, including what only looks like one, e.g. in a script.

    The last results are kept, because a step that doesn't change the template is followed by one that
    needs the same tags.
    """

    return tuple(_find_tags(html, 0, len(html), HTML_REGION))


def find_end_index(
    tags: Sequence[HtmlTag], index: int, *, normalize: Callable[[str], str] = str.lower
) -> int | None:
    """Find the index of the end tag for a start tag, or `None` if it is never closed.

    Args:
        tags: The tags to look in.
        index: The index of the start tag.
        normalize: Changes a name before it is compared.
    """

    tag = tags[index]

    if tag.is_closed:
        return index

    name = normalize(tag.name)
    depth = 0

    for i in range(index, len(tags)):
        if tags[i].region != tag.region or normalize(tags[i].name) != name:
            continue

        if tags[i].is_end:
            depth -= 1
        elif not tags[i].is_self_closing:
            depth += 1

        if depth == 0:
            return i

    return None
