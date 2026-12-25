import time

import pytest

from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    "html",
    [
        "<p>Use dj-if here</p>",
        "<p>Use dj-if='a' here</p>",
        "<p>Use dj-if=a here</p>",
        "<p>Use dj-elif='a' here</p>",
        "<p>Use dj-else here</p>",
        "<p>Use dj-for here</p>",
        "<p>Use dj-for='a in b' here</p>",
        "<p>Use dj-empty here</p>",
        "<p>Use dj-value here</p>",
        "<p>Use dj-value='a' here</p>",
        "Use dj-if='a' without a tag",
        "<pre>&lt;p dj-if='a'&gt;&lt;/p&gt; &lt;p dj-else&gt;</pre>",
        "<p title=\"the dj-if='a' attribute\">b</p>",
        "<p title = \"the dj-value='a' attribute\">b</p>",
        "<script>const a = \" dj-if='b' \"</script>",
        "<!-- dj-if='a' -->",
        "<p>1 < 2 dj-if='a' </p>",
    ],
)
def test_not_an_attribute(html):
    assert convert_template(html) == html


@pytest.mark.parametrize(
    "attributes",
    [
        "{% if n > 1 %}class='b'{% endif %}",
        '{% if n > 1 %}title="it\'s"{% endif %}',
        "{% if n == \"it's\" %}class='b'{% endif %}",
        'class="{% if n > "1" %}b{% endif %}"',
        "class=\"{{ n|default:'>' }}\"",
        'class="{{ n|default:">" }}"',
        "title=it's",
        'class="b""',
        'title="b <c"',
        "title='a > b'",
        "title = 'a > b'",
        "'a > b'",
        "@click=\"a = b > c ? '{' : '}'\"",
        "data-a={{ a }}",
        "disabled",
    ],
)
@pytest.mark.parametrize("before", [True, False], ids=["before", "after"])
def test_attribute_next_to(attributes, before):
    tag = f"<p {attributes} dj-if='a'>" if before else f"<p dj-if='a' {attributes}>"

    actual = convert_template(f"{tag}x</p><b>After</b>")

    assert actual == f"{{% if a %}}<p {attributes}>x</p>{{% endif %}}<b>After</b>"


def test_text_and_attribute():
    html = "<p dj-if='a'>Use dj-else for the other</p><p dj-else>b</p>"

    actual = convert_template(html)

    assert actual == "{% if a %}<p>Use dj-else for the other</p>{% else %}<p>b</p>{% endif %}"


def test_tag_with_a_custom_prefix(settings):
    settings.ANGLES["initial_tag_regex"] = r"(dj-|\$)"

    actual = convert_template("<$include 'a.html' dj-if='a' />")

    assert actual.startswith("{% if a %}")


@pytest.mark.parametrize(
    "text", ["<p ", "<p a='", "{%", "{{", "='", "= ", "<p {% ' \" ", "<p {% dj-if='a' "]
)
def test_unclosed_is_not_slow(text):
    html = "<p " + text * 1_000 + " dj-if='a' "

    start = time.perf_counter()
    convert_template(html)

    assert time.perf_counter() - start < 2
