---
title: Flight map
description: Show a map of a location, with aircraft flying nearby drawn on top.
layout: libdoc_page.liquid
permalink: privacy/map/index.html
tags:
    - appearance
eleventyNavigation:
    key: Flight map
    parent: Privacy modes
    order: 2
---

This mode shows a map centred on your location, instead of the dashboard. Aircraft flying nearby are drawn on the map as triangles, labelled with their flight number.

![Map mode](/screenshots/pvt_map_flights_1.png)

### Enabling it

In `config.toml`, enable privacy mode and select the map:

```toml
[privacy]
enabled = true
mode = "map"
```

Then under the `[privacy.map]` section, set: 

```toml
[privacy.map]
zoom = 12
self_identification = "you@example.com"
```

`zoom` controls how much area is shown, 12 is a good default.

`self_identification` is required as part of OpenStreetMap's tile usage policy. 


### Optional: higher contrast tiles

By default the map uses OpenStreetMap's public tiles. They will appear grayscale with some dithering. It is possible to use higher contrast tiles using the 'Stemen Toner' style from Stadia Maps. It looks nicer on eink. 

![Higher contrast tiles](/screenshots/pvt_map_flights_2.png)


You will need a Stadia Maps API key. First, [sign up](https://client.stadiamaps.com/signup/) for a free account. Under properties, create a new API key for server applications, not for the web. Add the key to your `[privacy.map]` section as shown below:

```toml
[privacy.map]
...
api_key = "your-stadia-api-key"
```


### Optional: use a different location

The map defaults to your weather latitude/longitude. To use a different location, add a `latitude` and `longitude` value under `[privacy.map]`:

```toml
[privacy.map]
...
latitude = 51.5077
longitude = -0.1278
```

### Notes

The aircraft come from the free [ADSB.FI API](https://github.com/adsbfi/opendata/blob/main/README.md), which doesn't need a key but has usage limits. 

The aircraft shown on the map are limited to the five nearest ones. They are labelled with the flight number and registration if available.

The very first time you run it, it will take a little longer as it has to download map tiles. 
