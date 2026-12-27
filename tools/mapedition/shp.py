"""PNG sheets and cameos of the mod to SHP(TD): stock RA cannot load PNG sprites."""
import struct
from pathlib import Path

from PIL import Image


def lcw(data):
    """LCW using only the literal and fill commands."""
    out, literal, i = bytearray(), bytearray(), 0

    def flush():
        for at in range(0, len(literal), 63):
            chunk = literal[at:at + 63]
            out.append(0x80 | len(chunk))
            out.extend(chunk)
        literal.clear()

    while i < len(data):
        run = 1
        while i + run < len(data) and data[i + run] == data[i] and run < 0xFFFF:
            run += 1
        if run > 4:
            flush()
            out.extend(struct.pack("<BHB", 0xFE, run, data[i]))
        else:
            literal.extend(data[i:i + run])
        i += run
    flush()
    out.append(0x80)
    return bytes(out)


def shp(width, height, frames):
    body = [lcw(f) for f in frames]
    offset = 14 + 8 * (len(frames) + 2)
    headers = bytearray()
    for chunk in body:
        headers += struct.pack("<IHH", offset | 0x80 << 24, 0, 0)
        offset += len(chunk)
    headers += struct.pack("<IHH", offset, 0, 0) + bytes(8)
    return struct.pack("<HHHHHI", len(frames), 0, 0, width, height, 0) + bytes(headers) + b"".join(body)


class Converter:
    def __init__(self, palette_path):
        raw = Path(palette_path).read_bytes()
        self.palette = [tuple(min(255, v * 4) for v in raw[i * 3:i * 3 + 3]) for i in range(256)]
        # No transparency, shadow, player-colour or cycling slots for true-colour art.
        self.usable = [i for i in range(5, 256) if not 80 <= i < 112]
        self.cache = {}

    def nearest(self, rgb):
        if rgb not in self.cache:
            self.cache[rgb] = min(self.usable, key=lambda i: sum((a - b) ** 2 for a, b in zip(self.palette[i], rgb)))
        return self.cache[rgb]

    def indexed(self, image):
        data = bytes(self.nearest(p[:3]) if p[3] >= 128 else 0 for p in image.convert("RGBA").getdata())
        return shp(image.width, image.height, [data])

    def convert(self, path):
        image = Image.open(path)
        # Indexed sheets already hold game palette indices.
        if image.mode != "P":
            return self.indexed(image)
        fw, fh = (int(v) for v in image.info.get("FrameSize", f"{image.width},{image.height}").split(","))
        columns = image.width // fw
        count = int(image.info.get("FrameAmount", columns * (image.height // fh)))
        frames = [image.crop((i % columns * fw, i // columns * fh, i % columns * fw + fw,
                              i // columns * fh + fh)).tobytes() for i in range(count)]
        return shp(fw, fh, frames)
