import re
from collections.abc import Sequence

from dj_angles.html_tags import HtmlTag, find_end_index, get_html_tags
from dj_angles.mappers.mapper import get_tag_map
from dj_angles.replacers.objects import AtomicEdit, apply_edits
from dj_angles.settings import get_setting, get_tag_regex
from dj_angles.tags import Tag

_SLOT_NAME_PATTERN = re.compile(r"""[^"'{}%\\]*""")
"""Slot names are used in a template tag, so a name that would break it is left alone."""


def _get_slot_edits(html: str, tags: Sequence[HtmlTag], index: int) -> list[AtomicEdit]:
    """Get the edits for a `<slot>` in a component."""

    tag = tags[index]
    end_index = find_end_index(tags, index)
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


def _get_fill_edits(tags: Sequence[HtmlTag], start: int, end: int) -> list[AtomicEdit]:
    """Get the edits for elements with a `slot` attribute that are directly inside of a component.

    Elements that are nested deeper are left alone. They belong to another component or to a web
    component, the same as the browser handles them.
    """

    edits = []
    index = start + 1

    while index < end:
        tag = tags[index]
        end_index = None if tag.is_end else find_end_index(tags[:end], index)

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
    tags = [tag for tag in get_html_tags(html) if tag.is_html]
    edits: list[AtomicEdit] = []

    for index, html_tag in enumerate(tags):
        if html_tag.is_end:
            continue

        if html_tag.name.lower() == "slot":
            edits.extend(_get_slot_edits(html, tags, index))
        elif not html_tag.is_closed and (match := tag_regex.match(html, html_tag.start)):
            tag_name = match.group("tag_name")

            if not tag_map.is_mapped(tag_name):
                continue

            tag = Tag(tag_map=tag_map, html=match.group(0), tag_name=tag_name)
            end_index = find_end_index(tags, index)

            if tag.is_include and end_index is not None:
                edits.extend(_get_fill_edits(tags, index, end_index))

    return apply_edits(html, edits)
