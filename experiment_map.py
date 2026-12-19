from math import asinh, floor, tan, radians, pi
import os
import logging
import requests
from scripts.utility import is_stale, configure_locale, configure_logging
import time

configure_locale()
configure_logging()

def download_tile(tile_x, tile_y, zoom):
    """
    Fetch an OSM raster tile to data/cache_tiles/. Cache it aggressively.
    Return local path or no?
    """
    headers = {
        "User-Agent": "waveshare-epaper-dashboard/1.0 (personal project; your-email@example.com)"
    }
    tile_cache_dir = "data/cache_tiles"
    tile_ttl = 7 * 24 * 60 * 60  # 7 days in seconds
    cache_file = os.path.join(tile_cache_dir, str(zoom), str(tile_x), "{}.png".format(tile_y))
    url = "https://tile.openstreetmap.org/{}/{}/{}.png".format(zoom, tile_x, tile_y)
    logging.debug("Fetching tile from URL: {}".format(url))

    if is_stale(cache_file, tile_ttl):
        logging.info("Tile stale or missing: {} - fetching".format(url))
        try:
            # deliberately sleep 3s, take measure to avoid overloading OSM servers.
            time.sleep(3)

            # response = requests.get(url, headers=headers)
            # response.raise_for_status()
            # os.makedirs(os.path.dirname(cache_file), exist_ok=True)
            # with open(cache_file, 'wb') as tile_file:
            #     tile_file.write(response.content)
            pass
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


latitude  = 51.50805
longitude = -0.12816
zoom = 13

main_tile = lat_long_to_tile(latitude, longitude, zoom)
osm_format = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
# This is a grid of 5 x 3 so that I can put the user's location right in the center.
offsets = [(-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-2, 0), (-1, 0), (0,0), (1,0), (2,0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2,1)]

for dx, dy in offsets:
    tile_x = main_tile["tile_x"] + dx
    tile_y = main_tile["tile_y"] + dy
    if tile_x < 0 or tile_y < 0 or tile_x >= main_tile["tiles_per_side"] or tile_y >= main_tile["tiles_per_side"]:
        continue
    # print(osm_format.format(z=zoom, x=tile_x, y=tile_y))
    download_tile(tile_x, tile_y, zoom)

