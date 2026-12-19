from math import asinh, cos, floor, sqrt, tan, radians, pi, ceil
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


def get_tile(tile_x, tile_y, zoom):
    """
    Returns the local file path of an OSM raster tile.
    If the tile is stale or missing, downloads it.
    """
    headers = {
        "User-Agent": "Waveshare/1.0 (+https://github.com/mendhak/waveshare-epaper-display/; contact: osm@mendhak.com)"
    }
    tile_cache_dir = "data/cache_tiles"
    tile_ttl = 7 * 24 * 60 * 60  # 7 days in seconds
    cache_file = os.path.join(tile_cache_dir, str(zoom), str(tile_x), "{}.png".format(tile_y))
    url = "https://tile.openstreetmap.org/{}/{}/{}.png".format(zoom, tile_x, tile_y)
    logging.debug("Fetching tile from URL: {}".format(url))

    if is_stale(cache_file, tile_ttl):
        logging.info("Tile stale or missing: {} - fetching".format(url))
        try:
            # deliberately sleep a bit, take measure to avoid overloading OSM servers.
            time.sleep(5)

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


def stamp_attribution(canvas):
    text = "© OpenStreetMap contributors"
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except OSError:
        font = ImageFont.load_default()
    draw.text((canvas.width, canvas.height), text, fill="black", font=font, anchor="rb") # rb = right bottom
    return canvas


def overlay_nearby_flights(latitude, longitude, zoom):
    """
    Fetch nearby flights from the ADSB.fi API using the lat, long, zoom level.
    Then overlay them on the map canvas.

    Returns:
        Image: The map canvas with nearby flights overlaid.
    """
    waveshare_width = os.environ.get('WAVESHARE_WIDTH', 800)
    waveshare_height = os.environ.get('WAVESHARE_HEIGHT', 480)

    meters_per_pixel_at_equator_at_zoom_zero = (6378137 * 2 * pi) / 256  # 6378137 is WGS 84 Earth radius, 256 is a tile size
    meters_per_pixel = meters_per_pixel_at_equator_at_zoom_zero * cos(radians(float(latitude))) / (2 ** zoom)
    visible_width = waveshare_width * meters_per_pixel
    visible_height = waveshare_height * meters_per_pixel
    radius = ceil((sqrt((visible_width/2)**2 + (visible_height/2)**2))/1000)  # remember pythagoras? r^2 = w^2 + h^2
    adsb_fi_url = f"https://opendata.adsb.fi/api/v3/lat/{latitude}/lon/{longitude}/dist/{radius}"
    print(adsb_fi_url)

    # r = reg, flight = flight num. track for direction.
    # sort by dst and pick just first 5.
    # nearby_adsb = requests.get(adsb_fi_url).json()
    # nearby_flights_sorted = sorted(nearby_adsb["ac"], key=lambda x: x.get("dst", float("inf")))[:5]

    # return nearby_flights_sorted
    # return hardcoded for now
    return [{'hex': '407536', 'type': 'adsb_icao', 'flight': 'BAW669  ', 'r': 'G-TTNF', 't': 'A20N', 'desc': 'AIRBUS A-320neo', 'alt_baro': 7975, 'alt_geom': 7100, 'gs': 262.7, 'ias': 219, 'tas': 244, 'mach': 0.384, 'wd': 204, 'ws': 32, 'track': 75.22, 'track_rate': 0.03, 'roll': 0.53, 'mag_heading': 79.8, 'true_heading': 81.02, 'baro_rate': -192, 'geom_rate': -160, 'squawk': '2344', 'emergency': 'none', 'category': 'A3', 'nav_qnh': 1013.6, 'nav_altitude_mcp': 4000, 'nav_altitude_fms': 13008, 'nav_heading': 80.16, 'lat': 51.342178, 'lon': -0.226036, 'nic': 8, 'rc': 186, 'seen_pos': 0.474, 'version': 2, 'nic_baro': 1, 'nac_p': 9, 'nac_v': 1, 'sil': 3, 'sil_type': 'perhour', 'gva': 2, 'sda': 2, 'alert': 0, 'spi': 0, 'mlat': [], 'tisb': [], 'messages': 274590, 'seen': 0.2, 'rssi': -13.5, 'dst': 1.794, 'dir': 218.4}, {'hex': '400804', 'type': 'adsb_icao', 'flight': 'BAW343E ', 'r': 'G-EUPD', 't': 'A319', 'desc': 'AIRBUS A-319', 'alt_baro': 9000, 'alt_geom': 8100, 'gs': 232.2, 'ias': 219, 'tas': 248, 'mach': 0.388, 'wd': 226, 'ws': 20, 'oat': -6, 'tat': 2, 'track': 264.07, 'track_rate': 0.0, 'roll': 0.18, 'mag_heading': 259.98, 'true_heading': 261.24, 'baro_rate': 0, 'geom_rate': 0, 'squawk': '4062', 'emergency': 'none', 'category': 'A3', 'nav_qnh': 1012.8, 'nav_altitude_mcp': 8992, 'nav_heading': 260.16, 'lat': 51.338699, 'lon': -0.093532, 'nic': 8, 'rc': 186, 'seen_pos': 0.235, 'version': 2, 'nic_baro': 1, 'nac_p': 9, 'nac_v': 1, 'sil': 3, 'sil_type': 'perhour', 'gva': 2, 'sda': 3, 'alert': 0, 'spi': 0, 'mlat': [], 'tisb': [], 'messages': 163467, 'seen': 0.1, 'rssi': -13.6, 'dst': 4.171, 'dir': 112.7}]


def build_mosaic(main_tile, zoom, offsets):
    mosaic_width = 256 * 5
    mosaic_height = 256 * 3

    mosaic_image = Image.new("RGB", (mosaic_width, mosaic_height), "white")

    for dx, dy in offsets:
        tile_x = main_tile["tile_x"] + dx
        tile_y = main_tile["tile_y"] + dy
        if tile_x < 0 or tile_y < 0 or tile_x >= main_tile["tiles_per_side"] or tile_y >= main_tile["tiles_per_side"]:
            continue
        tile_file = get_tile(tile_x, tile_y, zoom)

        # Here we figure out where does a tile go, by setting its position in mosaic.
        # eg, 0,0 the center tile, becomes 2, 1.
        paste_x = (tile_x - main_tile["tile_x"] + 2) * 256
        paste_y = (tile_y - main_tile["tile_y"] + 1) * 256

        tile_image = Image.open(tile_file)
        mosaic_image.paste(tile_image, (paste_x, paste_y))

    waveshare_width = int(os.environ.get('WAVESHARE_WIDTH'))
    waveshare_height = int(os.environ.get('WAVESHARE_HEIGHT'))
    crop_x = ((5*256)-waveshare_width) // 2
    crop_y = ((3*256)-waveshare_height) // 2
    canvas = mosaic_image.crop((crop_x, crop_y, crop_x+waveshare_width, crop_y+waveshare_height))

    canvas = stamp_attribution(canvas)

    canvas = canvas.convert("L")  # RGB, L (8bit grayscale), 1 (1 bit Floyd Steinberg)
    canvas.save("data/cache_tiles/screen_map.png")



def main():
    location_lat = config["weather"].get("latitude", 51.5077)
    location_long = config["weather"].get("longitude", -0.1278)
    zoom = config.get("privacy", {}).get("map", {}).get("zoom", 13)

    main_tile = lat_long_to_tile(location_lat, location_long, zoom)

    # This is a grid of 5 x 3 so that I can put the user's tile right in the center.
    offsets = [(-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-2, 0), (-1, 0), (0,0), (1,0), (2,0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2,1)]
    build_mosaic(main_tile, zoom, offsets)



if __name__ == "__main__":
    main()
