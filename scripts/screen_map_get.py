from math import asinh, cos, floor, sin, sqrt, tan, radians, pi, ceil
import os
import logging
import sys
import tomllib
import requests
import time
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.utility import is_stale, configure_locale, configure_logging

with open("config.toml", "rb") as f:
    config = tomllib.load(f)

configure_locale()
configure_logging(config.get("locale", {}).get("log_level", "INFO"))

# OSM and the ADS-B provider require requesters to identify themselves.
# A contact email is required; fail fast here, before any fetching happens.
self_identification = config.get("privacy", {}).get("map", {}).get("self_identification", "").strip()
if not self_identification:
    logging.error("privacy.map.self_identification is not set in config.toml.")
    sys.exit(1)

# Optional Stadia Maps API key. When set, tiles come from Stadia's Stamen Toner
# style. If not provided, fall back to the public
# OSM tile server.
stadia_api_key = config.get("privacy", {}).get("map", {}).get("api_key", "").strip()


def get_tile(tile_x, tile_y, zoom):
    """
    Returns the local file path of a map tile.
    If the tile is stale or missing, downloads it.
    If Stadia Maps API key configured, then gets Toner style tiles,
    else gets tiles from the public OSM server.
    """
    tile_ttl = 7 * 24 * 60 * 60  # 7 days in seconds

    if stadia_api_key:
        source = "stadia"
        url = "https://tiles.stadiamaps.com/tiles/stamen_toner/{}/{}/{}.png".format(zoom, tile_x, tile_y)
        headers = {"Authorization": "Stadia-Auth {}".format(stadia_api_key)}
    else:
        source = "osm"
        url = "https://tile.openstreetmap.org/{}/{}/{}.png".format(zoom, tile_x, tile_y)
        headers = {
            "User-Agent": "WaveshareEpaperDisplay/1.0 (contact: {})".format(self_identification)
        }

    cache_file = os.path.join("data/cache_tiles", source, str(zoom), str(tile_x), "{}.png".format(tile_y))
    logging.debug("Fetching tile from URL: {}".format(url))

    if is_stale(cache_file, tile_ttl):
        logging.info("Tile stale or missing: {} - fetching".format(url))
        try:
            # deliberately sleep a bit, take measure to avoid overloading tile servers.
            time.sleep(2)

            response = requests.get(url, headers=headers)
            response.raise_for_status()
            os.makedirs(os.path.dirname(cache_file), exist_ok=True)
            with open(cache_file, 'wb') as tile_file:
                tile_file.write(response.content)

        except Exception as error:
            logging.error("Failed to fetch {}: {}".format(url, error))
            raise
    else:
        logging.info("Tile found in cache: {}".format(cache_file))

    return cache_file


def lat_long_to_tile(latitude, longitude, zoom):
    n = 2**zoom
    px = (longitude + 180) / 360 * n
    py = (1 - asinh(tan(radians(latitude))) / pi) / 2 * n

    x = floor(px)
    y = floor(py)

    return {"tile_x": x, "tile_y": y, "global_x": px, "global_y": py, "tiles_per_side": n}


def latlon_to_screen_position(latitude, longitude, zoom, origin_x, origin_y):
    """
    Convert a lat long to screen pixel coordinates. We subtract the origin x,y (the global-pixel coordinate of the canvas top-left).
    Returns pixel coordinates (x, y)
    """
    n = 2**zoom
    world_x = (longitude + 180) / 360 * n * 256
    world_y = (1 - asinh(tan(radians(latitude))) / pi) / 2 * n * 256
    return world_x - origin_x, world_y - origin_y


def fetch_nearby_flights(latitude, longitude, zoom, origin_x, origin_y):
    """
    Fetch nearby flights from the ADSB.fi API using the lat, long, zoom level.
    Returns up to 10 aircraft sorted by nearest first.
    """
    waveshare_width = int(os.environ.get('WAVESHARE_WIDTH', 800))
    waveshare_height = int(os.environ.get('WAVESHARE_HEIGHT', 480))

    meters_per_pixel_at_equator_at_zoom_zero = (6378137 * 2 * pi) / 256  # 6378137 is WGS 84 Earth radius, 256 is a tile size
    meters_per_pixel = meters_per_pixel_at_equator_at_zoom_zero * cos(radians(float(latitude))) / (2 ** zoom)
    visible_width = waveshare_width * meters_per_pixel
    visible_height = waveshare_height * meters_per_pixel
    radius = (sqrt((visible_width/2)**2 + (visible_height/2)**2))/1000  # remember pythagoras? r^2 = w^2 + h^2
    radius_nautical = ceil(radius / 1.852)
    url = "https://opendata.adsb.fi/api/v3/lat/{}/lon/{}/dist/{}".format(latitude, longitude, radius_nautical)
    logging.info("Fetching nearby flights: {}".format(url))

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        payload = response.json()
    except Exception as error:
        # If API not working, return empty list, render map anyway
        logging.error("ADS-B fetch failed: {} - drawing map without aircraft".format(error))
        return []

    logging.debug("ADS-B API response: {}".format(payload))
    if payload.get("msg") != "No error":
        logging.warning("adsb.fi returned an error: {}".format(payload.get("msg")))
        return []
    aircraft = payload.get("ac", [])

    # Drop results with no position or on the ground or with a stale position.
    aircraft = [ac for ac in aircraft
                if ac.get("lat") is not None and ac.get("lon") is not None
                and ac.get("alt_baro") != "ground"
                and ac.get("seen_pos", 999) <= 60]

    aircraft_within_canvas = []

    for ac in aircraft:
        ac_x, ac_y = latlon_to_screen_position(ac["lat"], ac["lon"], zoom, origin_x, origin_y)
        if 0 <= ac_x < waveshare_width and 0 <= ac_y < waveshare_height:
            aircraft_within_canvas.append(ac)
        else:
            logging.info("Flight {} is outside the canvas at ({:.0f}, {:.0f}), skipped".format(ac.get("flight") or ac.get("r") or ac.get("hex") or "?", ac_x, ac_y))

    aircraft_sorted = sorted(aircraft_within_canvas, key=lambda ac: ac.get("dst", float("inf")))[:10]
    nearby = []
    for ac in aircraft_sorted:
        flight_number = (ac.get("flight") or ac.get("r") or ac.get("hex") or "?").strip()
        nearby.append("{} ({} NM)".format(flight_number, ac.get("dst", "?")))
    logging.info("Found {} nearby aircraft. {}".format(len(nearby), ", ".join(nearby)))
    return aircraft_sorted



def overlay_flights(canvas, flights, zoom, origin_x, origin_y):
    """
    Draw aircraft onto the canvas, as triangles pointing in track direction.
     Labeled with flight_number, registration or nothing.
     Returns canvas object modified.
    """
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", 18)
    except OSError:
        font = ImageFont.load_default(size=18)
    triangle_size = 17
    triangle_stubbiness = 0.4  # larger number = stubbier

    for ac in flights:
        x, y = latlon_to_screen_position(ac["lat"], ac["lon"], zoom, origin_x, origin_y)

        track = ac.get("track")
        if track is None:
            # If there's no direction just put a dot.
            # Add a white halo underneath
            draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill="white")
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill="black")
        else:
            # track is degrees clockwise from north; image y grows downward,
            # so the direction vector is (sin, -cos).
            theta = radians(track)
            ux, uy = sin(theta), -cos(theta)
            perpendicular = (-uy, ux)

            def triangle_points(size):
                top = (x + size * ux, y + size * uy)
                base_c = (x - triangle_stubbiness * size * ux, y - triangle_stubbiness * size * uy)
                corner_1 = (base_c[0] + triangle_stubbiness * size * perpendicular[0], base_c[1] + triangle_stubbiness * size * perpendicular[1])
                corner_2 = (base_c[0] - triangle_stubbiness * size * perpendicular[0], base_c[1] - triangle_stubbiness * size * perpendicular[1])
                return [top, corner_1, corner_2]

            # A white "cutout" slightly larger than the triangle
            halo_width = 4
            draw.polygon(triangle_points(triangle_size + halo_width), fill="white")
            draw.polygon(triangle_points(triangle_size), fill="black", outline="black", width=2)

        # For the label use flight_number if present, else registration, else nothing.
        flight = (ac.get("flight") or "").strip()
        reg = (ac.get("r") or "").strip()
        if flight and reg:
            label = "{} ({})".format(flight, reg)
        elif flight:
            label = flight
        elif reg:
            label = reg
        else:
            label = None

        if label:
            draw.text((x + triangle_size + 3, y - 8), label, fill="black", font=font,
                      stroke_width=3, stroke_fill="white")

    return canvas


def draw_observer(canvas, latitude, longitude, zoom, origin_x, origin_y):
    """Draw a ring at the observer's own location, on top of everything else."""
    x, y = latlon_to_screen_position(latitude, longitude, zoom, origin_x, origin_y)
    draw = ImageDraw.Draw(canvas)
    r = 8
    draw.ellipse((x - r, y - r, x + r, y + r), outline="black", width=2)
    draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill="black")
    return canvas


def stamp_attribution(canvas):
    if stadia_api_key:
        text = "© Stamen Design, © OpenStreetMap contributors"
    else:
        text = "© OpenStreetMap contributors"
    draw = ImageDraw.Draw(canvas)
    # font = get_font(12)
    font = ImageFont.load_default()
    draw.text((canvas.width, canvas.height), text, fill="black", font=font, anchor="rb")  # rb = right bottom
    return canvas


def build_mosaic(main_tile, zoom, offsets):
    """
    Generate a grid of 5x3 tiles around the main tile, so that the user's tile is right at the centre.
    """
    # 5 x 3 tile grid so the user's tile sits at the exact centre of the screen.
    BLOCK_COLS = 5
    BLOCK_ROWS = 3
    mosaic_width = 256 * BLOCK_COLS
    mosaic_height = 256 * BLOCK_ROWS

    mosaic_image = Image.new("RGB", (mosaic_width, mosaic_height), "white")

    for dx, dy in offsets:
        tile_x = main_tile["tile_x"] + dx
        tile_y = main_tile["tile_y"] + dy
        if tile_x < 0 or tile_y < 0 or tile_x >= main_tile["tiles_per_side"] or tile_y >= main_tile["tiles_per_side"]:
            continue
        tile_file = get_tile(tile_x, tile_y, zoom)

        # Here we figure out where a tile goes, by setting its position in mosaic.
        # eg, 0,0 the center tile, becomes 2, 1.
        paste_x = (tile_x - main_tile["tile_x"] + BLOCK_COLS // 2) * 256
        paste_y = (tile_y - main_tile["tile_y"] + BLOCK_ROWS // 2) * 256

        tile_image = Image.open(tile_file)
        mosaic_image.paste(tile_image, (paste_x, paste_y))

    waveshare_width = int(os.environ.get('WAVESHARE_WIDTH', 800))
    waveshare_height = int(os.environ.get('WAVESHARE_HEIGHT', 480))

    # Centre the crop window in the mosaic, so the main tile is still centred on screen.
    crop_x = ((BLOCK_COLS * 256) - waveshare_width) // 2
    crop_y = ((BLOCK_ROWS * 256) - waveshare_height) // 2
    canvas = mosaic_image.crop((crop_x, crop_y, crop_x + waveshare_width, crop_y + waveshare_height))

    # The canvas top-left, in global pixels: main tile's global left edge,
    # shifted by the block half-extent, then by the crop offset.
    origin_x = (main_tile["tile_x"] - BLOCK_COLS // 2) * 256 + crop_x
    origin_y = (main_tile["tile_y"] - BLOCK_ROWS // 2) * 256 + crop_y

    return canvas, origin_x, origin_y


def main():
    map_config = config.get("privacy", {}).get("map", {})

    map_lat = map_config.get("latitude")
    map_long = map_config.get("longitude")

    if map_lat is not None and map_long is not None:
        location_lat, location_long = map_lat, map_long
    else:
        location_lat = config.get("weather", {}).get("latitude", 51.4707)
        location_long = config.get("weather", {}).get("longitude", -0.4599)

    zoom = map_config.get("zoom", 12)

    main_tile = lat_long_to_tile(location_lat, location_long, zoom)

    # This is a grid of 5 x 3 so that I can put the user's tile right in the center.
    offsets = [(-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1)]

    canvas, origin_x, origin_y = build_mosaic(main_tile, zoom, offsets)

    flights = fetch_nearby_flights(location_lat, location_long, zoom, origin_x, origin_y)
    if flights:
        canvas = overlay_flights(canvas, flights, zoom, origin_x, origin_y)

    canvas = draw_observer(canvas, location_lat, location_long, zoom, origin_x, origin_y)

    canvas = stamp_attribution(canvas)

    canvas = canvas.convert("L")  # RGB, L (8bit grayscale), 1 (1 bit Floyd Steinberg)
    canvas.save("data/screen_map.png")


if __name__ == "__main__":
    main()
