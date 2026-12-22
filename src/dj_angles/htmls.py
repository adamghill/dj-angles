import html

# These find where a tag starts and ends in a whole template. Use `yield_tokens` to split what is inside
# of a tag, e.g. its attributes, once it has been found.
#
# They don't use `QuoteTracker`, which `yield_tokens` is based on, because it handles a quote that is
# never closed differently. For `<p title=it's>` it would be inside of quotes until the next `'` in the
# template, and miss the `>`. `TAG_CONTENT_REGEX` is also a part of larger regexes.

# The inside of an HTML tag up to, but not including, the `>` that ends it. A `>` in a quoted
# attribute value doesn't end the tag. A quote that is never closed is treated like any other character.
TAG_CONTENT_REGEX = r"""(?:[^>"']|"[^"]*"|'[^']*'|"(?![^"]*")|'(?![^']*'))"""

# A tag from its `<` up to a position inside of it. It doesn't match if the tag has already ended, or if
# the position is inside of a quoted attribute value.
OPEN_TAG_REGEX = r"""<(?:[^>"']|"[^"]*"|'[^']*')*"""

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
