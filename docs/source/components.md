# Components

`dj-angles` provides component-like functionality by enhancing Django's built-in `include` template tag.

## Includes

These are equivalent ways to include HTML files.

```text
<dj-example-partial />
<dj-include template='example-partial' />
<dj-include template='example-partial.html' />
```

```{note}
The self-closing element is used in most examples, but explicit closing elements for all examples, e.g. `<dj-example-partial></dj-example-partial>`, also works.
```

They all compile to the following Django template.

```html
<dj-example-partial>{% include 'example-partial.html' %}</dj-example-partial>
```

The wrapping element, e.g. `dj-example-partial`, is a custom element which browsers will ignore. It allows for easier debugging when looking at the source code and also allows for targeted CSS styling. However, it can be disabled by using the [`no-wrap` attribute](#prevent-wrapping-element).

```{warning}
The built-in [tags](tag-elements.md) are considered reserved words. Template file names that conflict will not get loaded because reserved words take precedence. For example, if there is a template named "extends.html" `<dj-extends />` could not be used to include it; `<dj-include 'extends.html' />` would need to be used instead.
```

### Underscored files

Underscores are used as a convention for partials in some frameworks, so that is supported in `dj-angles`. The following would first look for `example-partial.html`. If it could not be found, it would then look for `_example-partial.html`.

```html
<dj-example-partial />
```

### Add class to wrapping element

To add additional CSS classes to the wrapping element, add a `class` attribute to the element.

```html
<dj-example-partial class="mt-2" />
```

Would get compiled to the following Django template.

```html
<dj-example-partial class="mt-2">{% include 'example-partial.html' %}</dj-example-partial>
```

### Wrapping element key

Adding a colon and an identifier to the end of a template name allows for even more specific CSS styling.

```html
<dj-example-partial:1 />
```

Would get compiled to the following Django template.

```html
<dj-example-partial-1>{% include 'example-partial.html' %}</dj-example-partial-1>
```

### Prevent wrapping element

To prevent wrapping elements, add a `no-wrap` attribute to the element.

```html
<dj-example-partial no-wrap />
```

Would get compiled to the following Django template.

```html
{% include 'example-partial.html' %}
```

### Directories

Accessing templates in directories is supported even though technically forward-slashes [aren't permitted in a custom element](https://html.spec.whatwg.org/multipage/custom-elements.html#valid-custom-element-name). It might confound HTML syntax highlighters.

```text
<dj-directory/partial />
<dj-include template='directory/partial' />
<dj-include template='directory/partial.html' />
<dj-include 'directory/partial' />
<dj-include 'directory/partial.html' />


```

They all compile to the following Django template.

```html
<dj-directory-partial>{% include 'directory/partial.html' %}</dj-directory-partial>
```

## CSS scoping

To encapsulate component styles, the `dj-angles` can utilize Shadow DOM. This will ensure that any `style` element in the include will be contained. The downside is that Shadow DOM does not allow outside styles in (other than CSS variables).

These are all equivalent ways to use the Shadow DOM with an include.

```text
<dj-example-partial! />
<dj-example-partial shadow />
<dj-include template='example-partial' shadow />
<dj-include template='example-partial.html' shadow />
```

They all compile to the following Django template syntax.

```html
<dj-example-partial><template shadowrootmode='open'>{% include 'example-partial.html' %}</template></dj-example-partial>
```

**More information about the Shadow DOM**

- Shadow DOM styling: https://javascript.info/shadow-dom-style
- Declaratively creating a shadow root: https://developer.mozilla.org/en-US/docs/Web/HTML/Element/template#shadowrootmode
- Using the Shadow DOM: https://developer.mozilla.org/en-US/docs/Web/API/Web_components/Using_shadow_DOM

## Slots

```{note}
Disabled by default. Can be enabled by [setting `slots_enabled` to `True`](settings.md#slots_enabled).
```

Slots designate certain sections of a component as placeholders. Those placeholders can then be "filled-in" with HTML when the component is rendered. They work the same as [slots in web components](https://developer.mozilla.org/en-US/docs/Web/API/Web_components/Using_templates_and_slots), but are rendered on the server.

```html
<!-- profile.html -->
<h1>{{ title }}</h1>

<p>Username: <slot name="username">n/a</slot></p>
```

```html
<!-- index.html -->
<dj-profile with title="Admin">
  <span slot="username">{{ request.user.username }}</span>
</dj-profile>

<dj-profile with title="Guest" />
```

Would be rendered as the following.

```html
<dj-profile>
  <h1>Admin</h1>

  <p>Username: <slot name="username"><span slot="username">alice</span></slot></p>
</dj-profile>

<dj-profile>
  <h1>Guest</h1>

  <p>Username: <slot name="username">n/a</slot></p>
</dj-profile>
```

- What is inside of the `slot` element is the default and gets used when nothing is passed in.
- The content uses the variables of the template it is written in. Variables set by the component, e.g. `title`, are not available to it.
- More than one element can have the same `slot` name. They are rendered in order.
- An element for a slot that the component does not have is ignored.
- Only elements directly inside of the component's tag are used for its slots.
- Slot names cannot be template variables.

### Default slot

A `slot` without a name gets everything that is not for a named slot.

```html
<!-- card.html -->
<header><slot name="title">Untitled</slot></header>
<slot></slot>
```

```html
<!-- index.html -->
<dj-card>
  <b slot="title">Hello</b>
  <p>This is the content of the card.</p>
</dj-card>
```

If the component does not have a default slot, the content is rendered after the component.

### Tags and attributes

Template tags, `dj-angles` tags and `dj-angles` attributes all work in slots, including other components with their own slots.

```html
<dj-card>
  <b slot="title" dj-if="user.is_staff">Staff</b>
  <dj-icon slot="title" with name="star" />

  <dj-profile>
    <span slot="username">{{ user.username }}</span>
  </dj-profile>
</dj-card>
```

A component can pass its own slot on to another component.

```html
<!-- fancy-card.html -->
<dj-card>
  <b slot="title"><slot name="title">Fancy</slot></b>
</dj-card>
```

## Integrations

For other approaches to components in Django, `dj-angles` integrates with other Django libraries. The currently supported external libraries include:

- [`django-bird`](integrations/django-bird.md)
- [`django-components`](integrations/django-components.md)
- [`django-template-partials`](integrations/django-template-partials.md)
