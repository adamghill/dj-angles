"""Finds every tag in a template, once."""

import re
from bisect import bisect_right
from dataclasses import dataclass, field
from functools import lru_cache

_DJANGO = r"\{%.*?%\}|\{\{.*?\}\}"
_DOUBLE = rf'"(?:{_DJANGO}|[^"])*+"'
_SINGLE = rf"'(?:{_DJANGO}|[^'])*+'"
_BALANCED = rf"{_DJANGO}|=\s*+(?:{_DOUBLE}|{_SINGLE}|(?![\"']))|(?<=\s)(?:{_DOUBLE}|{_SINGLE})"
_NAME = r"(?P<name>[^\s<>/!={%\"'](?:[^\s<>/]|/(?!>))*+)"

_TAG = re.compile(rf"<(?P<end>/?){_NAME}(?P<content>(?:{_BALANCED}|[^<>=\"'])*+)>")
_TAG_STRAY = re.compile(rf"<(?P<end>/?){_NAME}(?P<content>(?:{_BALANCED}|[^<>=])*+)>")
_VALUE = re.compile(rf"{_DJANGO}|(?:=\s*+|(?<=\s))(?P<value>{_DOUBLE}|{_SINGLE})")
_START = re.compile(r"<(?=/?[^\s<>/!={%\"'])")


@dataclass
class HtmlToken:
    name: str
    content: str
    start: int
    content_start: int
    end: int
    is_end: bool
    values: list[tuple[int, int]] = field(default_factory=list)

    def is_in_value(self, position):
        return any(start <= position < end for start, end in self.values)


def tokenize(html, start=0, end=None):
    tokens = []
    end = len(html) if end is None else end
    position = start

    while match := _START.search(html, position, end):
        position = match.start()
        tag = _TAG.match(html, position, end) or _TAG_STRAY.match(html, position, end)

        if not tag:
            position += 1
            continue

        values = [m.span("value") for m in _VALUE.finditer(html, *tag.span("content")) if m["value"]]
        tokens.append(HtmlToken(tag["name"], tag["content"], tag.start(), tag.start("content"), tag.end(), bool(tag["end"]), values))

        for a, b in values:
            if "<" in html[a:b]:
                tokens.extend(tokenize(html, a + 1, b - 1))

        position = tag.end()

    return tokens


@lru_cache(maxsize=8)
def get_tokens(html):
    return tuple(tokenize(html))


class _Match:
    """Looks like the match of `get_tag_regex`."""

    def __init__(self, html, token, tag_name):
        self.html, self.token = html, token
        self.args = token.content[:-1] if token.content.endswith("/") else token.content
        self.groups = {"tag_name": tag_name, "template_tag_args": self.args, 0: html[token.start : token.end]}

    def group(self, key):
        return self.groups[key]

    def start(self):
        return self.token.start

    def end(self):
        return self.token.end


class TagFinder:
    """Has the methods of a compiled `get_tag_regex` that are used."""

    def __init__(self, prefix):
        self.pattern = re.compile(rf"(?:{prefix})(?P<rest_>.+)", re.DOTALL)

    def finditer(self, html, start=0, end=None):
        end = len(html) if end is None else end
        for token in sorted(get_tokens(html), key=lambda t: t.start):
            if token.start >= start and token.end <= end and (m := self.pattern.fullmatch(token.name)):
                yield _Match(html, token, m["rest_"])

    def findall(self, html, start=0, end=None):
        return list(self.finditer(html, start, end))

    def match(self, html, start):
        return next((m for m in self.finditer(html, start) if m.start() == start), None)


def find_tag(html, position):
    """The innermost tag that a position is an attribute of."""
    found = None
    for token in get_tokens(html):
        if token.content_start <= position < token.end and not token.is_in_value(position):
            found = token
    return found
