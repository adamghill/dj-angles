import html

# A Django tag or variable. Django doesn't allow a newline inside of them.
# Matches the same as `{%.*?%}|{{.*?}}`, but is a lot faster for one that is never closed.
DJANGO_REGEX = (
    r"\{%[^\n%]*+(?:%(?!\})[^\n%]*+)*+%\}"
    r"|\{\{[^\n}]*+(?:\}(?!\})[^\n}]*+)*+\}\}"
)

# List of void elements from: https://www.thoughtco.com/html-singleton-tags-3468620
VOID_ELEMENTS = {
    "area",
    "base",
    "br",
    "col",
    "command",
    "embed",
    "hr",
    "img",
    "input",
    "keygen",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}


def escape_template_text(value: object) -> str:
    """Escape text that is put between HTML tags in the source of a template.

    Braces are escaped as well, because Django would execute a `{{ variable }}` or `{% tag %}`.
    """

    text = html.escape(str(value), quote=False)

    return text.replace("{", "&#123;").replace("}", "&#125;")
