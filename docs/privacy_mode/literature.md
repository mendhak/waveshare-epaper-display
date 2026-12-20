---
title: Literary clock
description: Show a literary quote for the current time instead of the dashboard.
layout: libdoc_page.liquid
permalink: privacy/literature/index.html
tags:
    - appearance
eleventyNavigation:
    key: Literary clock
    parent: Privacy modes
    order: 1
---

This displays a literary quote for the current time, instead of the usual dashboard information.

![Literature](/screenshots/pvt_literature.png)

### Enabling it

In `config.toml`, enable privacy mode and select the literature clock:

```toml
[privacy]
enabled = true
mode = "literature"
```
