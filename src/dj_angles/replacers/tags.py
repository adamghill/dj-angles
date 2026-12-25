import logging
import re
from collections import deque

from django.template import Context, Origin, Template, TemplateDoesNotExist, TemplateSyntaxError

from dj_angles.caseconverter import kebabify
from dj_angles.exceptions import InvalidEndTagError
from dj_angles.html_tags import HtmlTag, find_end_index, get_html_tags
from dj_angles.mappers.mapper import get_tag_map
from dj_angles.replacers.objects import AtomicEdit, apply_edits
from dj_angles.settings import get_setting, get_tag_prefix_pattern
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


def _get_angles_tags(html: str) -> list[tuple[HtmlTag, str]]:
    """Get the tags that start with the prefix, e.g. `dj-`, and their names without it.

    A tag inside of another one, e.g. in an attribute value, is a part of the outer one.
    """

    prefix = get_tag_prefix_pattern()
    tags = []
    end = 0

    if not re.search(rf"</?(?:{prefix.pattern})", html, flags=prefix.flags):
        # Most of the time there is nothing to replace in plain HTML
        return tags

    for html_tag in get_html_tags(html):
        if html_tag.start < end:
            continue

        name = html_tag.get_name_after(prefix)

        # `<dj-->` doesn't have a name, because the `-` is removed from it
        if name and _normalize_name(name):
            tags.append((html_tag, name))
            end = html_tag.end

    return tags


def _normalize_name(name: str) -> str:
    return kebabify(name.removesuffix("!"), strip_punctuation=False).lower()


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
    angles_tags = _get_angles_tags(html)
    html_tags = [html_tag for html_tag, _ in angles_tags]
    tag_queue: deque = deque()
    tag_map = get_tag_map()

    slots_enabled = get_setting("slots_enabled", default=False)

    skip_until = 0

    for index, (html_tag, tag_name) in enumerate(angles_tags):
        if index < skip_until:
            continue

        if not tag_map.is_mapped(tag_name):
            continue

        tag = Tag(
            tag_map=tag_map,
            html=html_tag.source,
            tag_name=tag_name,
            template_tag_args=replace_newlines(html_tag.attributes.strip(), " "),
            tag_queue=tag_queue,
        )

        if raise_for_missing_start_tag:
            if tag.is_end:
                last_tag: Tag | None = tag_queue.pop() if tag_queue else None

                if last_tag is None or last_tag.tag_name != tag.tag_name:
                    raise InvalidEndTagError(tag=tag, last_tag=last_tag, origin=origin)
            elif not tag.is_self_closing:
                tag_queue.append(tag)

        end_index = None

        has_content = tag.is_error_boundary or (slots_enabled and tag.is_include)

        if has_content and not tag.is_self_closing and not tag.is_end:
            end_index = find_end_index(html_tags, index, normalize=_normalize_name)

        if end_index is not None and (
            inner_html := html[html_tag.end : html_tags[end_index].start].strip()
        ):
            if tag.is_error_boundary:
                if get_setting(key_path="error_boundaries", setting_name="enabled", default=True):
                    # The inner tags are replaced here instead of by this loop
                    skip_until = end_index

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
                    inner_start = html.index(inner_html, html_tag.end)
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
                position=html_tag.start,
                content=django_template_tag,
                is_insert=False,
                end_position=html_tag.end,
            )
        )

    return apply_edits(html, edits)
