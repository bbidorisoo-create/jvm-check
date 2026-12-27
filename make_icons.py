#!/usr/bin/env python3
"""JVM CHECK PWA 아이콘 생성 스크립트.

`icon-source.png`(1024x1024, 블루→민트 그라데이션 둥근 사각형 + 흰색 J + 초록 체크 배지)에서
모서리까지 그라데이션이 이어지는 풀블리드 아이콘을 만들어 `icons/`에 저장합니다.

사용법:
    python3 make_icons.py [원본 PNG 경로]

생성 파일:
    icons/icon-192.png            (192x192, purpose any)
    icons/icon-512.png            (512x512, purpose any)
    icons/icon-180.png            (180x180, apple-touch-icon)
    icons/icon-512-maskable.png   (512x512, purpose maskable — 내용을 안전 영역 안으로 축소)
"""
import sys
import pathlib

import cv2
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "icon-source.png"
OUT = HERE / "icons"
OUT.mkdir(exist_ok=True)


def full_bleed_master(src_rgb: np.ndarray) -> np.ndarray:
    """둥근 모서리 바깥의 흰색 영역을 주변 그라데이션으로 이어 채운 1024 풀블리드 이미지."""
    h, w = src_rgb.shape[:2]
    white = (src_rgb.min(axis=2) > 232).astype(np.uint8) * 255
    # 둥근 모서리 바깥의 흰색 배경만 고릅니다(안쪽 흰색 J·체크 표시는 건드리지 않음).
    # 네 모서리에서 흰색 영역을 flood fill로 이어 붙여 바깥 영역을 판별합니다.
    ff = white.copy()
    pad = np.zeros((h + 2, w + 2), np.uint8)
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if ff[seed[1], seed[0]] == 255:
            cv2.floodFill(ff, pad, seed, 128)
    outside = (ff == 128).astype(np.uint8) * 255
    # 흰색 가장자리의 안티에일리어싱까지 포함하도록 살짝 넓힘
    kernel = np.ones((7, 7), np.uint8)
    outside = cv2.dilate(outside, kernel, iterations=1)
    bgr = cv2.cvtColor(src_rgb, cv2.COLOR_RGB2BGR)
    filled = cv2.inpaint(bgr, outside, 40, cv2.INPAINT_TELEA)
    filled = cv2.cvtColor(filled, cv2.COLOR_BGR2RGB)
    return filled


def resize_png(img: Image.Image, size: int, path: pathlib.Path) -> None:
    out = img.resize((size, size), Image.LANCZOS)
    out.save(path, "PNG", optimize=True)
    print("wrote", path.relative_to(HERE), out.size)


def make_maskable(master: Image.Image, scale: float = 0.80) -> Image.Image:
    """아이콘 내용을 scale 배로 줄여 가운데 두고, 바깥 여백은 가장자리 색을 이어 채운 maskable 마스터(1024)."""
    S = master.size[0]
    inner = int(round(S * scale))
    off = (S - inner) // 2
    scaled = np.array(master.resize((inner, inner), Image.LANCZOS))

    canvas = np.zeros((S, S, 3), np.uint8)
    canvas[off:off + inner, off:off + inner] = scaled
    ring = np.full((S, S), 255, np.uint8)
    ring[off:off + inner, off:off + inner] = 0

    # 바깥 여백은 안쪽 아이콘 가장자리 색에서 이어지도록 inpaint로 채움
    bgr = cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR)
    filled = cv2.inpaint(bgr, ring, 60, cv2.INPAINT_TELEA)
    filled = cv2.cvtColor(filled, cv2.COLOR_BGR2RGB)
    return Image.fromarray(filled, "RGB")


def main() -> int:
    if not SRC.exists():
        print("원본 아이콘을 찾지 못했습니다:", SRC)
        return 1
    src = Image.open(SRC).convert("RGB")
    if src.size != (1024, 1024):
        src = src.resize((1024, 1024), Image.LANCZOS)
    master_arr = full_bleed_master(np.array(src))
    master = Image.fromarray(master_arr, "RGB")

    resize_png(master, 512, OUT / "icon-512.png")
    resize_png(master, 192, OUT / "icon-192.png")
    resize_png(master, 180, OUT / "icon-180.png")

    maskable = make_maskable(master, 0.80)
    resize_png(maskable, 512, OUT / "icon-512-maskable.png")

    # 미리보기용 1024 마스터 저장(.gitignore 대상)
    master.save(HERE / "icon-1024.png", "PNG", optimize=True)
    print("wrote icon-1024.png (master preview, not deployed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
