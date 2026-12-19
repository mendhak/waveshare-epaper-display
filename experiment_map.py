from math import asinh, floor, tan, radians, pi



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
    print(osm_format.format(z=zoom, x=tile_x, y=tile_y))

