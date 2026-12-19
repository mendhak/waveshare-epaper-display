from math import asinh, floor, tan, radians, pi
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
    location_lat = config["weather"].get("latitude", "51.5077")
    location_long = config["weather"].get("longitude", "-0.1277")
    zoom = config["privacy"].get("map").get("zoom", 13)

    main_tile = lat_long_to_tile(location_lat, location_long, zoom)
    # This is a grid of 5 x 3 so that I can put the user's tile right in the center.
    offsets = [(-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-2, 0), (-1, 0), (0,0), (1,0), (2,0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2,1)]
    build_mosaic(main_tile, zoom, offsets)



if __name__ == "__main__":
    main()
