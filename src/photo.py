"""Photo ko Instagram size mein laana, roshni badalna, dukaan ka naam likhna.
Jewellery ka design kabhi nahi badalta: sirf roshni, rang ki taizi aur zoom."""

import io
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

try:  # iPhone ki HEIC photos
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

W, H = 1080, 1350  # Instagram feed ka behtareen size (4:5)


def open_image(data):
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            return bg
        return im.convert("RGB")


def adjust(img, b=1.0, c=1.0, s=1.0, sh=1.0):
    if b != 1.0:
        img = ImageEnhance.Brightness(img).enhance(b)
    if c != 1.0:
        img = ImageEnhance.Contrast(img).enhance(c)
    if s != 1.0:
        img = ImageEnhance.Color(img).enhance(s)
    if sh != 1.0:
        img = ImageEnhance.Sharpness(img).enhance(sh)
    return img


def warmth(img, amount):
    r, g, b = img.split()
    r = r.point(lambda v: min(255, int(v * (1 + amount))))
    b = b.point(lambda v: min(255, int(v * (1 - amount))))
    return Image.merge("RGB", (r, g, b))


def zoom(img, factor, dx=0.5, dy=0.5):
    w, h = img.size
    cw, ch = int(w / factor), int(h / factor)
    left, top = int((w - cw) * dx), int((h - ch) * dy)
    return img.crop((left, top, left + cw, top + ch)).resize((w, h), Image.LANCZOS)


def vignette(img, strength):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse(
        (int(-w * 0.15), int(-h * 0.15), int(w * 1.15), int(h * 1.15)), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(min(w, h) * 0.18))
    return Image.composite(img, ImageEnhance.Brightness(img).enhance(1 - strength), mask)


def glow(img):
    soft = img.filter(ImageFilter.GaussianBlur(max(2, min(img.size) // 150)))
    return ImageEnhance.Brightness(Image.blend(img, soft, 0.25)).enhance(1.05)


def fresh(img):
    """Nayi photo: bas halki si safai."""
    return adjust(img, sh=1.1)


# Purani photo ki nayi look. Hissa 3 mein yahan AI background bhi aayega.
LOOKS = [
    ("Garam roshni", lambda im: adjust(warmth(im, 0.04), b=1.05, s=1.06)),
    ("Saaf thandi roshni", lambda im: adjust(warmth(im, -0.03), b=1.07, c=1.05)),
    ("Close-up", lambda im: adjust(zoom(im, 1.15), sh=1.25)),
    ("Soft glow", glow),
    ("Gehre rang", lambda im: vignette(adjust(im, c=1.08, s=1.10), 0.25)),
    ("Roshan aur halka", lambda im: adjust(im, b=1.10, c=0.96)),
    ("Focus", lambda im: vignette(zoom(im, 1.08, 0.5, 0.45), 0.3)),
]


def fit_canvas(img):
    """1080x1350 mein laata hai. Jewellery kabhi nahi katti; zaroorat ho to peeche blur."""
    ratio = img.width / img.height
    if 0.72 <= ratio <= 0.88:
        return ImageOps.fit(img, (W, H), Image.LANCZOS)
    bg = ImageOps.fit(img, (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = ImageEnhance.Brightness(bg).enhance(0.85)
    fg = ImageOps.contain(img, (W, H), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    return bg


def _font(size):
    candidates = [
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "seguisb.ttf",
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "segoeui.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def add_shop_name(img, text):
    font = _font(34)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    box = d.textbbox((0, 0), text, font=font)
    x = img.width - (box[2] - box[0]) - 32 - box[0]
    y = img.height - (box[3] - box[1]) - 36 - box[1]
    d.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, 90))
    d.text((x, y), text, font=font, fill=(255, 255, 255, 190))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def make_post_image(data, look_index=None, shop_name=""):
    """Photo ke bytes -> (post ke JPEG bytes, look ka naam ya None)."""
    img = open_image(data)
    look_name = None
    if look_index is None:
        img = fresh(img)
    else:
        look_name, effect = LOOKS[look_index % len(LOOKS)]
        img = effect(img)
    out = fit_canvas(img)
    if shop_name:
        out = add_shop_name(out, shop_name)
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=92, optimize=True)
    return buf.getvalue(), look_name
