# 0001. Find tags once with a shared tokenizer, in Python

Status: Prototype · 2026-12-25 ·
[`e6ec251`](https://github.com/adamghill/dj-angles/commit/e6ec251c367876b03e16abc21d4bc40f00812c03) on
[`tokenizer-prototype`](https://github.com/adamghill/dj-angles/tree/tokenizer-prototype). Follows
[#34](https://github.com/adamghill/dj-angles/pull/34).

## Context

Every step of `convert_template` finds tags in its own way, so they disagree about what a tag is:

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

The reason is correctness, and not speed: the prototype is slower. After #39 no known bug needs it, so it
can wait until another one is found.

## What the prototype showed

It replaces how all three steps find tags, and changes nothing else.

- **It works.** All 697 tests pass, and the three examples above are fixed. One test helper needed a
  change, because it uses the regex from `get_tag_regex` directly.
- **All 38 templates** in `tests/`, `example/` and `benchmarks/` are converted to the same output.
- **30,000 generated templates**, with and without slots: 94% have the same output. The differences that
  were looked at are fixes, or an unfinished tag such as `<dj-</p>`, which is now left alone. No `dj-` tag
  or attribute was missed that is converted today.
- **It is slower:** 0.29 ms instead of 0.19 ms for `complex_angles.html`. That is once per process for each
  template, with the cached loader. A template with 1,000 mentions of `dj-if` in its text takes 0.04
  instead of 0.47 seconds.

Where the time goes, and what can make it faster:

| | Time |
|---|---|
| First version of the prototype | 0.36 ms |
| One regex for all tags, and quoted values only when they are needed (done) | 0.29 ms |
| Tokenize once instead of twice (estimate, not tried) | 0.25 ms |

One pass takes 0.04 ms, and this template needs two, because `dj-if` changes it before `tags.py` runs. The
tokens are cached, so a step that changes nothing is free. To tokenize once, move the positions of the
tokens after each step, or collect the edits of all steps and apply them together. Neither is worth it at
first: it saves 0.04 ms, and wrong positions would be a new kind of bug.

**It doesn't fix `Attributes`**, which splits what is inside of a `dj-` tag at spaces, and drops a part
that it has seen before. That is a separate bug, and a worse one:

```text
<dj-form data-a={{ a }} data-b={{ b }}>
  -> <form data-a={{ a }} data-b={{ b>
<dj-form {% if n %}a{% endif %} {% if m %}b{% endif %}>
  -> <form {% if n %}a{% endif %} m %}b{%>
```

A `{% %}` in `<dj-include>` can't work in any case, because it ends up inside of `{% include %}`. Django
already raises a `TemplateSyntaxError` for it.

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

The output for the existing tests must not change, except for a bug that is fixed on purpose and listed in
the changelog.

1. Fix `Attributes`: [#39](https://github.com/adamghill/dj-angles/pull/39). Keep `{% %}` and `{{ }}`
   together, and don't drop a repeated one. This doesn't need the tokenizer.
2. Add the tokenizer as its own module with its own tests, and use it in `slots.py`, which is off by
   default.
3. `dj-if`, `dj-for` and `dj-value`. Remove `_find_tag_start` and the regexes for open tags.
4. `tags.py`, last, because error boundaries convert their content by calling `replace_tags` again. Remove
   `TAG_CONTENT_REGEX` and `get_tag_regex`, and update `AGENTS.md`.

For each step, compare the old and new output for all templates in the repo and for generated ones.

## Watch out for

- **Positions change after each step**, because every step gets the result of the one before. Tokenize
  again for each step at first. One list for all steps means that all edits are applied together, and
  the order for `dj-if` and `dj-for` on the same element has to stay the same.
- **A `dj-if` that isn't found shows content that should be hidden.** When a tag is ambiguous, e.g. with
  a quote that is never closed, prefer finding the attribute.
- **A `<` that isn't in quotes ends the attempt to read a tag.** Otherwise `a<b` in a script takes the
  next tag with it.
- **Tags inside of an attribute value are converted today**, so the tokenizer has to look there as well.
- **`initial_tag_regex` can be anything**, such as `(dj-|\$)` or an empty string. A tag name can contain
  `/`, `:`, `.` and `!`.
- **`QuoteTracker` was tried** for finding the end of a tag, and misses the `>` for `<p title=it's>`. The
  reason is in `htmls.py`.

## Open questions

- Should `dj-` tags and attributes in `<script>`, `<style>` and HTML comments be converted? They are now,
  and somebody could depend on `<dj-include>` in a `<script>`. Keep it the same until that is decided.
- Should a tag inside of an attribute value be converted, e.g. `<p title="<dj-include 'a.html' />">`? It
  is now.
