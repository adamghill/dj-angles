import pytest

from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    "attributes",
    [
        "{% if n > 1 %}class='a'{% endif %}",
        "{% if n > 1 %}class='a'{% endif %} {% if n > 2 %}id='b'{% endif %}",
        "class=\"{% if n > '1' %}a{% endif %}\"",
        'class="{% if n > "1" %}a{% endif %}"',
        "title={{ a|default:'>' }}",
        "title=it's",
        "title='a > b'",
        "action=/a/b",
        'title="never closed',
    ],
)
def test_the_tag_ends_after_the_attributes(attributes):
    actual = convert_template(f"<dj-form {attributes}>x</dj-form><p>y</p>")

    assert actual == f"<form {attributes}>x</form><p>y</p>"


def test_two_tags_with_a_stray_quote():
    actual = convert_template("<dj-form title=it's>x</dj-form><dj-form title='b'>y</dj-form>")

    assert actual == "<form title=it's>x</form><form title='b'>y</form>"


def test_self_closing():
    actual = convert_template("<dj-image 'a.png' {% if n > 1 %}hidden{% endif %}/>x")

    assert actual == "<img src=\"{% static 'a.png' %}\" {% if n > 1 %}hidden{% endif %} />x"


def test_slot(settings):
    settings.ANGLES["slots_enabled"] = True
    html = "<dj-card><b {% if n > 1 %}hidden{% endif %} slot='x'>a</b></dj-card>"

    assert '{% dj_angles_fill "x" %}<b {% if n > 1 %}' in convert_template(html)
