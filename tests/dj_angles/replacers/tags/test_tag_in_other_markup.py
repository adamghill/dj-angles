import pytest

from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    "html, expected",
    [
        ('<p title="<dj-csrf />">', '<p title="{% csrf_token %}">'),
        ("<script>a<b; <dj-csrf /></script>", "<script>a<b; {% csrf_token %}</script>"),
        ("a<b <dj-csrf />", "a<b {% csrf_token %}"),
        ("<dj-form title='<dj-csrf />'>x</dj-form>", "<form title='<dj-csrf />'>x</form>"),
        ("<dj-csrf</p>", "<dj-csrf</p>"),
        # Without a name
        ("<dj-->", "<dj-->"),
        ("<dj-!>", "<dj-!>"),
        ("<dj-_ 'a' />", "<dj-_ 'a' />"),
        ("<dj--></dj-->", "<dj--></dj-->"),
    ],
)
def test_tag_in_other_markup(html, expected):
    assert convert_template(html) == expected


def test_initial_tag_regex_that_looks_at_the_attributes(settings):
    settings.ANGLES["initial_tag_regex"] = r"(x-(?=\w+ 'a))"

    assert convert_template("<x-include 'a.html' /><x-include 'b.html' />") == (
        "<dj-a>{% include 'a.html' %}</dj-a><x-include 'b.html' />"
    )
