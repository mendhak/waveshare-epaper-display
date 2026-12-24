---
title: XKCD comic
description: Show a random XKCD comic instead of the dashboard.
layout: libdoc_page.liquid
permalink: privacy/xkcd/index.html
tags:
    - appearance
eleventyNavigation:
    key: XKCD comic
    parent: Privacy modes
    order: 3
---

This displays a random XKCD comic, instead of the usual dashboard information. The image will often appear a bit stretched as XKCD comics aren't a fixed size.

![XKCD](/screenshots/pvt_xkcd.png)

### Enabling it

In `config.toml`, enable privacy mode and select XKCD:

```toml
[privacy]
enabled = true
mode = "xkcd"
```
