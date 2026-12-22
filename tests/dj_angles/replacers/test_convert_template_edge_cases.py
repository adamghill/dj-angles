import pytest
from django.template import Context, Origin, Template

from dj_angles.exceptions import InvalidEndTagError
from dj_angles.replacers import convert_template


@pytest.mark.parametrize(
    ("template", "expected"),
    [
        # `no-wrap`
        ("<dj-include 'a.html' no-wrap />", "{% include 'a.html' %}"),
        ("<dj-include 'a.html' no-wrap></dj-include>", "{% include 'a.html' %}"),
        ("<dj-include template='a.html' no-wrap></dj-include>", "{% include 'a.html' %}"),
        ("<dj-a no-wrap />", "{% include 'a.html' %}"),
        ("<dj-a no-wrap></dj-a>", "{% include 'a.html' %}"),
        # The end tag of a tag without content
        ("<dj-call code='a()'></dj-call>", "{% call a() %}"),
        # `shadow` with an end tag
        (
            "<dj-include 'a.html' shadow></dj-include>",
            "<dj-a><template shadowrootmode='open'>{% include 'a.html' %}</template></dj-a>",
        ),
        (
            "<dj-a shadow></dj-a>",
            "<dj-a><template shadowrootmode='open'>{% include 'a.html' %}</template></dj-a>",
        ),
        # `>` inside of a quoted attribute
        ("<dj-include 'a.html' b=\"c > d\" />", "<dj-a>{% include 'a.html' b=\"c > d\" %}</dj-a>"),
        ("<dj-include 'a.html' b='c > d' />", "<dj-a>{% include 'a.html' b='c > d' %}</dj-a>"),
        ('<p dj-if="a" title="b > c">d</p>', '{% if a %}<p title="b > c">d</p>{% endif %}'),
        ('<p title="b < c" dj-if="a">d</p>', '{% if a %}<p title="b < c">d</p>{% endif %}'),
        ('<p title="b <c" dj-if="a">d</p>', '{% if a %}<p title="b <c">d</p>{% endif %}'),
        # A quote that is never closed
        ("<dj-include 'a.html' b=c' />", "<dj-a>{% include 'a.html' b=c' %}</dj-a>"),
        # Self-closing without a space
        ("<dj-csrf/>", "{% csrf_token %}"),
        ("<dj-a/>", "<dj-a>{% include 'a.html' %}</dj-a>"),
        # Verbatim
        (
            "{% verbatim %}<dj-a />{{ b or c }}{% endverbatim %}",
            "{% verbatim %}<dj-a />{{ b or c }}{% endverbatim %}",
        ),
        (
            "<dj-verbatim><dj-a />{{ b or c }}</dj-verbatim>",
            "{% verbatim %}<dj-a />{{ b or c }}{% endverbatim %}",
        ),
        # Nested error boundaries
        (
            "<dj-error-boundary>a<dj-error-boundary>b</dj-error-boundary>c</dj-error-boundary><dj-csrf />",
            "<dj-error-boundary>a<dj-error-boundary>b</dj-error-boundary>c</dj-error-boundary>{% csrf_token %}",
        ),
        (
            "<dj-block 'a' error-boundary><dj-block 'b'>c</dj-block></dj-block>",
            "{% block a %}{% block b %}c{% endblock b %}{% endblock a %}",
        ),
    ],
)
def test_convert_template(template, expected):
    assert convert_template(template) == expected


@pytest.mark.parametrize(
    "template",
    [
        "a<dj-comment>{{ secret }}</dj-comment>b",
        "a<dj-comment note='x'>b<dj-comment>c</dj-comment>d</dj-comment>b",
        "a<dj-comment>{% comment %}c{% endcomment %}</dj-comment>b",
        "a{% comment %}<dj-comment>c</dj-comment>{% endcomment %}b",
    ],
)
def test_dj_comment_is_not_rendered(template):
    assert Template(convert_template(template)).render(Context({"secret": "secret"})) == "ab"


def test_end_tag_without_a_start_tag():
    with pytest.raises(InvalidEndTagError, match=r"^</dj-include> has no start tag$"):
        convert_template("</dj-include>")


def test_end_tag_that_does_not_match():
    with pytest.raises(
        InvalidEndTagError, match=r"^</dj-include> does not match <dj-block 'a'> in index.html$"
    ):
        convert_template("<dj-block 'a'></dj-include>", origin=Origin("index.html"))


def test_empty_tag_prefix(settings):
    settings.ANGLES = {"initial_tag_regex": None, "map_explicit_tags_only": True}

    assert convert_template("<debug /><p>a</p>") == "{% debug %}<p>a</p>"


@pytest.mark.parametrize(
    ("attribute", "expected"),
    [
        ("", '<dj-slot><slot name="a"><b slot="a">c</b></slot></dj-slot>'),
        ("no-wrap", '<slot name="a"><b slot="a">c</b></slot>'),
        (
            "shadow",
            '<dj-slot><template shadowrootmode=\'open\'><slot name="a"><b slot="a">c</b></slot></template></dj-slot>',
        ),
    ],
)
def test_slots_with_wrapping_attributes(attribute, expected, settings, tmp_path):
    (tmp_path / "slot.html").write_text('<slot name="a"></slot>')
    settings.ANGLES = {"slots_enabled": True}
    settings.TEMPLATES = [
        {"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [str(tmp_path)]},
    ]

    template = f"<dj-include 'slot.html' {attribute}><b slot='a'>c</b></dj-include>"

    assert convert_template(template) == expected
