import re
from dataclasses import dataclass

from dj_angles.htmls import TAG_CONTENT_REGEX, VOID_ELEMENTS
from dj_angles.mappers.mapper import get_tag_map
from dj_angles.replacers.objects import AtomicEdit, apply_edits
from dj_angles.settings import get_setting, get_tag_regex
from dj_angles.tags import Tag

_TOKEN_PATTERN = re.compile(
    # Skipped, because what looks like a tag inside of these isn't one
    r"<!--.*?-->|\{%.*?%\}|\{\{.*?\}\}"
    # The content of these isn't HTML
    r"|<(?P<raw_name>script|style|textarea)(?=[\s>])(?P<raw_attributes>"
    + TAG_CONTENT_REGEX
    + r"*)>.*?</(?P=raw_name)\s*>"
    r"|<(?P<end>/?)(?P<name>[^\s<>/!{%](?:[^\s>/]|/(?!>))*)(?P<attributes>"
    + TAG_CONTENT_REGEX
    + r"*)>",
    flags=re.IGNORECASE | re.DOTALL,
)

_ATTRIBUTE_PATTERN = re.compile(
    r"""(?P<name>[^\s=/"']+)(?:\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)'|(?P<unquoted>[^\s"'/]+)))?"""
)

_SLOT_NAME_PATTERN = re.compile(r"""[^"'{}%\\]*""")
"""Slot names are used in a template tag, so a name that would break it is left alone."""


@dataclass
class HtmlTag:
    """A start tag, an end tag, or a whole element if its content isn't HTML."""

    name: str
    attributes: str
    start: int
    end: int
    is_end: bool
    is_closed: bool
    """Whether there isn't an end tag to look for."""

    def get_attribute(self, name: str) -> str | None:
        for match in _ATTRIBUTE_PATTERN.finditer(self.attributes):
            if match.group("name").lower() == name:
                return (
                    match.group("double") or match.group("single") or match.group("unquoted") or ""
                )

        return None


def _get_html_tags(html: str) -> list[HtmlTag]:
    from dj_angles.html_tokens import get_tokens

    skip = [m.span() for m in re.finditer(r"<!--.*?-->|\{%.*?%\}|\{\{.*?\}\}", html, re.S)]
    result, last_end = [], 0
    for t in sorted(get_tokens(html), key=lambda t: t.start):
        if t.start < last_end or any(a <= t.start < b for a, b in skip):
            continue
        name, end, closed = t.name.lower(), t.end, t.content.endswith("/")
        if name in ("script", "style", "textarea") and not t.is_end:
            if m := re.compile(rf"</{name}\s*>", re.I).search(html, end):
                end, closed = m.end(), True
        result.append(HtmlTag(name, t.content, t.start, end, t.is_end, closed or name in VOID_ELEMENTS))
        last_end = end
    return result


def _old_get_html_tags(html: str) -> list[HtmlTag]:
    tags = []

    for match in _TOKEN_PATTERN.finditer(html):
        if name := match.group("raw_name"):
            attributes, is_end, is_closed = match.group("raw_attributes"), False, True
        elif name := match.group("name"):
            attributes, is_end = match.group("attributes"), bool(match.group("end"))
            is_closed = name.lower() in VOID_ELEMENTS or match.group(0).endswith("/>")
        else:
            continue

        tags.append(
            HtmlTag(name.lower(), attributes, match.start(), match.end(), is_end, is_closed)
        )

    return tags


def _find_end_index(tags: list[HtmlTag], index: int) -> int | None:
    """Find the index of the end tag for a start tag, or `None` if it is never closed."""

    if tags[index].is_closed:
        return index

    depth = 0

    for i in range(index, len(tags)):
        if tags[i].name != tags[index].name:
            continue

        if tags[i].is_end:
            depth -= 1
        elif not tags[i].is_closed:
            depth += 1

        if depth == 0:
            return i

    return None


def _get_slot_edits(html: str, tags: list[HtmlTag], index: int) -> list[AtomicEdit]:
    """Get the edits for a `<slot>` in a component."""

    tag = tags[index]
    end_index = _find_end_index(tags, index)
    name = tag.get_attribute("name") or ""

    if end_index is None or not _SLOT_NAME_PATTERN.fullmatch(name):
        return []

    start_html = f'{{% dj_angles_slot "{name}" %}}'
    end_html = "{% enddj_angles_slot %}"

    if tag.is_closed:
        start_tag = f"{html[tag.start : tag.end - 2].rstrip()}>"

        return [
            AtomicEdit(
                position=tag.start,
                content=f"{start_tag}{start_html}{end_html}</slot>",
                is_insert=False,
                end_position=tag.end,
            )
        ]

    return [
        AtomicEdit(position=tag.end, content=start_html),
        AtomicEdit(position=tags[end_index].start, content=end_html),
    ]


def _get_fill_edits(tags: list[HtmlTag], start: int, end: int) -> list[AtomicEdit]:
    """Get the edits for elements with a `slot` attribute that are directly inside of a component.

    Elements that are nested deeper are left alone. They belong to another component or to a web
    component, the same as the browser handles them.
    """

    edits = []
    index = start + 1

    while index < end:
        tag = tags[index]
        end_index = None if tag.is_end else _find_end_index(tags[:end], index)

        if end_index is not None:
            name = tag.get_attribute("slot")

            if name and _SLOT_NAME_PATTERN.fullmatch(name):
                edits.append(
                    AtomicEdit(position=tag.start, content=f'{{% dj_angles_fill "{name}" %}}')
                )
                edits.append(
                    AtomicEdit(position=tags[end_index].end, content="{% enddj_angles_fill %}")
                )

            index = end_index

        index += 1

    return edits


def replace_slots(html: str) -> str:
    """Add template tags around each `<slot>`, and around the elements with a `slot` attribute that
    are inside of a component. The component's own tag gets replaced later by `replace_tags`.

    Args:
        html: Template HTML.

    Returns:
        The converted template HTML.
    """

    if not get_setting("slots_enabled", default=False) or "slot" not in html.lower():
        return html

    tag_regex = get_tag_regex()
    tag_map = get_tag_map()
    tags = _get_html_tags(html)
    edits: list[AtomicEdit] = []

    for index, html_tag in enumerate(tags):
        if html_tag.is_end:
            continue

        if html_tag.name == "slot":
            edits.extend(_get_slot_edits(html, tags, index))
        elif not html_tag.is_closed and (match := tag_regex.match(html, html_tag.start)):
            tag_name = match.group("tag_name")

            if not tag_map.is_mapped(tag_name):
                continue

            tag = Tag(tag_map=tag_map, html=match.group(0), tag_name=tag_name)
            end_index = _find_end_index(tags, index)

            if tag.is_include and end_index is not None:
                edits.extend(_get_fill_edits(tags, index, end_index))

    return apply_edits(html, edits)
