import struct
from pathlib import Path


ROOT = Path(__file__).parent
COLORS = {
    "free": (105, 88, 220),
    "professional": (51, 125, 216),
    "secure": (34, 157, 132),
    "enterprise": (201, 145, 44),
}


def make_icon(path: Path, color: tuple[int, int, int]) -> None:
    size = 64
    pixels = bytearray()
    mask = bytearray(((size + 31) // 32) * 4 * size)
    stride = ((size * 32 + 31) // 32) * 4
    for y in range(size - 1, -1, -1):
        for x in range(size):
            dx, dy = x - 31.5, y - 31.5
            inside = dx * dx + dy * dy <= 30.5 * 30.5
            on_z = (
                17 <= y <= 23 and 18 <= x <= 46
                or 40 <= y <= 46 and 18 <= x <= 46
                or 24 <= y <= 39 and 18 + (y - 24) <= x <= 23 + (y - 24)
            )
            if not inside:
                pixels.extend((0, 0, 0, 0))
            elif on_z:
                pixels.extend((255, 255, 255, 255))
            else:
                pixels.extend((color[2], color[1], color[0], 255))
        row_offset = (size - 1 - y) * (size // 8)
        for x in range(size):
            if x < 3 or x >= size - 3 or y < 3 or y >= size - 3:
                mask[row_offset + x // 8] |= 1 << (7 - x % 8)

    header = struct.pack(
        "<IIIHHIIIIII",
        40,
        size,
        size * 2,
        1,
        32,
        0,
        len(pixels),
        0,
        0,
        0,
        0,
    )
    bitmap = header + pixels + mask
    icon_directory = struct.pack("<HHH", 0, 1, 1)
    icon_entry = struct.pack(
        "<BBBBHHII", size, size, 0, 0, 1, 32, len(bitmap), 22
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(icon_directory + icon_entry + bitmap)


for edition, color in COLORS.items():
    make_icon(ROOT / "icons" / f"{edition}.ico", color)
