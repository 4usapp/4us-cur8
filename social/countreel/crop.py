import io, numpy as np
from PIL import Image
def screenshot_crop(data):
    """Radha 12/26: phone screenshots (Instagram, Eventbrite...) keep only the flyer/photo block.
    Returns (bytes, note). note='text-only' means there is no picture block worth showing."""
    im = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = im.size
    if h / w < 1.9:                       # not phone-screenshot shaped: leave real flyers alone
        return data, ""
    a = np.asarray(im.resize((200, int(200 * h / w))), dtype=np.int16)
    rows = a.std(axis=(1, 2)) + np.abs(np.diff(a, axis=1)).mean(axis=(1, 2))
    busy = rows > 18
    runs, start, gap = [], None, 0
    for y, b in enumerate(busy):
        if b:
            if start is None: start = y
            gap = 0; end = y
        elif start is not None:
            gap += 1
            if gap > 2: runs.append((start, end)); start = None
    if start is not None: runs.append((start, end))
    if not runs: return data, "text-only"
    s, e = max(runs, key=lambda r: r[1] - r[0])
    H = a.shape[0]
    if (e - s) < 0.25 * H: return data, "text-only"
    if (e - s) > 0.9 * H: return data, ""
    k = h / H
    y0, y1 = int(s * k), int((e + 1) * k)
    col = a[s:e+1]
    cb = (col.std(axis=(0, 2)) + np.abs(np.diff(col, axis=0)).mean(axis=(0, 2))) > 18
    xs = np.where(cb)[0]
    x0, x1 = (int(xs[0] * w / 200), int((xs[-1] + 1) * w / 200)) if len(xs) else (0, w)
    out = im.crop((x0, y0, x1, y1)); buf = io.BytesIO(); out.save(buf, "JPEG", quality=92)
    return buf.getvalue(), "cropped"
if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        d, n = screenshot_crop(open(f, "rb").read()); print(f, n)
        open(f.replace("src", "crop"), "wb").write(d)
