# 0001. Find tags once with a shared tokenizer, in Python

Status: Proposed · 2026-12-25 · not started. Follows
[#34](https://github.com/adamghill/dj-angles/pull/34), which should be merged first.

## Context

Every step of `convert_template` finds tags in its own way, so they disagree about what a tag is:

| Step | How it finds a tag | `>` in `{% if a > b %}` | In a `<script>` or HTML comment |
|---|---|---|---|
| `dj-if`, `dj-for`, `dj-value` | from the attribute back to a `<` | handled since #34 | converted in a comment |
| `slots.py` | a list of all tags, `_get_html_tags` | ends the tag | skipped |
| `tags.py` | `get_tag_regex` | ends the tag | converted |

That causes bugs which have to be fixed once for each step. This one is still there after #34:

```text
<dj-include 'a.html' {% if n > 1 %}x{% endif %} no-wrap />
  -> <dj-a>{% include 'a.html' {% if n %} 1 %}x{% endif %} no-wrap />
```

## Decision

Write one tokenizer that reads a template from start to end, and have every step use its list of tags.
Extend `_get_html_tags` in `slots.py`, which already does most of this, instead of starting over.

```text
tokenize(html) -> list of tags
  tag:       name (with its case), start, end, is_end, is_self_closing, attributes
  attribute: name, value, quote, start, end
```

- Every token has its position in the original string. Only the parts that are converted change, the
  rest stays the same to the byte.
- `{% %}` and `{{ }}` are skipped as a unit, inside and outside of tags.
- Regexes only match small pieces: a quoted value, a Django tag, a name. Use possessive `*+`, so that
  a tag that is never closed can't take exponentially long.
- It stays in Python, without a dependency.

The reason is correctness. It might be a little faster too, but that is not a goal.

## Alternatives considered

Measured on 2026-12-25 with `benchmarks/templates/complex_angles.html` (1,103 characters). The parsers
only parse, so compare them with the prototype and not with the whole conversion.

| | Time | `<p {% if n > 1 %}class="b"{% endif %} dj-if="a">` |
|---|---|---|
| All of `convert_template` | 0.197 ms | works |
| Prototype: one regex pass for tags and attributes | 0.035 ms | works |
| `html.parser` (Python) | 0.086 ms | tag ends at `n >`, `dj-if` is lost |
| lxml (C) | 0.023 ms | the same |
| selectolax (C) | 0.147 ms | the same |
| `lol_html` (Rust, without the cost of calling it from Python) | 0.008 ms | the same |

- **A HTML parser, in any language: rejected.** A template is not HTML until Django renders it. They
  follow the HTML rules correctly, and those say that the tag ends at the first `>`. lxml and selectolax
  also rebuild the document: selectolax moves `{% for %}` out of a `<table>`.
- **`lol_html`: the closest one.** It keeps what it doesn't change, and the case of `<dj-Card>`. But it
  has the same problem with `>`, and doesn't see `<$include>` as a tag, which `initial_tag_regex` allows.
- **`markup_fmt` (Rust, used by `djangofmt`): rejected.** It does understand Django tags inside of a
  HTML tag. But `djangofmt` stops with a syntax error for `<dj-include 'a.html' />` and
  `<dj-www/components/include:1 />`. I found no Python bindings for its parser.
- **Our own tokenizer in Rust: rejected.** It could save at most about 0.2 ms for a template like this,
  once per process, because Django's cached loader keeps the result. It would need wheels for each
  platform, and `dj-angles` is only Python now.
- **Keep a regex for each step: the fallback.** This is fine if no more bugs of this kind are found.

## Plan

One PR for each step. The output for the existing tests must not change, except for a bug that is fixed
on purpose and listed in the changelog.

1. Move `_get_html_tags` to its own module. Add attributes with positions, and the rules for quotes from
   #34. Bring over the cases from `test_attributes_in_text.py`.
2. `dj-if`, `dj-for` and `dj-value`. Remove `_find_tag_start` and the regexes for open tags.
3. `slots.py`.
4. `tags.py`, last, because error boundaries convert their content by calling `replace_tags` again.
5. Remove `TAG_CONTENT_REGEX`, and update `AGENTS.md`.

Before each step, compare the old and new output for all templates in `tests/`, `example/` and
`benchmarks/`.

## Watch out for

- **Positions change after each step**, because every step gets the result of the one before. Tokenize
  again for each step at first. One list for all steps means that all edits are applied together, and
  the order for `dj-if` and `dj-for` on the same element has to stay the same.
- **A `dj-if` that isn't found shows content that should be hidden.** When a tag is ambiguous, e.g. with
  a quote that is never closed, prefer finding the attribute.
- **`initial_tag_regex` can be anything**, such as `(dj-|\$)` or an empty string. A tag name can contain
  `/`, `:`, `.` and `!`.
- **`QuoteTracker` was tried** for finding the end of a tag, and misses the `>` for `<p title=it's>`. The
  reason is in `htmls.py`.

## Open questions

- Should `dj-` tags and attributes in `<script>`, `<style>` and HTML comments be converted? They are now,
  and somebody could depend on `<dj-include>` in a `<script>`. Keep it the same until that is decided.
- Should a tag inside of an attribute value be converted, e.g. `<p title="<dj-include 'a.html' />">`? It
  is now.
