import time

import pytest

from dj_angles.html_tags import find_end_index, get_html_tags


@pytest.mark.parametrize(
    "tag, name, attributes",
    [
        ("<p>", "p", ""),
        ("<p class='a'>", "p", " class='a'"),
        ("<p title='a > b'>", "p", " title='a > b'"),
        ("<p title = 'a > b'>", "p", " title = 'a > b'"),
        ("<dj-include 'a > b' >", "dj-include", " 'a > b' "),
        ("<p title=it's>", "p", " title=it's"),
        ("<p title='it's>", "p", " title='it's"),
        ('<p class="a"">', "p", ' class="a""'),
        ('<p title="never closed>', "p", ' title="never closed'),
        ("<p {% if a > b %}c{% endif %}>", "p", " {% if a > b %}c{% endif %}"),
        ('<p class="{% if a > "b" %}c{% endif %}">', "p", ' class="{% if a > "b" %}c{% endif %}"'),
        ("<p title={{ a|default:'>' }}>", "p", " title={{ a|default:'>' }}"),
        ("<a href=/b/c>", "a", " href=/b/c"),
        ("<p\n  a\n>", "p", "\n  a\n"),
        ("<dj-Card!>", "dj-Card!", ""),
        ("<dj-a/b.html:1>", "dj-a/b.html:1", ""),
        ("<$include>", "$include", ""),
        ("<h{{ level }} id='a'>", "h{{ level }}", " id='a'"),
        ("<{{ name|default:'a > b' }}>", "{{ name|default:'a > b' }}", ""),
    ],
)
def test_tag(tag, name, attributes):
    (first, *_) = get_html_tags(f"a < b {tag} c")

    assert (first.source, first.name, first.attributes) == (tag, name, attributes)
    assert not first.is_end
    assert not first.is_self_closing
    assert first.is_html


@pytest.mark.parametrize("tag", ["<br/>", "<br />", "<dj-a/b />", "<p a='b'/>", "<p {% a > b %}/>"])
def test_self_closing(tag):
    (found,) = get_html_tags(tag)

    assert found.source == tag
    assert found.is_self_closing
    assert not found.attributes.endswith("/")


def test_end_tag():
    assert [(t.name, t.is_end) for t in get_html_tags("<b></b ><b></b a='c'>")] == [
        ("b", False),
        ("b", True),
        ("b", False),
        ("b", True),
    ]


@pytest.mark.parametrize(
    "html", ["", "a < b", "a <= b > c", "<!DOCTYPE html>", "<p", "<p a='b", "< p>"]
)
def test_not_a_tag(html):
    assert get_html_tags(html) == ()


@pytest.mark.parametrize(
    "html",
    [
        "<script>x = '%s'</script>",
        "<STYLE a='b'>%s</STYLE >",
        "<!-- %s -->",
        "{%% trans '%s' %%}",
        "{{ a|default:'%s' }}",
        "<p title='%s'>",
        "<script>if (a<b && c) { %s }</script>",
    ],
)
def test_only_looks_like_a_tag(html):
    tags = get_html_tags(f"{html % '<i></i>'}<i>")
    found = [t for t in tags if t.name == "i"]

    assert [t.is_html for t in found] == [False, False, True]
    assert [t.start for t in tags] == sorted(t.start for t in tags)
    assert find_end_index(tags, tags.index(found[0])) == tags.index(found[1])
    assert find_end_index(tags, tags.index(found[2])) is None


@pytest.mark.parametrize(
    "html, end",
    [
        ("<p></p>", "</p>"),
        ("<my-card><my></my></my-card>", "</my-card>"),
        ("<p><p></p><p/></P>", "</P>"),
        ("<p><!-- </p> --></p >", "</p >"),
        ("<p><b title='</p>'></p\n>", "</p\n>"),
        ("<h{{ a }}></h1></h{{ a }}>", "</h{{ a }}>"),
        ("<br></br>", "<br>"),
        ("<p/></p>", "<p/>"),
    ],
)
def test_find_end_index(html, end):
    tags = get_html_tags(html)

    assert tags[find_end_index(tags, 0)].source == end


def test_get_attribute():
    (tag,) = get_html_tags("<p A='b' c=\"d e\" f=g h i = 'j'>")

    assert [tag.get_attribute(name) for name in "acfhix"] == ["b", "d e", "g", "", "j", None]


@pytest.mark.parametrize(
    "html, expected",
    [
        ("<p ^>", True),
        ("<p a='b' ^ c>", True),
        ("<p {% if a > b %}c{% endif %} ^>", True),
        ("<p title=it's ^>", True),
        ("<p>^</p>", False),
        ("^<p a>", False),
        ("<p title='a ^ b'>", False),
        ("<p title = 'a ^ b'>", False),
        ("<p {% if a ^ b %}>", False),
        ("<p title={{ a ^ b }}>", False),
    ],
)
def test_has_attribute_at(html, expected):
    position = html.index("^")
    tag = get_html_tags(html.replace("^", " "))[0]

    assert tag.has_attribute_at(position) is expected


@pytest.mark.parametrize(
    "text",
    [
        "<",
        "<p ",
        "<p a='",
        '<p a="',
        "{%",
        "{{",
        "='",
        "= ",
        "<!--",
        "<script>",
        "<p {% ' \" ",
        "<a/",
    ],
)
def test_never_closed_is_not_slow(text):
    start = time.perf_counter()
    get_html_tags(f"<p {text * 1_000}")

    assert time.perf_counter() - start < 1
