# 0001. Find tags once with a shared tokenizer, in Python

Status: Accepted · 2026-12-25 · [`html_tags.py`](../../src/dj_angles/html_tags.py). Follows
[#34](https://github.com/adamghill/dj-angles/pull/34) and
[#39](https://github.com/adamghill/dj-angles/pull/39).

## Context

Every step of `convert_template` found tags in its own way, so they disagreed about what a tag is:

| Step | How it finds a tag | `>` in `{% if a > b %}` | In a `<script>` or HTML comment |
|---|---|---|---|
| `dj-if`, `dj-for`, `dj-value` | from the attribute back to a `<` | handled since #34 | converted in a comment |
| `slots.py` | a list of all tags, `_get_html_tags` | ends the tag | skipped |
| `tags.py` | `get_tag_regex` | ends the tag | converted |

That causes bugs which have to be fixed once for each step. These were still there after #34, and
[#39](https://github.com/adamghill/dj-angles/pull/39) fixes them by using the regex from #34 for all steps:

```text
<dj-form {% if n > 1 %}class='a'{% endif %}>
  -> <form {% if n> 1 %}class='a'{% endif %}>          the condition is broken

<dj-form title=it's>x</dj-form><dj-form title='b'>
  -> <form title=it's>x</dj-form><dj-form title='b'>   two tags are read as one

<dj-card><b {% if n > 1 %}hidden{% endif %} slot='x'>a</b></dj-card>
  -> the content for the slot isn't found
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

The reason is correctness, and not speed.

## Consequences

- **An element ends at its own end tag.** `<my-card dj-if="a">` ended at its start tag, because the regex
  read its name as `my`, so its content was always shown. An end tag in a comment, a script or an
  attribute value was used as well.
- **All templates in the repo have the same output**, and so do 30,000 generated ones, except for the fixes
  and for broken markup such as `<dj-</p>`, which is now left alone.
- **The speed is about the same**, once per process for each template with the cached loader. Finding all
  tags takes longer than the regexes did, and skipping steps that can't change the template makes up for it:

| | Before | Tokenizer | And with skipped steps |
|---|---|---|---|
| `complex_angles.html`, 1 KB | 0.20 ms | 0.33 ms | 0.22 ms |
| `simple_angles.html`, 0.5 KB | 0.06 ms | 0.12 ms | 0.05 ms |
| 50 times `complex_angles.html`, 55 KB | 9 ms | 15 ms | 10 ms |
| HTML without `dj-`, 100 KB | 7 ms | 19 ms | 2 ms |

The tags are found again after each step that changes the template, and are cached otherwise. Finding them
only once was measured, and rejected: it saves at most 0.05 of the 0.22 ms, and needs the positions of the
tags to be moved after each step. Wrong positions would be a new kind of bug.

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
- **Keep a regex for each step: rejected.** #39 fixed the bugs that were known by then, but not the end tags.

## Watch out for

- **Positions change after each step**, because every step gets the result of the one before.
  One list for all steps means that all edits are applied together, and the order for `dj-if` and `dj-for`
  on the same element has to stay the same.
- **A `dj-if` that isn't found shows content that should be hidden.** When a tag is ambiguous, e.g. with
  a quote that is never closed, prefer finding the attribute.
- **A `<` that isn't in quotes ends the attempt to read a tag.** Otherwise `a<b` in a script takes the
  next tag with it.
- **Tags inside of an attribute value are converted today**, so the tokenizer has to look there as well.
- **`initial_tag_regex` can be anything**, such as `(dj-|\$)` or an empty string. A tag name can contain
  `/`, `:`, `.` and `!`.
- **`QuoteTracker` was tried** for finding the end of a tag, and misses the `>` for `<p title=it's>`. It
  would be inside of quotes until the next `'` in the template.

## Open questions

- Should `dj-` tags and attributes in `<script>`, `<style>` and HTML comments be converted? They are now,
  and somebody could depend on `<dj-include>` in a `<script>`. Keep it the same until that is decided.
- Should a tag inside of an attribute value be converted, e.g. `<p title="<dj-include 'a.html' />">`? It
  is now.
