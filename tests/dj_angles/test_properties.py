"""Rules that hold for every template, checked with templates that Hypothesis generates.

When one of these fails, Hypothesis prints the smallest template it could find that breaks the rule.
Add it as a regular test next to the code that gets fixed.
"""

import re
import time

import pytest
from django.template import Context, Engine
from hypothesis import HealthCheck, given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st

from dj_angles.exceptions import (
    DuplicateAttributeError,
    InvalidAttributeError,
    InvalidEndTagError,
    MissingAttributeError,
)
from dj_angles.replacers import convert_template

# What a template with a mistake in it is allowed to raise
TEMPLATE_ERRORS = (
    AssertionError,
    DuplicateAttributeError,
    InvalidAttributeError,
    InvalidEndTagError,
    MissingAttributeError,
)

MAX_SECONDS = 1

# `reset_settings` in `conftest.py` runs once for each test instead of for each example, which is fine
# because the examples don't change settings
properties = hypothesis_settings(
    max_examples=300,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

PLAIN_FRAGMENTS = [
    "<p class='a'>",
    "</p>",
    '<a title="x > y">',
    "<!-- a -->",
    "<script>if (a < b || c) {}</script>",
    "{# a #}",
    "{% if a or b %}",
    "{% endif %}",
    "{% trans 'a or b' %}",
    "{{ a }}",
    "{{ a|default:'x or y' }}",
    "{{ 'a if b else c' }}",
    "\n",
    "é",
]

ANGLES_FRAGMENTS = [
    "<dj-include 'a.html'>",
    "<dj-include 'a.html' />",
    "</dj-include>",
    "<dj-card>",
    "</dj-card>",
    "<dj-block name='a'>",
    "</dj-block>",
    "<dj-comment>",
    "</dj-comment>",
    "<dj-verbatim>",
    "</dj-verbatim>",
    "<dj-error-boundary>",
    "</dj-error-boundary>",
    "<dj-csrf/>",
    "<dj-image 'a.png' />",
    "<dj-call 'f(1)' />",
    '<p dj-if="a">',
    '<p dj-elif="b">',
    "<p dj-else>",
    '<li dj-for="a in b">',
    "</li>",
    "<br dj-if='a'>",
    "<p dj-value='a'>",
    "<slot name='a'>",
    "<slot>",
    "</slot>",
    "<b slot='a'>",
    "</b>",
    "{{ a or b }}",
    "{{ a if b else c }}",
    # Things that are never closed
    "{{",
    "{%",
    "<",
    "<dj-",
    "<!--",
    "{% verbatim %}",
    "{% comment %}",
    "'",
    '"',
]


def templates(fragments, alphabet):
    return st.lists(
        st.sampled_from(fragments) | st.text(alphabet=alphabet, max_size=20), max_size=12
    ).map("".join)


@pytest.mark.parametrize("slots_enabled", [True, False])
@given(html=templates(PLAIN_FRAGMENTS + ANGLES_FRAGMENTS, alphabet="ab<>{}%'\"=/-# "))
@properties
def test_any_template_is_converted_or_is_an_error(slots_enabled, settings, html):
    settings.ANGLES = {"slots_enabled": slots_enabled}
    start = time.perf_counter()

    try:
        converted = convert_template(html)
    except TEMPLATE_ERRORS:
        converted = ""

    assert time.perf_counter() - start < MAX_SECONDS
    assert "__DJ_ANGLES_COMMENT_" not in converted


@given(html=templates(PLAIN_FRAGMENTS, alphabet="ab<>'\"=/ "))
@properties
def test_template_without_dj_angles_is_not_changed(html):
    assert convert_template(html) == html


# Arguments for `{% call %}` that are the same in Python
arguments = st.recursive(
    st.sampled_from(["a", "b", "1", "'c'", "None"]),
    lambda values: (
        st.lists(values, max_size=3).map(lambda items: f"[{', '.join(items)}]")
        | st.dictionaries(st.sampled_from(["'x'", "'y'", "1"]), values, max_size=3).map(
            lambda items: f"{{{', '.join(f'{k}: {v}' for k, v in items.items())}}}"
        )
    ),
    max_leaves=6,
)


@given(args=st.lists(arguments, max_size=3), keyword=st.none() | arguments)
@properties
def test_each_render_only_uses_its_own_context(args, keyword):
    if keyword is not None:
        args = [*args, f"k={keyword}"]

    def f(*args, **kwargs):
        return repr((args, kwargs))

    engine = Engine(builtins=["dj_angles.templatetags.dj_angles"], autoescape=False)
    template = engine.from_string(f"{{% call f({', '.join(args)}) %}}")

    for user in ("alice", "bob", "alice"):
        variables = {"f": f, "a": user, "b": [user]}
        expected = eval(f"f({', '.join(args)})", variables.copy())

        assert template.render(Context(variables, autoescape=False)) == expected


# A tree of components. Each leaf is text, and each branch is the content for a component's slots.
contents = st.recursive(
    st.just("text"),
    lambda children: st.lists(
        st.tuples(st.sampled_from(["", "one", "two", "missing"]), children), max_size=4
    ),
    max_leaves=10,
)


def build_component(content, leaves: list[str], template: str) -> str:
    if content == "text":
        leaves.append(f"leaf{len(leaves)};")

        return leaves[-1]

    html = "".join(
        f"<div{f' slot={name!r}' if name else ''}>{build_component(child, leaves, template)}</div>"
        for name, child in content
    )

    return f"<dj-include '{template}'>{html}</dj-include>"


@pytest.mark.parametrize(
    ("template", "slots"),
    [
        ("all.html", {"", "one", "two"}),
        ("named.html", {"one", "two"}),
        ("nested.html", {"", "one", "two"}),
    ],
)
@given(content=contents)
@properties
def test_slot_content_is_rendered_once(template, slots, settings, content):
    settings.ANGLES = {"slots_enabled": True}
    components = {
        "all.html": "<slot name='one'>x</slot><slot></slot><slot name='two'>y</slot>",
        "named.html": "<p><slot name='two'></slot></p><slot name='one'/>",
        # Passes its slots on to another component
        "nested.html": (
            "<dj-include 'all.html'><i slot='one'><slot name='two'></slot></i>"
            "<slot></slot><slot name='one'></slot></dj-include>"
        ),
    }
    engine = Engine(
        builtins=["dj_angles.templatetags.dj_angles_slots"],
        loaders=[
            (
                "django.template.loaders.locmem.Loader",
                {name: convert_template(html) for name, html in components.items()},
            )
        ],
    )
    leaves: list[str] = []
    html = build_component(content, leaves, template)
    rendered = engine.from_string(convert_template(html)).render(Context())

    def get_visible(content, *, is_visible=True):
        """Content for a slot that the component doesn't have is not rendered."""

        if content == "text":
            return [is_visible]

        return [
            leaf
            for name, child in content
            for leaf in get_visible(child, is_visible=is_visible and (not name or name in slots))
        ]

    expected = [
        leaf for leaf, is_visible in zip(leaves, get_visible(content), strict=True) if is_visible
    ]

    assert sorted(re.findall(r"leaf\d+;", rendered)) == sorted(expected)
