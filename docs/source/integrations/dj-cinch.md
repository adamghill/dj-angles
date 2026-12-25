# dj-cinch

> Combines the CSS and JavaScript in a Django template into files that browsers can cache forever.

- 📦 [https://pypi.org/project/dj-cinch/](https://pypi.org/project/dj-cinch/)
- 🛠️ [https://github.com/adamghill/dj-cinch](https://github.com/adamghill/dj-cinch)

## Installation

Install `dj-cinch` and configure it per its documentation. `dj-angles` will automatically detect its presence and enable the `<dj-compress>` tag.

```python
# settings.py

INSTALLED_APPS = [
    ...
    "dj_cinch",
    ...
]

STATICFILES_FINDERS = [
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
    "dj_cinch.finders.CompressorFinder",
]

STATIC_ROOT = BASE_DIR / "staticfiles"

TEMPLATES = [
    {
        ...
        "OPTIONS": {
            ...
            "builtins": [
                "dj_cinch.templatetags.compress",  # optional for `dj-cinch`
            ],
        },
    },
]
```

```{note}
Include `{% load compress %}` in your template if `"dj_cinch.templatetags.compress"` is not added to template built-ins.
```

```{note}
`dj-cinch` does not combine anything while `DEBUG` is `True`. Add `DJ_CINCH = {"ENABLED": True}` to `settings.py` to try it in development.
```

## Example

`dj-cinch` is a fork of [`django-compressor`](django-compressor.md) and has the same template tag, so `<dj-compress>` works in the same way for both.

### CSS

```html
<!-- Input -->
<dj-compress css>
    <link rel="stylesheet" href="{% static 'css/base.css' %}">
    <style>
        .alert { color: red; }
    </style>
</dj-compress>

<!-- Transformed to -->
{% compress css %}
    <link rel="stylesheet" href="{% static 'css/base.css' %}">
    <style>
        .alert { color: red; }
    </style>
{% endcompress %}
```

### JavaScript

```html
<!-- Input -->
<dj-compress js>
    <script src="{% static 'js/app.js' %}"></script>
</dj-compress>

<!-- Transformed to -->
{% compress js %}
    <script src="{% static 'js/app.js' %}"></script>
{% endcompress %}
```

### Modes

Use `inline` to put the result in the page, or `preload` to output a preload link. The default is `file`.

```html
<!-- Input -->
<dj-compress css inline>
    <link rel="stylesheet" href="{% static 'css/critical.css' %}">
</dj-compress>

<!-- Transformed to -->
{% compress css inline %}
    <link rel="stylesheet" href="{% static 'css/critical.css' %}">
{% endcompress %}
```

### Named Blocks

Use the `name` attribute, after a mode, to specify a block name:

```html
<!-- Input -->
<dj-compress css file name="site">
    <link rel="stylesheet" href="{% static 'css/main.css' %}">
</dj-compress>

<!-- Transformed to -->
{% compress css file site %}
    <link rel="stylesheet" href="{% static 'css/main.css' %}">
{% endcompress %}
```
