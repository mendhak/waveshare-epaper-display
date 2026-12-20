---
title: Privacy modes
description: Hide the dashboard and show a map, an XKCD comic, or a literature clock instead.
layout: libdoc_page.liquid
permalink: privacy/index.html
tags:
    - appearance
eleventyNavigation:
    key: Privacy modes
    order: 7
---

This mode hides away everything and just displays one of the following instead:

* [Literary clock](/privacy/literature/) - a literary quote for the current time
* [Flight map](/privacy/map/) - a map of your location, with aircraft flying nearby drawn on top
* [XKCD comic](/privacy/xkcd/) - a random XKCD comic

I normally use this when I'm away on holiday or someone is visiting.

In `config.toml`, enable privacy mode and select which one to show:

```toml
[privacy]
enabled = true
mode = "literature"  # or "map" or "xkcd"
```
