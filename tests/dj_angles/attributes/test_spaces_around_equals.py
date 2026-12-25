import pytest

from dj_angles.attributes import Attributes
from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    "attributes, expected",
    [
        ("class = 'a'", "class='a'"),
        ("class= 'a'", "class='a'"),
        ("class ='a'", "class='a'"),
        ("class   =   'a b' id = c d", "class='a b' id=c d"),
        ("class = {{ a }} id = 'b'", "class={{ a }} id='b'"),
        ("class = {% if a %}'b'{% endif %}", "class={% if a %}'b'{% endif %}"),
        # Not a space around the `=` of an attribute
        ("href=/a?b= class='c'", "href=/a?b= class='c'"),
        ("'a.html' with b=1", "'a.html' with b=1"),
        ("title=' = ' b", "title=' = ' b"),
        ("{% if a = b %}c{% endif %} d", "{% if a = b %}c{% endif %} d"),
        ("{% if a %} ='b' {% endif %}", "{% if a %} ='b' {% endif %}"),
    ],
)
def test_spaces_around_equals(attributes, expected):
    assert str(Attributes(attributes)) == expected


def test_value():
    assert Attributes("template = 'a.html'").get("template").value == "'a.html'"


def test_convert_template():
    actual = convert_template("<dj-include\n  template\n  =\n  'a.html' no-wrap />")

    assert actual == "{% include 'a.html' %}"
