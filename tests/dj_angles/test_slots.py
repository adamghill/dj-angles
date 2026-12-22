import pytest
from django.template import Context, Engine, TemplateDoesNotExist
from django.template.loader import get_template

from dj_angles.replacers import convert_template


@pytest.fixture
def render(settings, tmp_path):
    settings.ANGLES = {"slots_enabled": True}
    engine = Engine(dirs=[str(tmp_path)], loaders=["dj_angles.template_loader.Loader"])

    def _render(page, *contexts, **components):
        for name, html in {**components, "page": page}.items():
            (tmp_path / f"{name}.html").write_text(html)

        template = engine.get_template("page.html")
        results = [template.render(Context(context)) for context in contexts or ({},)]

        return results if len(results) > 1 else results[0]

    return _render


CARD = '<h1>{{ title }}</h1><slot name="body">default</slot>'


def test_component_uses_the_context(render):
    actual = render(
        "<dj-include 'card.html'><b slot='body'>{{ name }}</b></dj-include>",
        {"title": "one", "name": "alice"},
        {"title": "two", "name": "<bob>"},
        card=CARD,
    )

    assert actual == [
        "<dj-card><h1>one</h1><slot name=\"body\"><b slot='body'>alice</b></slot></dj-card>",
        "<dj-card><h1>two</h1><slot name=\"body\"><b slot='body'>&lt;bob&gt;</b></slot></dj-card>",
    ]


@pytest.mark.parametrize(
    "page, expected",
    [
        # Without content for the slot
        ("<dj-card no-wrap />", '<h1>page</h1><slot name="body">default</slot>'),
        ("<dj-card no-wrap> </dj-card>", '<h1>page</h1><slot name="body">default</slot> '),
        # Arguments
        (
            "<dj-card no-wrap with title='T'><b slot='body'>{{ title }}</b></dj-card>",
            "<h1>T</h1><slot name=\"body\"><b slot='body'>page</b></slot>",
        ),
        (
            "<dj-card no-wrap only><b slot='body'>{{ title }}</b></dj-card>",
            "<h1></h1><slot name=\"body\"><b slot='body'>page</b></slot>",
        ),
        # Wrapping
        (
            "<dj-card shadow><b slot='body'>x</b></dj-card>",
            "<dj-card><template shadowrootmode='open'><h1>page</h1>"
            "<slot name=\"body\"><b slot='body'>x</b></slot></template></dj-card>",
        ),
        # Tags and attributes for the content
        (
            "<dj-card no-wrap only><b slot='body' dj-if='missing'>x</b></dj-card>",
            '<h1></h1><slot name="body">default</slot>',
        ),
        (
            "<dj-card no-wrap only><b slot='body' dj-for='i in \"12\"'>{{ i }}</b></dj-card>",
            "<h1></h1><slot name=\"body\"><b slot='body'>1</b><b slot='body'>2</b></slot>",
        ),
        (
            "<dj-card no-wrap only>{% if title %}<b slot='body'>x</b>{% endif %}</dj-card>",
            "<h1></h1><slot name=\"body\"><b slot='body'>x</b></slot>",
        ),
        (
            "<dj-card no-wrap only><dj-icon slot='body' /></dj-card>",
            "<h1></h1><slot name=\"body\"><dj-icon slot='body'>icon</dj-icon></slot>",
        ),
        (
            "<dj-card no-wrap only><script slot='body'>'<b>' < 1</script></dj-card>",
            "<h1></h1><slot name=\"body\"><script slot='body'>'<b>' < 1</script></slot>",
        ),
        # Content for a slot that doesn't exist is ignored
        (
            "<dj-card no-wrap only><b slot='missing'>x</b></dj-card>",
            '<h1></h1><slot name="body">default</slot>',
        ),
        # Content without a slot is kept
        (
            "<dj-card no-wrap only>text<b slot='body'>x</b></dj-card>",
            "<h1></h1><slot name=\"body\"><b slot='body'>x</b></slot>text",
        ),
        # Only elements directly inside of the component are for its slots
        (
            "<dj-card no-wrap only><x-tabs><b slot='body'>x</b></x-tabs></dj-card>",
            "<h1></h1><slot name=\"body\">default</slot><x-tabs><b slot='body'>x</b></x-tabs>",
        ),
        (
            "<!-- <slot name='a'> --><b slot='body'>x</b>",
            "<!-- <slot name='a'> --><b slot='body'>x</b>",
        ),
    ],
)
def test_content(page, expected, render):
    assert render(page, {"title": "page"}, card=CARD, icon="icon") == expected


def test_nested_component(render):
    actual = render(
        """<dj-card only><div slot="body"><dj-card only><b slot="body">in</b></dj-card></div></dj-card>""",
        card=CARD,
    )

    inner = '<dj-card><h1></h1><slot name="body"><b slot="body">in</b></slot></dj-card>'
    assert actual == (
        f'<dj-card><h1></h1><slot name="body"><div slot="body">{inner}</div></slot></dj-card>'
    )


def test_slots_do_not_reach_a_component_included_by_the_component(render):
    actual = render(
        "<dj-outer no-wrap><b slot='body'>x</b></dj-outer>",
        outer='<dj-inner no-wrap /><slot name="body"></slot>',
        inner='<slot name="body">inner</slot>',
    )

    assert actual == '<slot name="body">inner</slot><slot name="body"><b slot=\'body\'>x</b></slot>'


def test_component_passes_its_slot_to_another_component(render):
    actual = render(
        "<dj-outer no-wrap><b slot='text'>x</b></dj-outer>",
        outer="<dj-inner no-wrap><i slot='body'><slot name='text'></slot></i></dj-inner>",
        inner="<slot name='body'></slot>",
    )

    assert actual == (
        "<slot name='body'><i slot='body'><slot name='text'><b slot='text'>x</b></slot></i></slot>"
    )


@pytest.mark.parametrize(
    "component, expected",
    [
        ("<p><slot>default</slot></p>", "<p><slot>text</slot></p>"),
        ("<p><slot /></p>", "<p><slot>text</slot></p>"),
        ("<p>{% if missing %}<slot></slot>{% endif %}</p>", "<p></p>"),
        ("<dj-extends 'base' /><dj-block 'a'><slot></slot></dj-block>", "<p><slot>text</slot></p>"),
    ],
)
def test_default_slot(component, expected, render):
    actual = render(
        "<dj-card no-wrap> text </dj-card>",
        card=component,
        base="<p>{% block a %}{% endblock %}</p>",
    )

    assert actual == expected


def test_default_slot_without_content(render):
    actual = render("<dj-card no-wrap><!-- a --></dj-card>", card="<slot>default</slot>")
    assert actual == "<slot><!-- a --></slot>"

    actual = render("<dj-card2 no-wrap />", card2="<slot>default</slot>")
    assert actual == "<slot>default</slot>"


def test_component_in_a_loop(render):
    actual = render(
        "{% for i in '12' %}<dj-card no-wrap only><b slot='body'>{{ i }}</b></dj-card>{% endfor %}",
        card="<slot name='body'></slot>",
    )

    assert actual == "".join(f"<slot name='body'><b slot='body'>{i}</b></slot>" for i in "12")


def test_component_in_an_error_boundary(settings, tmp_path):
    settings.ANGLES = {"slots_enabled": True}
    settings.TEMPLATES = [
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "DIRS": [str(tmp_path)],
            "OPTIONS": {"loaders": ["dj_angles.template_loader.Loader"]},
        }
    ]
    (tmp_path / "card.html").write_text(CARD)
    (tmp_path / "page.html").write_text(
        "<dj-error-boundary><dj-card no-wrap><b slot='body'>x</b></dj-card></dj-error-boundary>"
    )

    assert get_template("page.html").render({"title": "T"}) == (
        "<dj-error-boundary><h1>T</h1><slot name=\"body\"><b slot='body'>x</b></slot></dj-error-boundary>"
    )


def test_missing_component(render):
    with pytest.raises(TemplateDoesNotExist):
        render("<dj-missing><b slot='body'>x</b></dj-missing>")


@pytest.mark.parametrize(
    "html",
    [
        "<slot name='a\"b'></slot>",
        "<slot name='{{ a }}'></slot>",
        "<slot name='a'>",
        "<b slot='a'>x</b>",
        "<style>a > slot {}</style>",
    ],
)
def test_left_alone(html, settings):
    settings.ANGLES = {"slots_enabled": True}
    assert convert_template(html) == html


def test_disabled():
    html = "<slot name='a'></slot><dj-card><b slot='a'>x</b></dj-card>"
    expected = "<slot name='a'></slot><dj-card>{% include 'card.html' %}<b slot='a'>x</b></dj-card>"

    assert convert_template(html) == expected


def test_tags_are_added_to_the_engine_once():
    engine = Engine(loaders=["dj_angles.template_loader.Loader"] * 2)
    libraries = len(engine.template_builtins)

    assert len(engine.template_loaders) == 2
    assert len(engine.template_builtins) == libraries + 1
