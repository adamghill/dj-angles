import re
from collections.abc import Generator

from dj_angles.htmls import DJANGO_REGEX
from dj_angles.quote_utils import QuoteTracker

_DJANGO_PATTERN = re.compile(DJANGO_REGEX)


def yield_tokens(
    s: str,
    breaking_character: str,
    *,
    handle_quotes: bool = True,
    handle_parenthesis: bool = False,
    handle_django: bool = False,
) -> Generator[str, None, None]:
    """Yields tokens from `s` by reading the string from left to right until a `breaking_character`,
    then continuing to read the `s` until the next `breaking_character`, ad infinitum.

    Args:
        param s: The string to parse.
        param breaking_character: The character that signifies the end of the token.
        param handle_quotes: Whether to ignore the breaking_character when inside single or double quotes.
        param handle_parenthesis: Whether to ignore the breaking_character when inside parenthesis.
        param handle_django: Whether to ignore the breaking_character, and quotes, when inside of `{% %}` or `{{ }}`.

    Returns:
        A generator of tokens.
    """

    if breaking_character not in s:
        if s:
            yield s

        return

    quote_tracker = QuoteTracker()
    parenthesis_count = 0
    token = ""
    django_end = 0

    for i, c in enumerate(s):
        if handle_django and i >= django_end and c == "{" and (m := _DJANGO_PATTERN.match(s, i)):
            django_end = m.end()

        if i < django_end:
            token += c
            continue

        if handle_quotes and QuoteTracker.is_quote_char(c):
            quote_tracker.update(c)
        elif c == "(" and handle_parenthesis:
            parenthesis_count += 1
        elif c == ")" and handle_parenthesis:
            parenthesis_count -= 1

        if c == breaking_character and not quote_tracker.inside_quotes and parenthesis_count == 0:
            yield token
            token = ""
        else:
            # Note: benchmarked list-accumulator + "".join() as an alternative;
            # list.append() overhead outweighs the benefit for the short strings
            # typical of tag attributes, making this concat marginally faster.
            token += c

    if token:
        yield token
