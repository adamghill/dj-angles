# Changelog

## Unreleased

## 0.29.2

- Add support for Python 3.15.

## 0.29.1

- Fix `dj-if`, `dj-for` and `dj-value` only applying to the start tag if the name of the element has a `-` or a variable in it, e.g. `<my-card dj-if="a">` or `<h{{ level }} dj-if="a">`. The content of the element was always shown.
- Fix an element with a `dj-` attribute ending at an end tag in a comment, a script or an attribute value, e.g. `<div dj-if="a"><!-- </div> --></div>`.
- Leave a `dj-` tag that is never finished, or doesn't have a name, alone, e.g. `<dj-csrf</p>` or `<dj-->`.
- Fix a `dj-` tag, or an element with a `slot` attribute, ending at a `>` inside of a Django tag, e.g. `<dj-form {% if a > 1 %}hidden{% endif %}>`, and at the wrong place for a quote on its own, e.g. `title=it's`.
- Fix the `=` being removed if there are spaces around it, e.g. `<dj-form class = 'a'>`.
- Fix parts of a `dj-` tag being removed if it has more than one Django tag or variable, e.g. `<dj-form data-a={{ a }} data-b={{ b }}>`.

## 0.29.0

- **Security:** Fix error boundaries executing template tags in an error message, or in the output of the template in `default`. Data from the database that is in either one could run any template tag, including `{% model %}`, or add a `<script>`.
- **Security:** Only show the details of an error in an error boundary if `DEBUG` is `True`. Otherwise they are logged.
- **Security:** Escape the output of `{% view %}` if the response isn't HTML, e.g. `JsonResponse`.
- **Security:** Ignore a response in `ajax-form` if its content type isn't HTML.
- Fix error boundaries raising an error for content that needs a variable, e.g. `{% call f(name) %}`.
- Fix `dj-if`, `dj-for` and `dj-value` being replaced in text, scripts and attribute values, instead of only as an attribute.
- Fix `dj-if`, `dj-for` and `dj-value` before a Django tag with a `>`, e.g. `<p dj-if="a" {% if b > 1 %}hidden{% endif %}>`.
- Add `dj-cinch` integration.
- Fix `<dj-form ajax>` leaving out `</ajax-form>`, which could remove the content after the form when it was submitted.

## 0.28.0

- **Breaking:** Remove support for Python 3.10 and for Django before 5.2.
- **Breaking:** Remove support for `django-bird` before 0.14. `get_template_loaders` no longer adds its template loader, which 0.14 removed.
- **Breaking:** Escape the output of `{% call %}` and `{% model %}` in the same way as `{{ variable }}`. Return HTML from a function with `format_html` or `mark_safe`.
- **Breaking:** Render components with slots at the same time as the rest of the page. If you use slots:
  - The component can use the context and its own `with` arguments. Variables used to be blank.
  - Only elements directly inside of the component's tag are used for its slots.
  - Content that isn't for a slot is kept instead of removed.
  - A component that doesn't exist raises `TemplateDoesNotExist`.
  - `mappers.map_angles_include` and the `slots` argument of `Tag.get_django_template_tag` are removed.
- **Breaking:** Replace what is inside of `ajax-form` for `swap='innerHTML'`. It used to replace the whole element.
- Fix dictionary arguments of `{% call %}`, `{% model %}` and `{% view %}` keeping the values from the first render, which could show one user's data to another user.
- Add slots for short component tags, e.g. `<dj-card>`, and for components inside of other components.
- Add a default slot, `<slot></slot>`, for content that isn't for a named slot.
- Fix `dj-if`, `dj-for`, `dj-angles` tags, and more than one element for the same slot, in the content for slots.
- Remove the `minestrone` dependency.
- Fix `<dj-comment>` sending its content to the browser.
- Fix `{% call %}` ignoring arguments after a dictionary or list, and variables inside of a dictionary or list keyword argument.
- Fix `{% view %}` getting extra arguments each time a template is compiled.
- Fix `no-wrap` when the template name is not in a `template` attribute, or when there is an end tag.
- Fix `shadow` when `<dj-include>` has an end tag.
- Fix `>` and `<` inside of a quoted attribute.
- Fix self-closing tags without a space, e.g. `<dj-csrf/>`.
- Fix error boundaries, or blocks inside of a block with `error-boundary`, that are nested.
- Fix end tags being left in the output, e.g. `</dj-call>`.
- Fix templates being converted inside of `{% verbatim %}` and `<dj-verbatim>`.
- Fix `ajax-form` for `GET` forms, file uploads, and forms submitted without a button.
- Fix the list of template directories growing each time a template is loaded without the cached loader.
- Fix a template with a missing `}}` taking forever to load.
- Fix `initial_tag_regex` set to `None`.
- Add a message to `InvalidEndTagError`, and raise it for an end tag without a start tag.

## 0.27.0

- Add `django-compressor` integration.
- Add `dj-value` attribute for rendering Django variables as an element's inner content.
- Small performance optimizations.

## 0.26.0

- Add `get_template_loaders` for easier `TEMPLATES` configuration in `settings.py`.
- Add `django-viewcomponent` integration.
- Add `view` template tag.
- Add support for calling models by app label, e.g. `{% model app_label.Model %}`.
- Skip over comment tags when parsing templates.

## 0.25.0

- Add error boundaries.
- Add `django-components` integration.
- Faster and more reliable replacement strategy.
- Improve examples and documentation.
- Fix bugs with slots.
- Fix bugs with attributes.

## 0.24.0

- Add support for [Django 6.0 template partials](https://docs.djangoproject.com/en/6.0/releases/6.0/#template-partials).

## 0.23.0

- Add support for [inline template partials](https://github.com/carltongibson/django-template-partials#outputting-inline).
- Add support for [using named template partials](https://github.com/carltongibson/django-template-partials#fragment-re-use).

## 0.22.0

- Add integration with [`django-template-partials`](https://github.com/carltongibson/django-template-partials).
- Add support for [inline or expressions](inline-expressions.md).
- Add support for [inline if expressions](inline-expressions.md).

## 0.21.0

- Add `no-wrap` attribute to [components](components.md).
- Add `class` attribute to [components](components.md).

## 0.20.0

- Fix `django-bird` integration when using the default mapper. [#16](https://github.com/adamghill/dj-angles/pull/16) from [benbacardi](https://github.com/benbacardi).

## 0.19.0

- Fix `delay` in `ajax-form`.
- Add `template` template tag.
- Return a stringified result from `call` template tag.

### Breaking changes

- Remove automatically casting strings to `UUID`, `datetime`, `date`, or `time`. That can be done manually in the function if needed and it's a little too magical.

## 0.18.0

- Add `ajax-form` custom element.
- Add `form` tag element.
- Add `RequestMethodMiddleware` and `RequestAJAXMiddleware`.

## 0.17.0

- Add `dateformat` filter.

## 0.16.0

- Add `dj-call` and `dj-model` tags.

## 0.15.0

- Add `call` and `model` template tags.

## 0.14.1

- Support conditional attributes on `dj` tags, e.g. `dj-include`.

## 0.14.0

- Add support for `dj-if`, `dj-elif`, `dj-else` attributes.
- Add `initial_attribute_regex` setting.

## 0.13.1

- Better handling of spaces and tabs in template tag arguments.

## 0.13.0

- Handle newlines in template tag arguments.

## 0.12.0

- Self-closing `dj-block` tag; `<dj-block name='content' />` would translate to `{% block content %}{% endblock content %}`.
- Handle template includes that begin with an underscore; `<dj-partial />` would translate to, in order, either `partial.html` or `_partial.html` depending on which template file was found.

## 0.11.0

- Use the start tag's `name` for `dj-block` end tag if possible.

## 0.10.0

- Add `default_mapper` based on [#7](https://github.com/adamghill/dj-angles/pull/7) from [nanuxbe](https://github.com/nanuxbe).

## 0.9.0

- Add (beta) named slots implementation. Enable with `ANGLES={"enable_slots": True}` in settings.
- Fix: End wrapping tag was sometimes incorrect for some includes.

## 0.8.1

- Create tag mappers once and cache it.

## 0.8.0

- Add integration with [`django-bird`](https://django-bird.readthedocs.io/).

**Breaking changes**

- Dropped support for Python 3.8.

## 0.7.0

- Add support for the following attributes and tags for better HTML lintability:
    - `template` attribute for `include`
    - `name` attribute for `block`
    - `parent` attribute for `extends`
    - `href` attribute for `css`
    - `src` attribute for `image`

## 0.6.1

- Remove `uv.lock` from build.

## 0.6.0

- Raise more explicit exceptions in some edge cases.
- Re-write all documentation and add missing docstrings.

## 0.5.0

- Add `dj-image` and `dj-css` which automatically uses the static template tag.

## 0.4.0

- Raise `InvalidEndTag` if a tag is not closed properly.
- Fix: lots of edge-cases.

**Breaking changes**

- Pass `Tag` object to mapper functions instead of arguments to better encapsulate functionality.

## 0.3.0

- Wrap all includes in a custom element for easier debugging and targeted CSS styling.
- Support ":" to append additional identifier to the custom wrapping element.
- Fix: support "shadow" being in the template name.

## 0.2.0

- Add `initial_tag_regex` setting.
- Add `lower_case_tag` setting.
- Add `mappers` setting.

**Breaking changes**

- Removed default support for starting tags with a `$`, however the same functionality can be configured in settings.

## 0.1.1

- Fix `csrf-input`.

## 0.1.0

- Initial release.
