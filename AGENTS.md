# AGENTS.md

`dj-angles` adds HTML-like tags and attributes to Django templates. A template loader converts
`<dj-include 'a.html' />` or `<p dj-if="a">` to regular Django template syntax before Django parses
it. It also has template tags (`call`, `model`, `view`, `template`) that work without the loader.

## Conventions

Follows [django-lib-conventions](https://github.com/adamghill/django-lib-conventions)
(`../django-lib-conventions/docs/conventions.md`), and not dj-bebop's layer for drop-in libraries.
Decisions are in `docs/adr/`.
What's different here:

- Speed is not a goal. `just bench` is there to compare changes, and nothing checks the result. A
  regex must still not hang on a tag that is never closed.
- Tests mirror the package in `tests/dj_angles/` instead of `tests/unit/`.
- `ajax-form.js` is tested with node's own test runner in `tests/js/`, without dependencies.
- `test_properties.py` checks rules for every template with Hypothesis. When it finds a bug, add the
  template it prints as a regular test too.
- The libraries that `dj-angles` integrates with are in the `dev` group, because the tests use them.

```bash
just sync        # .venv and the git hooks
just check       # lint, type-check and test: run before you commit
just matrix      # every supported Python and Django
just docs-build  # the documentation site; a warning is an error
just serve       # the example project
```

## How it works

`convert_template` in `replacers/__init__.py` runs these steps in order, each on the result of the
one before:

1. `replacers/comments.py` swaps comments and verbatim content for placeholders, and puts them back
   at the end.
2. `replacers/attributes/` handles `dj-if`, `dj-for` and `dj-value`.
3. `replacers/variables.py` handles `{{ a or b }}` and `{{ a if b else c }}`.
4. `replacers/slots.py` puts template tags around `<slot>` and the content for slots.
5. `replacers/tags.py` finds each tag, and calls the mapper for its name from `mappers/mapper.py`.

`html_tags.py` finds the tags for steps 2, 4 and 5. It isn't an HTML parser, because a template isn't HTML
until Django renders it (`docs/adr/0001-shared-tokenizer.md`).

Steps collect `AtomicEdit`s with positions in the original string and apply them together.

Slots are rendered by `templatetags/dj_angles_slots.py`, which the loader adds to the template
engine. The content is rendered first, in the context of the page. The component is rendered next,
and each `<slot>` finds its content in Django's render context.

## Rules

- **Never change parsed arguments while rendering.** Django renders one parsed template for many
  requests, so a changed argument shows one user's data to another.
- **Never render a template while converting one.** There is no context yet. Error boundaries do it
  to find errors, and throw the result away.
- **Escape what a template tag outputs** in the same way as `{{ variable }}`.
- **Never put data in the source of a template** while converting it: `{{` and `{%` in it get executed,
  and HTML escaping doesn't prevent that. Use `escape_template_text`.
- **A tag that isn't understood is an error or is left alone.** Never output half of it.
- An empty string from a mapper removes the tag.
- To find a tag, or the end tag for one, use `get_html_tags` and `find_end_index`, and never a new regex:
  a quoted attribute and `{% if a > b %}` can contain `>`, and `</div>` can be in a comment or a script.
- A `dj-` attribute that isn't inside of a tag is text. Never replace it.

## Django internals

Check these for each new release:

- `django.template.base.render_value_in_context`
- `django.template.loaders.app_directories.Loader`: `get_dirs`, `get_contents` and `engine.dirs`
- `django.template.loader_tags`: `do_include`, `construct_relative_path`, and `IncludeNode`'s
  attributes and `render`, which `SlotsIncludeNode` copies
- `Template._render`, `RenderContext.push_state` and `Engine.template_builtins`
- `template_debug` and `tried` on template exceptions, used by error boundaries
