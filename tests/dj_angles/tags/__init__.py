from dj_angles.html_tags import get_html_tags
from dj_angles.mappers.mapper import get_tag_map
from dj_angles.settings import get_tag_prefix_pattern
from dj_angles.tags import Tag


def create_tag(html):
    html_tag = get_html_tags(html)[0]
    tag_map = get_tag_map()

    return Tag(
        tag_map,
        html=html_tag.source,
        tag_name=html_tag.get_name_after(get_tag_prefix_pattern()),
        template_tag_args=html_tag.attributes.strip(),
    )
