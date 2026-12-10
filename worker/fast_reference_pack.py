"""Derive a bounded fast preset from reviewed product photos without cropping."""
from io import BytesIO
import hashlib
from PIL import Image, ImageOps

def compact_reference(raw: bytes, size: int = 384) -> tuple[bytes, dict]:
    if size not in (384, 512):
        raise ValueError("Fast reference sizes are 384 or 512 pixels")
    with Image.open(BytesIO(raw)) as original:
        if original.width * original.height > 30_000_000:
            raise ValueError("Reference image is too large")
        oriented = ImageOps.exif_transpose(original).convert("RGBA")
        oriented.thumbnail((size, size), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (size, size), (247, 247, 247))
        canvas.paste(oriented, ((size-oriented.width)//2, (size-oriented.height)//2), oriented)
        result = BytesIO()
        canvas.save(result, format="JPEG", quality=92, optimize=True, subsampling=0)
    data = result.getvalue()
    return data, {"width": size, "height": size, "sha256": hashlib.sha256(data).hexdigest(),
                  "derivedFromSHA256": hashlib.sha256(raw).hexdigest()}
