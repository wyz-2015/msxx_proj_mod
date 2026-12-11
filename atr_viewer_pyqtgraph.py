#!/usr/bin/env python3

import numpy as np
import sys
import json
from typing import IO
from pathlib import Path
import argparse
from PIL import Image

import PyQt6
import pyqtgraph as pg

shape_kbd_dict = {  # shape代号到局部直角坐标系一次曲线斜截式的映射表，及方向参数
    0x00: (-1 / 8, 8, "t1"),
    0x1f: (-1 / 8, 8, "t3"),
    0x01: (1 / 8, 7, "t1"),
    0x1e: (1 / 8, 7, "t3"),
    0x02: (1 / 8, 0, "t1"),
    0x1d: (1 / 8, 0, "t3"),
    0x03: (-1 / 8, 1, "t1"),
    0x1c: (-1 / 8, 1, "t3"),
    0x04: (-1 / 8, 7, "t1"),
    0x1b: (-1 / 8, 7, "t3"),
    0x05: (1 / 8, 6, "t1"),
    0x1a: (1 / 8, 6, "t3"),
    0x06: (1 / 8, 1, "t1"),
    0x19: (1 / 8, 1, "t3"),
    0x07: (-1 / 8, 2, "t1"),
    0x18: (-1 / 8, 2, "t3"),
    0x08: (-1 / 8, 6, "t1"),
    0x17: (-1 / 8, 6, "t3"),
    0x09: (1 / 8, 5, "t1"),
    0x16: (1 / 8, 5, "t3"),
    0x0a: (1 / 8, 2, "t1"),
    0x15: (1 / 8, 2, "t3"),
    0x0b: (-1 / 8, 3, "t1"),
    0x14: (-1 / 8, 3, "t3"),
    0x0c: (-1 / 8, 5, "t1"),
    0x13: (-1 / 8, 5, "t3"),
    0x0d: (1 / 8, 4, "t1"),
    0x12: (1 / 8, 4, "t3"),
    0x0e: (1 / 8, 3, "t1"),
    0x11: (1 / 8, 3, "t3"),
    0x0f: (-1 / 8, 4, "t1"),
    0x10: (-1 / 8, 4, "t3"),

    #####################

    # [0x20, 0x23]对应竖直线，不能用斜截表示

    #####################

    0x24: (-4, 8, "t1"),
    0x33: (-4, 8, "t3"),
    0x25: (4, -24, "t1"),
    0x32: (4, -24, "t3"),
    0x26: (4, 0, "t1"),
    0x31: (4, 0, "t3"),
    0x27: (-4, 32, "t1"),
    0x30: (-4, 32, "t3"),
    0x28: (-4, 16, "t1"),
    0x2f: (-4, 16, "t3"),
    0x29: (4, -16, "t1"),
    0x2e: (4, -16, "t3"),
    0x2a: (4, -8, "t1"),
    0x2d: (4, -8, "t3"),
    0x2b: (-4, 24, "t1"),
    0x2c: (-4, 24, "t3"),

    #####################

    0x34: (-2, 8, "t1"),
    0x3b: (-2, 8, "t3"),
    0x35: (2, -8, "t1"),
    0x3a: (2, -8, "t3"),
    0x36: (2, 0, "t1"),
    0x39: (2, 0, "t3"),
    0x37: (-2, 16, "t1"),
    0x38: (-2, 16, "t3"),

    #####################

    0x3c: (-1, 8, "t1"),
    0x3f: (-1, 8, "t3"),
    0x3d: (1, 0, "t1"),
    0x3e: (1, 0, "t3"),

    #####################

    0x40: (-1 / 2, 8, "t1"),
    0x47: (-1 / 2, 8, "t3"),
    0x41: (1 / 2, 4, "t1"),
    0x46: (1 / 2, 4, "t3"),
    0x42: (1 / 2, 0, "t1"),
    0x45: (1 / 2, 0, "t3"),
    0x43: (-1 / 2, 4, "t1"),
    0x44: (-1 / 2, 4, "t3"),

    #####################

    0x48: (-1 / 4, 8, "t1"),
    0x57: (-1 / 4, 8, "t3"),
    0x49: (1 / 4, 6, "t1"),
    0x56: (1 / 4, 6, "t3"),
    0x4a: (1 / 4, 0, "t1"),
    0x55: (1 / 4, 0, "t3"),
    0x4b: (-1 / 4, 2, "t1"),
    0x54: (-1 / 4, 2, "t3"),
    0x4c: (-1 / 4, 6, "t1"),
    0x53: (-1 / 4, 6, "t3"),
    0x4d: (1 / 4, 4, "t1"),
    0x52: (1 / 4, 4, "t3"),
    0x4e: (1 / 4, 2, "t1"),
    0x51: (1 / 4, 2, "t3"),
    0x4f: (-1 / 4, 4, "t1"),
    0x50: (-1 / 4, 4, "t3"),

    #####################
    # 0x58: None,
    0x59: (0, 8, "t1"),
    0x5a: (0, 0, "t3"),
    0x5b: (0, 4, None),
    0x5c: (0, 0, "t1")
    # 0x5d，实心矩形，没有一次方程
    # 0x5e，待测
    # 0x5f 待测
}


def split_info(n: np.uint16) -> dict:
    n = int(n)

    # shape = n & 0b11111111
    shape = (n + 0x58) & 0xff
    group = n >> 8 & 0b11111
    weight = n >> 14 & 0b11  # 权重

    return {"shape": shape, "group": group, "weight": weight}


def draw_8x8_block(px: int, py: int, destWin: pg.widgets.PlotWidget.PlotWidget, alpha: float, linewidth: float, pen: PyQt6.QtGui.QPen):
    X = np.array([0, 8])
    Y = np.array([0, 0])
    destWin.plot(X + px, Y + py, alpha=alpha, linewidth=linewidth, pen=pen)
    Y = np.array([8, 8])
    destWin.plot(X + px, Y + py, alpha=alpha, linewidth=linewidth, pen=pen)
    X = np.array([0, 0])
    Y = np.array([0, 8])
    destWin.plot(X + px, Y + py, alpha=alpha, linewidth=linewidth, pen=pen)
    X = np.array([8, 8])
    destWin.plot(X + px, Y + py, alpha=alpha, linewidth=linewidth, pen=pen)


def draw_8x8_grid(px: int, py: int, destWin: pg.widgets.PlotWidget.PlotWidget):
    """
    在坐标图中绘制8 * 8地形单元格
    """
    pen = pg.mkPen((0, 255, 255), width=0.25)
    draw_8x8_block(px, py, destWin, 0.5, 0.25, pen)


def draw_block(px: int, py: int, blockData: dict, destWin: pg.widgets.PlotWidget.PlotWidget):
    (X, Y) = ([], [])
    (k, b, d) = shape_kbd_dict[blockData["shape"]]
    for x in range(0, 8 + 1):
        # y = k * x + b
        y = ((-k * x + 8 - b) if (k != 0) else (8 - b))
        if (0 <= x <= 8 and 0 <= y <= 8):
            X.append(x + px)
            Y.append(y + py)

    if (len(X) > 1):
        (x1, x2) = (X[0], X[-1])
        (y1, y2) = (Y[0], Y[-1])

        x_ = (x1 + x2) / 2
        y_ = (y1 + y2) / 2

        X = [x1, x_, x2]
        Y = [y1, y_, y2]

    destWin.plot(X, Y, symbol=b)


def draw(data: np.ndarray, bgList: list):
    app = pg.mkQApp()
    win = pg.plot()
    print(win)

    (Y, X) = data.shape
    for y in range(Y):
        for x in range(X):
            data_dict = split_info(data[y, x])

            if (data_dict["shape"] in shape_kbd_dict
               or
               data_dict["shape"] in range(0x20, 0x23 + 1)
               or
               data_dict["shape"] in (0x58, 0x5d, 0x5e, 0x5f)):
                if (data_dict["shape"] == 0x58):  # 空气格
                    continue

                (px, py) = (8 * x, 8 * y)
                # win.plot([px], [py], symbol='o')
                draw_8x8_grid(px, py, win)

                if (data_dict["shape"] in shape_kbd_dict):
                    draw_block(px, py, data_dict, win)

                elif (data_dict["shape"] in range(0x20, 0x23 + 1)):  # 竖直线条
                    match (data_dict["shape"]):
                        case 0x20 | 0x23:
                            X1 = np.array([0, 0, 0])
                            Y1 = np.array([0, 4, 8])
                            win.plot(
                                X1 + px, Y1 + py, symbol=("t3" if (data_dict["shape"] == 0x20) else "t2"))
                        case 0x21 | 0x22:
                            X1 = np.array([8, 8, 8])
                            Y1 = np.array([0, 4, 8])
                            win.plot(
                                X1 + px, Y1 + py, symbol=("t3" if (data_dict["shape"] == 0x20) else "t2"))

                elif (data_dict["shape"] in (0x5d, 0x5e, 0x5f)):
                    pen = None
                    match (data_dict["shape"]):
                        case 0x5d:
                            pen = pg.mkPen((255, 255, 255), width=1)
                        case 0x5e:
                            pen = pg.mkPen((255, 255, 0), width=1)
                        case 0x5f:
                            pen = pg.mkPen((255, 0, 255), width=1)

                    draw_8x8_block(py, py, win, 1, 1, pen)

    win.showGrid(x=True, y=True, alpha=0.5)

    ###############
    # 背景图
    for imgPath in bgList:
        img = Image.open(imgPath)
        (imgW, imgH) = img.size
        imgData = np.array(img.get_flattened_data()).reshape(imgH, imgW, 4)
        imgData = np.rot90(imgData, k=1)

        imgItem = pg.ImageItem(imgData)
        # imgItem.setPos(0, Y * 8 + 8)
        imgItem.setOpacity(0.5)
        imgItem.setZValue(-1)

        img.close()

        win.addItem(imgItem)

    pg.exec()


def calc_map_geo(colOffset_relative: list, colOffset_set_list: list, colData: np.ndarray) -> np.ndarray:
    colOffset_set_list_dict = {
        colOffset_set_list[i]: i for i in range(len(colOffset_set_list))}

    row_colIndex = [colOffset_set_list_dict[i + colOffset_relative[i]]
                    for i in range(len(colOffset_relative))]
    print(row_colIndex)

    width = len(colOffset_relative)
    height = colData.shape[0]
    mapGeo = np.zeros(width * height, dtype=np.uint16).reshape(height, width)

    for x in range(width):
        mapGeo[:, x] = colData[:, row_colIndex[x]]

    print(mapGeo, mapGeo.shape)

    return mapGeo


def read(atrFile: IO[bytes], bgList: list):
    colCount = np.fromfile(atrFile, dtype=np.uint16, count=1)[0]
    atrFile.seek(0, 0)

    colOffset_relative = np.fromfile(
        atrFile, dtype=np.uint16, count=colCount).tolist()  # 相对偏移
    print(colOffset_relative)

    colOffset_set_list = sorted(
        set(i + colOffset_relative[i] for i in range(len(colOffset_relative))))
    print(colOffset_set_list)

    colData = None
    if (len(colOffset_set_list) == 1):
        colData = np.fromfile(atrFile, dtype=np.uint16).T
    else:
        height = colOffset_set_list[1] - colOffset_set_list[0]
        colData = np.fromfile(atrFile, dtype=np.uint16).reshape((-1, height)).T
    colData = np.flipud(colData)  # 上下颠倒

    print(colData, colData.shape)

    mapGeo = calc_map_geo(colOffset_relative, colOffset_set_list, colData)

    draw(mapGeo, bgList)


def main():
    cmdParser = argparse.ArgumentParser(description="Atr预览器")
    cmdParser.add_argument("atrFilePath", type=Path, help="Atr文件路径")
    cmdParser.add_argument("-b", "--bg", help="背景参考图", action="extend",
                           nargs="+", required=False, dest="bgList", type=Path, default=[])
    args = cmdParser.parse_args()

    atrFile = open(args.atrFilePath, "rb")

    read(atrFile, args.bgList)

    atrFile.close()


if (__name__ == "__main__"):
    sys.exit(main())
