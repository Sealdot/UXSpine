"""Measure the visible bounds of an isolated mark in an opaque screenshot region."""
import argparse
import json


def measure(image, box, bg, delta):
    left, top, right, bottom = box
    if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
        raise ValueError("box 必须位于原图内且宽高为正")
    if not (1 <= delta <= 255 and all(0 <= v <= 255 for v in bg)):
        raise ValueError("delta 取 1–255，背景通道取 0–255")
    if getattr(image, "n_frames", 1) != 1 or image.getexif().get(274, 1) != 1:
        raise ValueError("请使用单帧、方向正常的原图")
    from PIL import Image, ImageChops
    roi = image.crop(box).convert("RGBA")
    if roi.getchannel("A").getextrema()[0] != 255:
        raise ValueError("区域有透明像素，需在实际合成画面测量")
    diff = ImageChops.difference(roi.convert("RGB"), Image.new("RGB", roi.size, tuple(bg)))
    bounds = diff.point([int(i >= delta) * 255 for i in range(256)] * 3).getbbox()
    if not bounds:
        raise ValueError("未找到前景，请复核区域、背景和阈值")
    x, y, u, v = bounds
    return dict(size_px=image.size, box_px=box, bg=bg, delta=delta,
                bounds_px=[left+x, top+y, left+u, top+v],
                center_px=[left+(x+u)/2, top+(y+v)/2],
                touches_edge=x == 0 or y == 0 or u == roi.width or v == roi.height)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("--box", nargs=4, required=True, type=int)
    parser.add_argument("--bg", nargs=3, required=True, type=int)
    parser.add_argument("--delta", type=int, required=True)
    args = parser.parse_args()
    try:
        from PIL import Image
    except ImportError:
        parser.error("缺少可选依赖 Pillow，可按视觉审阅指南手工测量")
    try:
        with Image.open(args.image, formats=("PNG", "JPEG")) as image:
            print(json.dumps(measure(image, args.box, args.bg, args.delta)))
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
