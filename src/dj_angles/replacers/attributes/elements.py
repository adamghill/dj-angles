import re
from bisect import bisect_right
from dataclasses import dataclass
from typing import Optional

from dj_angles.html_tags import find_end_index, get_html_tags
from dj_angles.replacers.objects import AtomicEdit


def _find_tag_index(html: str, position: int) -> int | None:
    """Find the index of the tag that has an attribute at `position`.

    Returns `None` if the position is in text or in an attribute value.
    """

    tags = get_html_tags(html)

    # The closest tag, because a tag can be in an attribute value of another one
    for index in range(bisect_right(tags, position, key=lambda tag: tag.start) - 1, -1, -1):
        if tags[index].has_attribute_at(position):
            return index

    return None


@dataclass
class Element:
    """Represents an HTML element with a dj-* attribute."""

    tag_name: str
    """Name of the HTML tag, e.g. ``div`` or ``img``."""

    tag_start: int
    """Position of the ``<`` that starts the opening tag in the original HTML."""

    tag_end: int
    """Position just after the ``>`` that ends the opening tag."""

    full_end: int
    """Position just after the element's closing tag, or ``tag_end`` for void/self-closing tags."""

    original_tag: str
    """The original opening tag string, including the dj-* attribute."""

    original_full: str
    """The full original element, from the opening tag through the closing tag."""

    attr_match: re.Match
    """Regex match for the dj-* attribute that triggered this element's discovery."""

    type: str
    """The dj-* attribute type, e.g. ``if``, ``elif``, ``else``, or ``value``."""

    value: str = ""
    """The value of the dj-* attribute, e.g. the condition for ``dj-if`` or the variable for ``dj-value``."""

    @classmethod
    def from_match(cls, html: str, match: re.Match, attr_type: str) -> Optional["Element"]:
        """Find the HTML element containing a dj-* attribute match and return an instance.

        Returns `None` if the match is not an attribute, e.g. it is in text.
        """

        index = _find_tag_index(html, match.start())

        if index is None:
            return None

        tag = get_html_tags(html)[index]
        full_end = cls._find_end(html, index)

        return cls(
            tag_name=tag.name,
            tag_start=tag.start,
            tag_end=tag.end,
            full_end=full_end,
            original_tag=tag.source,
            original_full=html[tag.start : full_end],
            attr_match=match,
            type=attr_type,
        )

    @property
    def is_closing(self) -> bool:
        """Whether the element is a closing tag."""
        return self.original_tag.startswith("</")

    def remove_attribute(self) -> str:
        """Remove the dj-* attribute from the tag."""
        attr_start_in_tag = self.attr_match.start() - self.tag_start
        attr_end_in_tag = self.attr_match.end() - self.tag_start

        new_tag = self.original_tag[:attr_start_in_tag] + self.original_tag[attr_end_in_tag:]

        new_tag = re.sub(r"\s+>$", ">", new_tag)
        new_tag = re.sub(r"\s{2,}", " ", new_tag)

        return new_tag

    def contains(self, other: "Element") -> bool:
        """Whether this element fully contains another element."""
        return self.tag_start <= other.tag_start and other.full_end <= self.full_end

    def closing_tag(self) -> str:
        """Return the existing closing tag or generate one."""
        matches = list(
            re.finditer(rf"</{re.escape(self.tag_name)}\s*>", self.original_full, re.IGNORECASE)
        )
        return matches[-1].group(0) if matches else f"</{self.tag_name}>"

    def make_edit(self, content: str, *, replace: bool = False) -> AtomicEdit:
        """Convenience: insert ``content`` at ``tag_start``, optionally replacing the opening tag."""
        if replace:
            return AtomicEdit(
                position=self.tag_start, content=content, is_insert=False, end_position=self.tag_end
            )
        return AtomicEdit(position=self.tag_start, content=content)

    @staticmethod
    def _find_end(html: str, index: int) -> int:
        """Find the position just after the element's closing tag."""

        tags = get_html_tags(html)
        tag = tags[index]

        if tag.is_end:
            return tag.end

        end_index = find_end_index(tags, index)

        if end_index is None:
            # Never closed, so use the last tag with the same name, e.g. for `<p>a<p>b</p>`
            end_index = max(
                i
                for i in range(index, len(tags))
                if tags[i].region == tag.region and tags[i].name.lower() == tag.name.lower()
            )

        return tags[end_index].end


@dataclass
class ConditionalElement(Element):
    """Represents an element with a dj-if/elif/else attribute."""

    chain_id: int = -1
    next_in_chain: Optional["ConditionalElement"] = None

    @property
    def condition(self) -> str:
        """The condition value of the attribute (empty for else)."""
        return self.value


@dataclass
class ForElement(Element):
    """Represents an element with a dj-for/dj-empty/dj-endfor attribute."""

    empty_sibling: Optional["ForElement"] = None
    """The linked dj-empty element, if any."""
