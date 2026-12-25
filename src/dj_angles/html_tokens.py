"""Finds every tag in a template, once."""

import re
from functools import lru_cache

_DJANGO = r"\{%.*?%\}|\{\{.*?\}\}"
_DOUBLE = rf'"(?:{_DJANGO}|[^"])*+"'
_SINGLE = rf"'(?:{_DJANGO}|[^'])*+'"
_BALANCED = rf"{_DJANGO}|=\s*+(?:{_DOUBLE}|{_SINGLE}|(?![\"']))|(?<=\s)(?:{_DOUBLE}|{_SINGLE})"
_NAME = r"(?P<name>[^\s<>/!={%\"'](?:[^\s<>/]|/(?!>))*+)"

_TAG = re.compile(
    rf"<(?P<end>/?){_NAME}(?:(?P<content>(?:{_BALANCED}|[^<>=\"'])*+)>|(?P<stray>(?:{_BALANCED}|[^<>=])*+)>)"
)
_VALUE = re.compile(rf"{_DJANGO}|(?:=\s*+|(?<=\s))(?P<value>{_DOUBLE}|{_SINGLE})")
_START = re.compile(r"<(?=/?[^\s<>/!={%\"'])")


class HtmlToken:
    __slots__ = ("_values", "content", "content_start", "end", "html", "is_end", "name", "start")

    def __init__(self, html, match):
        group = "content" if match["content"] is not None else "stray"
        self.html, self.name, self.content = html, match["name"], match[group]
        self.start, self.end, self.content_start = match.start(), match.end(), match.start(group)
        self.is_end, self._values = bool(match["end"]), None

    @property
    def values(self):
        if self._values is None:
            self._values = [m.span("value") for m in _VALUE.finditer(self.html, self.content_start, self.end - 1) if m["value"]]
        return self._values

    def is_in_value(self, position):
        return any(start <= position < end for start, end in self.values)


def tokenize(html, start=0, end=None):
    tokens = []
    for match in _TAG.finditer(html, start, len(html) if end is None else end):
        token = HtmlToken(html, match)
        tokens.append(token)
        if "<" in token.content:
            for a, b in token.values:
                if "<" in html[a:b]:
                    tokens.extend(tokenize(html, a + 1, b - 1))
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
        for token in get_tokens(html):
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
