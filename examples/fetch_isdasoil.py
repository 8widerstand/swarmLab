from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform
from rasterio.windows import Window

URL = "/vsicurl/https://isdasoil.s3.amazonaws.com/soil_data/carbon_organic/carbon_organic.tif"
LON, LAT = 38.50, 9.06
SIZE = 60
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "isdasoil_ethiopia_raw.npy"


def main():
    with rasterio.open(URL) as src:
        print(src.crs, src.count, src.shape, src.nodata)
        xs, ys = transform("EPSG:4326", "EPSG:3857", [LON], [LAT])
        row, col = src.index(xs[0], ys[0])
        print(row, col)
        window = Window(col - SIZE // 2, row - SIZE // 2, SIZE, SIZE)
        raw = src.read(1, window=window)
        print(raw.shape, raw.dtype, raw.min(), raw.max(), (raw == src.nodata).sum())
        if (raw == src.nodata).any():
            raise ValueError("The window contains pixels without data; choose another LON, LAT")
    DATA_PATH.parent.mkdir(exist_ok=True)
    np.save(DATA_PATH, raw)


if __name__ == "__main__":
    main()
