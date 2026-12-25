import pytest

from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    "start, end",
    [
        ("my-card", "my-card"),
        ("h{{ level }}", "h{{ level }}"),
        ("{{ tag }}", "{{ tag }}"),
        ("svg:g", "svg:g"),
        ("DIV", "div"),
    ],
)
@pytest.mark.parametrize(
    "content",
    [
        "x",
        "<my>y</my>",
        "<!-- </my-card></div></svg:g> -->",
        "<b title='</my-card></div></svg:g>'>y</b>",
        "<script>'</my-card></div></svg:g>'</script>",
    ],
)
def test_condition_contains_the_whole_element(start, end, content):
    actual = convert_template(f"<{start} dj-if='a'>{content}</{end}><p>z</p>")

    assert actual == f"{{% if a %}}<{start}>{content}</{end}>{{% endif %}}<p>z</p>"


def test_component():
    actual = convert_template("<dj-card dj-if='a'>x</dj-card>")

    assert actual == "{% if a %}<dj-card>{% include 'card.html' %}x</dj-card>{% endif %}"


def test_else():
    actual = convert_template(
        "<my-a dj-if='a'>1</my-a><my-a dj-elif='b'>2</my-a><my-a dj-else>3</my-a>"
    )

    assert actual == (
        "{% if a %}<my-a>1</my-a>{% elif b %}<my-a>2</my-a>{% else %}<my-a>3</my-a>{% endif %}"
    )


def test_loop():
    actual = convert_template("<my-a dj-for='a in b'>1</my-a><my-a dj-empty>2</my-a>")

    assert actual == "{% for a in b %}<my-a>1</my-a>{% empty %}<my-a>2</my-a>{% endfor %}"


def test_value():
    assert convert_template("<my-a dj-value='b'>c</my-a>") == "<my-a>{{ b }}</my-a>"
    assert convert_template("<my-a dj-value='b' />") == "<my-a>{{ b }}</my-a>"


def test_in_a_script():
    html = "<script>const a = \"<my-a dj-if='b'>c</my-a>\"</script>"

    assert convert_template(html) == (
        '<script>const a = "{% if b %}<my-a>c</my-a>{% endif %}"</script>'
    )
