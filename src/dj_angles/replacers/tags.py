import logging
import re
from collections import deque

from django.template import Context, Origin, Template, TemplateDoesNotExist, TemplateSyntaxError

from dj_angles.caseconverter import kebabify
from dj_angles.exceptions import InvalidEndTagError
from dj_angles.mappers.mapper import get_tag_map
from dj_angles.replacers.objects import AtomicEdit, apply_edits
from dj_angles.settings import get_setting, get_tag_regex
from dj_angles.strings import replace_newlines
from dj_angles.tags import Tag

logger = logging.getLogger(__name__)


def _validate_template(html: str, origin: Origin | None = None) -> None:
    """Validate template syntax by parsing and rendering with empty context."""
    # Parse the inner HTML and create a template to check for syntax errors
    inner_html_template = Template(html, origin=origin)

    # It would be nice to pass in the template context here, but cannot
    # find access to it with this process, so it is empty
    try:
        inner_html_template.render(context=Context())
    except (TemplateDoesNotExist, TemplateSyntaxError):
        raise
    except Exception:
        # Not a mistake in the template. It probably needs a variable, which it has when the page is
        # rendered. If not, the error is raised then.
        logger.debug("Could not check the content of an error boundary", exc_info=True)


def _find_closing_tag(
    html: str, tag_regex: re.Pattern, tag_name: str, position: int
) -> re.Match | None:
    """Find the end tag for a start tag, skipping over nested tags with the same name.

    Args:
        html: Template HTML.
        tag_regex: The compiled regex for tags.
        tag_name: The name of the start tag.
        position: The position just after the start tag.
    """

    def normalize(name: str) -> str:
        return kebabify(name.removesuffix("!"), strip_punctuation=False).lower()

    tag_name = normalize(tag_name)
    depth = 1

    for match in tag_regex.finditer(html, position):
        if normalize(match.group("tag_name")) != tag_name:
            continue

        if match.group(0).startswith("</"):
            depth -= 1
        elif not match.group(0).endswith("/>"):
            depth += 1

        if depth == 0:
            return match

    return None


def replace_tags(
    html: str, *, origin: Origin | None = None, raise_for_missing_start_tag: bool = True
) -> str:
    """Get a list of tag replacements based on the template HTML.

    Args:
        html: Template HTML.
        origin: The origin of the template.
        raise_for_missing_start_tag: Whether or not to raise an error if an invalid tag is discovered.

    Returns:
        The converted template HTML.
    """

    edits: list[AtomicEdit] = []
    tag_regex = get_tag_regex()
    tag_queue: deque = deque()
    tag_map = get_tag_map()

    slots_enabled = get_setting("slots_enabled", default=False)

    matches_to_skip = 0

    for match in re.finditer(tag_regex, html):
        if matches_to_skip > 0:
            matches_to_skip -= 1
            continue

        tag_html = html[match.start() : match.end()].strip()
        tag_name = match.group("tag_name").strip()

        template_tag_args = match.group("template_tag_args").strip()
        template_tag_args = replace_newlines(template_tag_args, " ")

        if not tag_map.is_mapped(tag_name):
            continue

        tag = Tag(
            tag_map=tag_map,
            html=tag_html,
            tag_name=tag_name,
            template_tag_args=template_tag_args,
            tag_queue=tag_queue,
        )

        if raise_for_missing_start_tag:
            if tag.is_end:
                last_tag: Tag | None = tag_queue.pop() if tag_queue else None

                if last_tag is None or last_tag.tag_name != tag.tag_name:
                    raise InvalidEndTagError(tag=tag, last_tag=last_tag, origin=origin)
            elif not tag.is_self_closing:
                tag_queue.append(tag)

        closing_match = None

        has_content = tag.is_error_boundary or (slots_enabled and tag.is_include)

        if has_content and not tag.is_self_closing and not tag.is_end:
            closing_match = _find_closing_tag(html, tag_regex, tag.tag_name, match.end())

        if closing_match and (inner_html := html[match.end() : closing_match.start()].strip()):
            if tag.is_error_boundary:
                if get_setting(key_path="error_boundaries", setting_name="enabled", default=True):
                    # The inner tags are replaced here instead of by this loop
                    matches_to_skip = len(
                        tag_regex.findall(html, match.end(), closing_match.start())
                    )

                    try:
                        content = replace_tags(
                            inner_html,
                            origin=origin,
                            raise_for_missing_start_tag=raise_for_missing_start_tag,
                        )
                        _validate_template(content, origin=origin)
                    except (TemplateDoesNotExist, TemplateSyntaxError) as e:
                        content = tag.get_error_html(e)

                    # Keep the whitespace around the content
                    inner_start = html.index(inner_html, match.end())
                    edits.append(
                        AtomicEdit(
                            position=inner_start,
                            content=content,
                            is_insert=False,
                            end_position=inner_start + len(inner_html),
                        )
                    )
            elif raise_for_missing_start_tag:
                # The end tag uses this from its start tag
                tag.has_slot_content = True

        try:
            django_template_tag = tag.get_django_template_tag()
        except (TemplateDoesNotExist, TemplateSyntaxError) as e:
            if tag.is_error_boundary:
                django_template_tag = tag.get_error_html(e)
            else:
                raise e

        edits.append(
            AtomicEdit(
                position=match.start(),
                content=django_template_tag,
                is_insert=False,
                end_position=match.end(),
            )
        )

    return apply_edits(html, edits)
