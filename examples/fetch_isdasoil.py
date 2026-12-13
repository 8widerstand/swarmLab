import rasterio
import numpy as np

from rasterio.warp import transform
from rasterio.windows import Window
from pathlib import Path


URL = "/vsicurl/https://isdasoil.s3.amazonaws.com/soil_data/carbon_organic/carbon_organic.tif"

def main():
    with rasterio.open(URL) as src:
        print(src.crs, src.count, src.shape, src.nodata)

        LON, LAT = 38.50, 9.06
        xs, ys = transform("EPSG:4326", "EPSG:3857", [LON], [LAT])
        row, col = src.index(xs[0], ys[0])
        print(row, col)

        SIZE = 200
        window = Window(col - SIZE // 2, row - SIZE // 2, SIZE, SIZE)
        raw = src.read(1, window=window)
        print(raw.shape, raw.dtype, raw.min(), raw.max(), (raw == src.nodata).sum())

        DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "isdasoil_ethiopia_raw.npy"
        DATA_PATH.parent.mkdir(exist_ok=True)
        np.save(DATA_PATH, raw)


if __name__ == "__main__":
    main()