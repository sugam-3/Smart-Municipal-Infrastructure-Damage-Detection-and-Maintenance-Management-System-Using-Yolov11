"""Creates plain placeholder pictures for sample data, with no extra library."""
import struct
import zlib


def placeholder_png(width, height, box):
    """A grey PNG with one darker rectangle at box = (x1, y1, x2, y2)."""
    x1, y1, x2, y2 = box
    plain = b"\x00" + bytes([190]) * width  # 0 = no PNG row filter
    marked = b"\x00" + bytes([190]) * x1 + bytes([90]) * (x2 - x1)
    marked += bytes([190]) * (width - x2)
    rows = b"".join(marked if y1 <= y < y2 else plain for y in range(height))

    def chunk(kind, data):
        checksum = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)  # 8-bit grey
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )
