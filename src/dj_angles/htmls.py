import html

# These find where a tag starts and ends in a whole template. Use `yield_tokens` to split what is inside
# of a tag, e.g. its attributes, once it has been found.
#
# They don't use `QuoteTracker`, which `yield_tokens` is based on, because it handles a quote that is
# never closed differently. For `<p title=it's>` it would be inside of quotes until the next `'` in the
# template, and miss the `>`. These regexes are also a part of larger ones.

# A Django tag or variable. Django doesn't allow a newline inside of them.
DJANGO_REGEX = r"""\{%[^\n]*?%\}|\{\{[^\n]*?\}\}"""

_DOUBLE_QUOTED_REGEX = rf""""(?:{DJANGO_REGEX}|[^"])*+\""""
_SINGLE_QUOTED_REGEX = rf"""'(?:{DJANGO_REGEX}|[^'])*+'"""

_BALANCED_REGEX = (
    rf"{DJANGO_REGEX}"
    rf"|=\s*+(?:{_DOUBLE_QUOTED_REGEX}|{_SINGLE_QUOTED_REGEX}|(?![\"']))"
    rf"|(?<=\s)(?:{_DOUBLE_QUOTED_REGEX}|{_SINGLE_QUOTED_REGEX})"
)

# The inside of an HTML tag that can also contain Django tags, up to the `>` that ends it. A `>` in a
# Django tag, e.g. `{% if a > b %}`, or in a quoted value doesn't end the tag. A quote starts a value
# after a `=` or a space, so it doesn't in `title=it's`. After a `=` it has to be closed.
#
# The `*+` never tries another way to match the same text, which would take exponentially long.
TAG_WITH_DJANGO_CONTENT_REGEX = rf"(?:{_BALANCED_REGEX}|[^>=])*+"

# The same, but without the `/` of a self-closing tag. A quote after a `=` that is never closed in the
# rest of the template is treated like any other character, so that the tag is still found.
TAG_CONTENT_REGEX = (
    rf"(?:{_BALANCED_REGEX}|=(?=\s*+(?:\"(?![^\"]*\")|'(?![^']*')))|[^>=/]|/(?!>))*+"
)

# A tag from its `<` up to a position inside of it. It doesn't match if the tag has already ended, if
# the position is inside of a quoted attribute value, or for a comment.
OPEN_TAG_REGEX = rf"<(?![\s!=])(?:{_BALANCED_REGEX}|[^>=\"'])*+"

# The same, but a quote can be on its own, e.g. `title=it's` or `class="a""`.
OPEN_TAG_WITH_STRAY_QUOTE_REGEX = rf"<(?![\s!=]){TAG_WITH_DJANGO_CONTENT_REGEX}"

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
