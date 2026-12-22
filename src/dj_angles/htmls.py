# The inside of an HTML tag up to, but not including, the `>` that ends it. A `>` in a quoted
# attribute value doesn't end the tag. A quote that is never closed is treated like any other character.
TAG_CONTENT_REGEX = r"""(?:[^>"']|"[^"]*"|'[^']*'|"(?![^"]*")|'(?![^']*'))"""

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
