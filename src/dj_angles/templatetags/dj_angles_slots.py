"""Template tags that the template loader creates for slots. They aren't meant to be written by hand.

`dj_angles.template_loader.Loader` adds them to the template engine, so `dj_angles` doesn't need to
be in `INSTALLED_APPS`.
"""

from django import template
from django.template.base import Node
from django.template.loader_tags import IncludeNode, construct_relative_path, do_include
from django.utils.safestring import SafeString, mark_safe

register = template.Library()

DEFAULT_SLOT_NAME = ""

# Keys in Django's render context. Each template that is rendered starts with an empty one, so a
# component's slots never reach a template that the component includes.
FILLS_KEY = "dj_angles_fills"
SLOTS_KEY = "dj_angles_slots"


class Slots:
    """The content for the slots of one component."""

    def __init__(self):
        self.contents: dict[str, list[str]] = {}
        self.rendered_names: set[str] = set()

    def add(self, name: str, content: str) -> None:
        self.contents.setdefault(name, []).append(content)

    def get(self, name: str) -> SafeString | None:
        """Get the content for a slot, or `None` if there isn't any."""

        self.rendered_names.add(name)

        if name not in self.contents:
            return None

        return mark_safe("".join(self.contents[name]))  # noqa: S308 - already rendered by Django


class SlotNode(Node):
    """A `<slot>` in a component. Renders what was passed in, or its own content."""

    def __init__(self, name, nodelist):
        self.name = name
        self.nodelist = nodelist

    def render(self, context):
        slots = context.render_context.get(SLOTS_KEY)

        if slots is not None and (content := slots.get(self.name)) is not None:
            return content

        return self.nodelist.render(context)


class FillNode(Node):
    """An element with a `slot` attribute inside of a component's tag."""

    def __init__(self, name, nodelist):
        self.name = name
        self.nodelist = nodelist

    def render(self, context):
        content = self.nodelist.render(context)
        fills = context.render_context.get(FILLS_KEY)

        if fills is None:
            return content

        fills.add(self.name, content)

        return ""


class SlotsIncludeNode(IncludeNode):
    """An `{% include %}` with content for slots.

    The content is rendered first, with the context of the template it is written in. Then the
    component is rendered in the same way as `IncludeNode.render`.
    """

    def __init__(self, nodelist, include_node):
        super().__init__(
            include_node.template,
            extra_context=include_node.extra_context,
            isolated_context=include_node.isolated_context,
        )
        self.nodelist = nodelist

    def render(self, context):
        slots = self.render_fills(context)
        component = self.get_component(context)
        values = {name: value.resolve(context) for name, value in self.extra_context.items()}

        if self.isolated_context:
            html = self.render_component(component, context.new(values), slots)
        else:
            with context.push(**values):
                html = self.render_component(component, context, slots)

        content = slots.contents.get(DEFAULT_SLOT_NAME)

        if content and not self.has_default_slot(component, slots):
            # There isn't a place for this content, so put it after the component instead of losing it
            html += mark_safe("".join(content))  # noqa: S308 - already rendered by Django

        return html

    def render_fills(self, context) -> Slots:
        slots = Slots()
        render_context = context.render_context
        outer_fills = render_context.get(FILLS_KEY)
        render_context[FILLS_KEY] = slots

        try:
            content = self.nodelist.render(context)
        finally:
            render_context[FILLS_KEY] = outer_fills

        # What is left over isn't for a named slot
        if content.strip():
            slots.add(DEFAULT_SLOT_NAME, content.strip())

        return slots

    def get_component(self, context):
        component = self.template.resolve(context)

        if callable(getattr(component, "render", None)):
            # Use the `base.Template` of a `backends.django.Template`
            return getattr(component, "template", component)

        if isinstance(component, str):
            origin = self.origin  # ty: ignore[unresolved-attribute] - set by Django's parser
            names = (construct_relative_path(origin.template_name, component),)
        else:
            names = tuple(component or ())

        cache = context.render_context.dicts[0].setdefault(self, {})

        if names not in cache:
            cache[names] = context.template.engine.select_template(names)

        return cache[names]

    def render_component(self, component, context, slots: Slots) -> SafeString:
        with context.render_context.push_state(component):
            context.render_context[SLOTS_KEY] = slots

            return component._render(context)

    def has_default_slot(self, component, slots: Slots) -> bool:
        # The slot might be inside of an `{% if %}` that is false, or in a template that is extended
        return DEFAULT_SLOT_NAME in slots.rendered_names or any(
            node.name == DEFAULT_SLOT_NAME
            for node in component.nodelist.get_nodes_by_type(SlotNode)
        )


def _parse(parser, token):
    """Get the slot name and the nodes until the end tag."""

    tag_name, name = token.split_contents()
    nodelist = parser.parse((f"end{tag_name}",))
    parser.delete_first_token()

    return name[1:-1], nodelist


@register.tag("dj_angles_slot")
def do_slot(parser, token):
    return SlotNode(*_parse(parser, token))


@register.tag("dj_angles_fill")
def do_fill(parser, token):
    return FillNode(*_parse(parser, token))


@register.tag("dj_angles_include")
def do_slots_include(parser, token):
    include_node = do_include(parser, token)
    nodelist = parser.parse(("enddj_angles_include",))
    parser.delete_first_token()

    return SlotsIncludeNode(nodelist, include_node)
