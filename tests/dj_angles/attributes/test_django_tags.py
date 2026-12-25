import pytest
from django.template import Context, Engine

from dj_angles.attributes import Attributes
from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    "attributes",
    [
        "data-a={{ a }} data-b={{ b }}",
        "{{ a }} {{ a }}",
        "{% if a %}x{% endif %} {% if b %}y{% endif %}",
        "{% if a %}x='1'{% endif %}{% if b %}y='2'{% endif %}",
        "{% if a == 1 %}class='x'{% endif %}",
        "{% if a %}class='x' id='y'{% endif %}",
        "{% if a %} class='x' {% else %} class='y' {% endif %}",
        "class='{% if a %}x y{% endif %}' id='z'",
        'class="{% if a == "x y" %}b{% endif %}" id="z"',
        "title=\"{{ a|default:'x = y' }}\" id='z'",
        "data-{{ a }}='x' data-{{ b }}='y'",
        # Never closed
        "a={{ b c={% d",
    ],
)
def test_nothing_is_lost(attributes):
    assert str(Attributes(attributes)) == attributes


def test_attributes_next_to_django_tags():
    attributes = Attributes("{% if a = b %}x{% endif %} title={{ a b }} id='c'")

    assert [a.key for a in attributes] == ["{% if a = b %}x{% endif %}", "title", "id"]
    assert attributes.pop_value("title") == "{{ a b }}"
    assert str(attributes) == "{% if a = b %}x{% endif %} id='c'"


def test_repeated_attribute_is_still_ignored():
    assert str(Attributes("a='1' b a='2'")) == "a='1' b"


def test_remove_and_pop_with_repeated_django_tags():
    attributes = Attributes("{{ a }} ajax {% if b %}c{% endif %} {{ a }}")

    attributes.remove("ajax")
    first = attributes.pop(0)

    assert first.key == "{{ a }}"
    assert str(attributes) == "{% if b %}c{% endif %} {{ a }}"


@pytest.mark.parametrize(
    "html, expected",
    [
        (
            "<dj-form data-a={{ a }} data-b={{ b }} ajax>x</dj-form>",
            "<ajax-form swap='outerHTML' delay='0'><form data-a=1 data-b=2>x</form></ajax-form>",
        ),
        (
            "<dj-form {% if a %}x{% endif %} {% if c %}y{% endif %} {% if b %}z{% endif %}></dj-form>",
            "<form x  z></form>",
        ),
    ],
)
def test_render(html, expected):
    template = Engine().from_string(convert_template(html))

    assert template.render(Context({"a": 1, "b": 2})) == expected
