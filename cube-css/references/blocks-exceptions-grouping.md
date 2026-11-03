# CUBE CSS: Blocks, Exceptions, and Grouping

Source: https://cube.fyi/block.html, https://cube.fyi/exception.html, https://cube.fyi/grouping.html

## The Block Layer

A block is a **skeletal component or organizational structure**: a card, a button. It is skeletal because global CSS, composition, and utilities already did most of the work by the time you get here.

A block's role is a light, specific group of rules that apply only in its context, complementing the upstream layers rather than replacing them. This differs from BEM, where everything is styled inside the block.

### No formal element syntax

- BEM's `.my-block__my-element` double-underscore is **optional** in CUBE.
- Descendant selectors or plain element selectors are both acceptable because the parent block class adds one specificity point:

```css
.my-block { }
.my-block .image { }
.my-block .content { }

/* or */
.my-block { }
.my-block img { }
.my-block article { }
```

The only hard rule is **consistency**; how a team achieves it is up to them.

### Composition inside blocks

Approach block internals with the composition layer. A card's content area gets the flow class so any content variant fits without new CSS.

### A block should

1. Extend the work already done by global CSS, composition, and utilities
2. Apply a collection of design tokens within a concise group
3. Create a namespace or specificity boost for a specific context

### A block should not

1. Grow beyond a handful of rules (**max roughly 80-100 lines**)
2. Solve more than one contextual problem (e.g. styling a card and a button in one file)

## The Exception Layer

An exception is a **deviation from a block's rules**, usually a state change (reversed, inactive).

The convention is a **data attribute**, giving one hook for both CSS and JavaScript:

```html
<article class="card" data-state="reversed"></article>
```

```css
.card[data-state='reversed'] {
  display: flex;
  flex-direction: column-reverse;
}
```

### Why data attributes

- Exceptions should occur only in exceptional circumstances (often caused by outside influence like JS), so a mechanism both CSS and JS can read makes sense.
- It maps well to **finite state machine** thinking.
- Goal: clarity, by separating exceptions from the class attribute entirely.

### An exception should

1. Provide a concise variation to a block
2. Use data attributes

### An exception should not

1. Variate a block until it is unrecognizable. That is a **new block**.
2. Use CSS classes.

## Grouping the class Attribute

With blocks, other blocks, and utilities all on one element, group the `class` attribute for readability. Square brackets are the common convention:

```html
<article
  class="[ card ] [ section box ] [ bg-base color-primary ]"
  data-state="reversed"
></article>
```

Pipes work too: `class="card | section box | bg-base color-primary"`.

### Recommended group order

1. The element's primary block class
2. Any subsequent block classes
3. Standard utility classes
4. Design token utility classes

The delimiter (brackets, pipes, anything) matters less than **consistency and ease of reading**.
