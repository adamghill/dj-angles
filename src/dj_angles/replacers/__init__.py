import logging

from dj_angles.replacers.attributes import replace_conditionals, replace_loops, replace_values
from dj_angles.replacers.comments import mask_comments, unmask_comments
from dj_angles.replacers.slots import replace_slots
from dj_angles.replacers.tags import replace_tags
from dj_angles.replacers.variables import replace_variables
from dj_angles.settings import get_setting

logger = logging.getLogger(__name__)


def convert_template(html: str, *, origin=None) -> str:
    """Convert a dj-angles template string to Django template syntax.

    Args:
        html: The template HTML string to convert.
        origin: The origin of the template.

    Returns:
        The converted template HTML string.
    """

    # 0. Mask comments and verbatim content
    initial_tag_regex = get_setting("initial_tag_regex", default=r"(dj-)") or ""

    (html, comments) = mask_comments(html, initial_tag_regex=initial_tag_regex)

    # 1. Replace conditionals, e.g. `<div dj-if="condition">`
    html = replace_conditionals(html)

    # 2. Replace for-loops, e.g. `<li dj-for="i in items">`
    html = replace_loops(html)

    # 3. Replace variables, e.g. `{{ foo or bar }}`
    html = replace_variables(html)

    # 4. Replace value attributes, e.g. `<div dj-value="request.user">`
    html = replace_values(html)

    # 5. Replace slots, e.g. `<slot name="title">` and `<span slot="title">`
    html = replace_slots(html)

    # 6. Replace tags, e.g. `<dj-include />`
    html = replace_tags(html, origin=origin)

    # 7. Unmask comments and verbatim content
    return unmask_comments(html, comments, initial_tag_regex=initial_tag_regex)
