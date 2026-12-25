"""User data must be escaped, and never become part of a template's source."""

from html.parser import HTMLParser

import pytest
from django.http import HttpResponse, JsonResponse
from django.template import Context, Engine
from django.test import RequestFactory
from hypothesis import HealthCheck, given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st

from dj_angles.replacers import convert_template

SCRIPT = "<script>alert(1)</script>"

# Gets out of a quoted attribute, adds an attribute if there aren't quotes, and is template syntax
PAYLOAD = f"x onxss=1 '\" onxss=1 >{SCRIPT}{{{{ secret }}}}{{% if secret %}}EXECUTED{{% endif %}}"

COMPONENTS = {
    "component.html": (
        "<i title='{{ title }}'>{{ a }}</i><slot name='one'></slot><slot>{{ a }}</slot>"
    ),
}


def render(html: str, context: dict | None = None, loaders: dict | None = None) -> str:
    engine = Engine(
        builtins=[
            "dj_angles.templatetags.dj_angles",
            "dj_angles.templatetags.dj_angles_slots",
            "django.templatetags.static",
        ],
        loaders=[("django.template.loaders.locmem.Loader", loaders or {})],
    )

    return engine.from_string(convert_template(html)).render(Context(context or {}))


def json_view(request):
    return JsonResponse({"name": SCRIPT})


def text_view(request):
    return HttpResponse(SCRIPT, content_type="text/plain")


def html_view(request):
    return HttpResponse("<b>html</b>")


@pytest.mark.parametrize("name", ["json_view", "text_view"])
def test_view_escapes_a_response_that_is_not_html(name):
    context = {"request": RequestFactory().get("/")}
    rendered = render(f"{{% view '{__name__}.{name}' %}}", context)

    assert "&lt;script&gt;" in rendered
    assert "<script>" not in rendered


def test_view_does_not_escape_html():
    context = {"request": RequestFactory().get("/")}

    assert render(f"{{% view '{__name__}.html_view' %}}", context) == "<b>html</b>"


def test_view_autoescape_off():
    context = {"request": RequestFactory().get("/")}
    html = f"{{% autoescape off %}}{{% view '{__name__}.text_view' %}}{{% endautoescape %}}"

    assert render(html, context) == SCRIPT


@pytest.mark.parametrize("with_debug", [True, False])
@pytest.mark.parametrize("with_tried", [True, False])
def test_error_boundary_escapes_the_error(monkeypatch, settings, with_debug, with_tried):
    settings.DEBUG = True

    from django.template import TemplateSyntaxError

    def fail(*args, **kwargs):
        exception = TemplateSyntaxError(PAYLOAD)

        if with_debug:
            exception.template_debug = {"name": PAYLOAD, "during": "during", "message": PAYLOAD}
        if with_tried:
            exception.tried = [PAYLOAD]

        raise exception

    monkeypatch.setattr("dj_angles.replacers.tags._validate_template", fail)
    rendered = render("<dj-error-boundary>a</dj-error-boundary>", {"secret": "LEAKED VALUE"})

    assert "&lt;script&gt;" in rendered
    assert "<script>" not in rendered
    assert "LEAKED VALUE" not in rendered
    assert "&#125;EXECUTED" in rendered  # Shown as text


def test_error_boundary_does_not_execute_what_the_fallback_outputs(settings, tmp_path):
    (tmp_path / "fallback.html").write_text("<b>{% now '\\{\\{ \\s\\e\\c\\r\\e\\t \\}\\}' %}</b>")
    settings.TEMPLATES = [
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "DIRS": [str(tmp_path)],
        }
    ]
    html = (
        "<dj-error-boundary default='fallback.html'><dj-include 'nope.html' /></dj-error-boundary>"
    )
    rendered = render(
        html,
        {"secret": "LEAKED VALUE"},
        {"fallback.html": (tmp_path / "fallback.html").read_text()},
    )

    assert "<b>{{ secret }}</b>" in rendered


OUTPUTS = [
    "<dj-error-boundary><p title='{{ a }}'>{{ a }}</p></dj-error-boundary>",
    "{{ a }}",
    "{{ missing or a }}",
    "{{ a or missing }}",
    "{{ a if a else missing }}",
    "{{ missing if missing else a }}",
    "{% call f() %}",
    "{% call f() as b %}{{ b }}",
    "{% call same(a) %}",
    "{% call same([a]) %}",
    "{% call same({'k': a}) %}",
    "{% template t(c) %}{{ c }}{% endtemplate %}{% call t(a) %}",
    "{% template t() with context %}{{ a }}{% endtemplate %}{% call t() %}",
    "<dj-call code='f()' />",
    "<dj-call code='f()' as='b' />{{ b }}",
    "<p dj-value='a'></p>",
    "<p dj-value='a|upper'></p>",
    "<p title='{{ a }}' dj-if='a'>b</p>",
    '<p dj-if="missing">b</p><p dj-else class="{{ a }}">c</p>',
    "<li dj-for='c in list' title=\"{{ c }}\">{{ c }}</li>",
    "<dj-image 'a.png' alt='{{ a }}' />",
    "<dj-css 'a.css' title=\"{{ a }}\" />",
    "<dj-form action='{{ a }}' ajax csrf><input value=\"{{ a }}\"></dj-form>",
    "<dj-include 'component.html' class='{{ a }}' with title=a />",
    "<dj-include 'component.html' class=\"{{ a }}\" with title=a only />",
    "<dj-include 'component.html' shadow with title=a />",
    "<dj-include 'component.html'><b slot='one' title='{{ a }}'>{{ a }}</b>{{ a }}</dj-include>",
]

WRAPPERS = [
    "<p dj-if='a'>%s</p>",
    "<p dj-for='c in list'>%s</p>",
    "<dj-block name='b%d'>%s</dj-block>",
    "<dj-spaceless>%s</dj-spaceless>",
    "<dj-autoescape-on>%s</dj-autoescape-on>",
    "<dj-autoescape-off>safe</dj-autoescape-off>%s",
    "<dj-include 'component.html'>%s</dj-include>",
    "<dj-include 'component.html'><div slot='one'>%s</div></dj-include>",
]


class Parser(HTMLParser):
    """Finds what a browser would run."""

    def __init__(self, html):
        super().__init__()
        self.found = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "script" or any(name.startswith("onxss") for name, _ in attrs):
            self.found.append(self.get_starttag_text())


@st.composite
def pages(draw):
    names = iter(range(100))

    def wrap(html):
        wrapper = draw(st.sampled_from(WRAPPERS))
        # Blocks need unique names
        return wrapper % ((next(names), html) if "%d" in wrapper else html)

    parts = []

    for output in draw(st.lists(st.sampled_from(OUTPUTS), min_size=1, max_size=3)):
        html = output

        for _ in range(draw(st.integers(0, 3))):
            html = wrap(html)

        parts.append(html)

    return "".join(parts)


@pytest.fixture
def page_settings(settings):
    # Set once for all of the examples, because each change is nested in the one before
    settings.ANGLES = {"slots_enabled": True}
    settings.STATIC_URL = "/static/"


@given(html=pages())
@hypothesis_settings(
    max_examples=300,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
def test_user_data_is_always_escaped(page_settings, html):
    context = {
        "a": PAYLOAD,
        "list": [PAYLOAD, PAYLOAD],
        "f": lambda: PAYLOAD,
        "same": lambda value: value,
        "secret": "LEAKED VALUE",
    }
    rendered = render(html, context, {k: convert_template(v) for k, v in COMPONENTS.items()})

    assert Parser(rendered).found == []
    assert "LEAKED VALUE" not in rendered
    assert "ONXSS" in rendered.upper()


def test_error_boundary_hides_the_details_in_production(settings, caplog):
    settings.DEBUG = False
    html = "<dj-error-boundary><dj-include 'secret-path.html' /></dj-error-boundary>"
    rendered = render(html)

    assert "There was an error." in rendered
    assert "secret-path" not in rendered
    assert "secret-path" in caplog.text
