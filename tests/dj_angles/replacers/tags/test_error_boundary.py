from types import SimpleNamespace
from unittest.mock import patch

import pytest
from django.template import Context, Engine, Origin, TemplateDoesNotExist, TemplateSyntaxError

from dj_angles.replacers.tags import replace_tags as replace_django_template_tags


@pytest.fixture(autouse=True)
def debug(settings):
    # The details of an error are only shown in debug mode
    settings.DEBUG = True


def _get_template_syntax_error_exception(
    name: str = "name", during: str = "during", message: str = "Fake exception"
) -> Exception:
    exception = TemplateSyntaxError()
    exception.template_debug = {"name": name, "during": during, "message": message}

    return exception


def _get_template_does_not_exist_exception(
    name: str = "index.html",
    during: str = "during",
    message: str = "missing.html",
    tried: list[str] | None = None,
) -> Exception:
    exception = TemplateDoesNotExist(msg="")
    exception.template_debug = {"name": name, "during": during, "message": message}

    if tried is None:
        tried = []

    exception.tried = tried

    return exception


class TestErrorBoundary:
    @patch("dj_angles.replacers.tags._validate_template")
    def test_missing(self, validate_template, settings):
        validate_template.side_effect = _get_template_does_not_exist_exception()

        settings.ANGLES = {"error_boundaries": {"enabled": True}}

        expected = """
<dj-error-boundary>
    <div><template shadowrootmode="open"><div style='border: 1px red solid; padding: 0 24px 0 24px;' class=''><h2>
  index.html
</h2>
<p>
  <em>Could not find the template: 'missing.html'.</em>
</p>
<p>
  <pre><code>{% verbatim %}during{% endverbatim %}</code></pre>
</p>
</div></template></div>
</dj-error-boundary>
    """

        template = """
<dj-error-boundary>
    <dj-include src="missing.html" />
</dj-error-boundary>
    """

        actual = replace_django_template_tags(template)

        assert actual == expected

    @patch("dj_angles.replacers.tags._validate_template")
    def test_missing_multiple(self, validate_template, settings):
        validate_template.side_effect = _get_template_does_not_exist_exception(
            name="missing1.html", message="missing1.html"
        )

        settings.ANGLES = {"error_boundaries": {"enabled": True}}
        settings.DEBUG = True
        expected = """
<dj-error-boundary>
    <div><template shadowrootmode="open"><div style='border: 1px red solid; padding: 0 24px 0 24px;' class=''><h2>
  missing1.html
</h2>
<p>
  <em>Could not find the template: 'missing1.html'.</em>
</p>
<p>
  <pre><code>{% verbatim %}during{% endverbatim %}</code></pre>
</p>
</div></template></div>
</dj-error-boundary>
    """

        template = """
<dj-error-boundary>
    <dj-include src="missing1.html" />
    <dj-include src="missing2.html" />
</dj-error-boundary>
    """

        actual = replace_django_template_tags(template)

        assert actual == expected

    @patch("dj_angles.replacers.tags._validate_template")
    def test_missing_multiple_same(self, validate_template, settings):
        validate_template.side_effect = _get_template_does_not_exist_exception(
            name="missing.html", message="missing.html"
        )

        settings.ANGLES = {"error_boundaries": {"enabled": True}}
        settings.DEBUG = True
        expected = """
<dj-error-boundary>
    <div><template shadowrootmode="open"><div style='border: 1px red solid; padding: 0 24px 0 24px;' class=''><h2>
  missing.html
</h2>
<p>
  <em>Could not find the template: 'missing.html'.</em>
</p>
<p>
  <pre><code>{% verbatim %}during{% endverbatim %}</code></pre>
</p>
</div></template></div>
</dj-error-boundary>
    """

        template = """
<dj-error-boundary>
    <dj-include src="missing.html" />
    <dj-include src="missing.html" />
</dj-error-boundary>
    """

        actual = replace_django_template_tags(template)

        assert actual == expected

    def test_invalid(self, settings):
        settings.ANGLES = {"error_boundaries": {"enabled": True}}

        template = """
<dj-error-boundary>
    <dj-include src="invalid_variable.html" />
</dj-error-boundary>
        """

        actual = replace_django_template_tags(template)

        assert "Could not parse the remainder: ' variable' from 'invalid variable'" in actual


class TestBlockBoundary:
    def test_invalid(self, settings):
        settings.ANGLES = {"error_boundaries": {"enabled": True}}

        template = """
<dj-block name='content' error-boundary>
    <dj-include src="invalid_variable.html" />
</dj-block>
    """

        actual = replace_django_template_tags(template)

        assert "Could not parse the remainder: ' variable' from 'invalid variable'" in actual


def test_invalid_no_boundary():
    template = """
<dj-block name='content'>
    <dj-include src="invalid_variable.html" />
</dj-block>
    """

    with pytest.raises(TemplateSyntaxError):
        replace_django_template_tags(template)


def test_two_error_boundaries(settings):
    settings.DEBUG = False
    settings.ANGLES = {"error_boundaries": {"enabled": True}}

    expected = """
{% block content %}
  <dj-error-boundary>
    <div><template shadowrootmode="open"><div style='border: 1px red solid; padding: 0 24px 0 24px;' class=''><em>There was an error.</em></div></template></div>
  </dj-error-boundary>
{% endblock content %}
"""

    template = """
<dj-block name='content' error-boundary>
  <dj-error-boundary>
    <dj-include src="invalid.html" />
  </dj-error-boundary>
</dj-block>
"""

    origin = Origin("test.html")
    actual = replace_django_template_tags(template, origin=origin)

    assert actual == expected


@pytest.mark.parametrize(
    "tag",
    [
        "{% call f(name) %}",
        "{% call f(name=name) %}",
        "{% call f(user.name) %}",
        "{% widthratio number total 100 %}",
    ],
)
def test_content_that_needs_the_context(tag):
    engine = Engine(builtins=["dj_angles.templatetags.dj_angles"])
    html = replace_django_template_tags(f"<dj-error-boundary>{tag}</dj-error-boundary>")
    context = {
        "f": lambda name: name,
        "name": "alice",
        "user": SimpleNamespace(name="alice"),
        "number": 1,
        "total": 2,
    }

    assert engine.from_string(html).render(Context(context)) in (
        "<dj-error-boundary>alice</dj-error-boundary>",
        "<dj-error-boundary>50</dj-error-boundary>",
    )


def test_content_that_fails_without_the_context():
    # Whether this works can only be known when the page is rendered
    template = "<dj-error-boundary>{% regroup a by b as c %}{% call f(a) %}</dj-error-boundary>"

    assert replace_django_template_tags(template) == template
