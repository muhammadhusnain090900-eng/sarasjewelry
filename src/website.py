"""Website (catalog) banana: Drive ki photos se ek saaf, professional dukaan.

  python -m src.website                    Drive ki photos se site/ folder banao
  python -m src.website --local FOLDER     computer ke folder se (preview ke liye)
  python -m src.website --local FOLDER --name "Test Dukaan"   naam ke baghair preview
"""

import argparse
import hashlib
import re
import shutil
import sys
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote

from PIL import Image

from . import photo
from .captions import is_ready, parse_name
from .config import ROOT, TZ, load_local_secrets, load_settings, secret
from .sources import DriveSource, LocalSource

SITE_DIR = ROOT / "site"
ASSETS = Path(__file__).resolve().parent / "site_assets"
IMG_W, IMG_H = 720, 900

WA_ICON = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22'
           'l5-1.3A10 10 0 1 0 12 2zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1'
           'c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.4.1-.2 0-.3 '
           '0-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5'
           ' 4c1.7.7 2.4.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></svg>')


def e(text):
    return escape(str(text), quote=True)


def wa_number(raw):
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("0"):
        digits = "92" + digits[1:]
    return digits


def wa_link(number, text):
    return f"https://wa.me/{number}?text={quote(text)}" if number else "#"


def product_code(category, photo_id):
    letters = re.sub(r"[^A-Za-z]", "", category)[:2].upper() or "HM"
    return f"{letters}-{hashlib.md5(photo_id.encode()).hexdigest()[:4].upper()}"


def collect(source, settings, img_dir):
    """Har photo ek product. Nayi photos pehle."""
    library = source.list(settings)
    products = []
    for category, photos in library.items():
        for p in sorted(photos, key=lambda x: (x.created, x.name), reverse=True):
            code = product_code(category, p.id)
            try:
                img = photo.fit_canvas(photo.open_image(source.read(p))).resize((IMG_W, IMG_H), Image.LANCZOS)
            except Exception as err:
                print(f"  ! '{p.name}' khul nahi saki, chhor di ({err})")
                continue
            img.save(img_dir / f"{code}.jpg", "JPEG", quality=82, optimize=True, progressive=True)
            name, price = parse_name(p.name)
            products.append({
                "code": code, "category": category, "name": name or f"Handmade {category}",
                "price": price, "ready": is_ready(p.name), "img": f"img/{code}.jpg"})
    return products, [c for c in library if any(x["category"] == c for x in products)]


def order_text(prod):
    lines = ["Assalam o Alaikum! Mujhe ye order karna hai:", prod["name"], f"Code: {prod['code']}"]
    if prod["price"]:
        lines.append(f"Price: Rs {prod['price']:,}")
    lines.append("Rang / tafseel: ")
    return "\n".join(lines)


def render(products, categories, settings, shop):
    site, days = settings["website"], settings["banane_ke_din"]
    num = wa_number(settings["whatsapp_number"])
    wa_hello = wa_link(num, f"Assalam o Alaikum! {shop} ke baare mein poochna tha.")
    tagline = site["tagline"]
    year = datetime.now(TZ).year

    cards = []
    for p in products:
        price = f"Rs {p['price']:,}" if p["price"] else "Qeemat WhatsApp par"
        making = "Tayyar hai, foran bhej denge" if p["ready"] else f"Order par haath se banega: {days} din"
        badge = ('<span class="badge ready">Tayyar hai</span>' if p["ready"]
                 else f'<span class="badge">{e(days)} din mein tayyar</span>')
        wa = wa_link(num, order_text(p))
        cards.append(f"""
      <article class="card" data-cat="{e(p['category'])}" data-name="{e(p['name'])}" data-price="{e(price)}"
               data-making="{e(making)}" data-code="{e(p['code'])}" data-img="{e(p['img'])}" data-wa="{e(wa)}">
        <button class="card-img" type="button" aria-label="Bari photo: {e(p['name'])}">
          <img src="{e(p['img'])}" alt="{e(p['name'])}" width="{IMG_W}" height="{IMG_H}" loading="lazy">
          {badge}
        </button>
        <div class="card-body">
          <h3>{e(p['name'])}</h3>
          <div class="card-meta">
            <p class="cat">{e(p['category'])}</p>
            <p class="price{'' if p['price'] else ' ask'}">{e(price)}</p>
          </div>
          <a class="btn btn-line" href="{e(wa)}" target="_blank" rel="noopener">{WA_ICON} Order karein</a>
        </div>
      </article>""")

    chips = ""
    if len(categories) > 1:
        chips = '<div class="chips" role="group" aria-label="Qisam chunein">' + \
            '<button class="chip" type="button" data-cat="all" aria-pressed="true">Sab</button>' + \
            "".join(f'<button class="chip" type="button" data-cat="{e(c)}" aria-pressed="false">{e(c)}</button>'
                    for c in categories) + "</div>"

    hero_imgs = []
    for c in categories:  # har qisam se ek, phir baqi
        first = next((p for p in products if p["category"] == c), None)
        if first:
            hero_imgs.append(first)
    hero_imgs += [p for p in products if p not in hero_imgs]

    # 21st "Centered Hero with Image Fan": beech wali photo upar, dono taraf tirchi
    fan_pick = hero_imgs[:3]
    fan_order = [fan_pick[1], fan_pick[0], fan_pick[2]] if len(fan_pick) == 3 else fan_pick
    fan_slots = ["left", "mid", "right"] if len(fan_order) == 3 else ["mid", "right"][:len(fan_order)]
    hero_fan = "".join(
        f'<div class="fan-card fan-{slot}"><img src="{e(p["img"])}" alt="{e(p["name"])}" decoding="async"></div>'
        for slot, p in zip(fan_slots, fan_order))

    head, sep, tail = tagline.partition(",")
    if sep and tail.strip():
        words = tail.split()
        lead_words, glow = " ".join(words[:-2]), " ".join(words[-2:])
        title_html = (f'{e(head)},<br>{e(lead_words) + " " if lead_words else ""}'
                      f'<span class="glow">{e(glow)}</span>')
    else:
        title_html = e(tagline)

    # 21st "Shop by Category Grid": har qisam ka bara photo dabba
    shop_cats = ""
    if len(categories) > 1:
        n = len(categories)
        cols = 3 if n >= 5 else 4 if n % 4 == 0 else 3 if n % 3 == 0 else 2
        tiles = []
        for c in categories:
            items = [p for p in products if p["category"] == c]
            tiles.append(
                f'<a class="cat-tile" href="#collection" data-go="{e(c)}">'
                f'<img src="{e(items[0]["img"])}" alt="{e(c)}" loading="lazy">'
                f'<span class="cat-info"><b>{e(c)}</b>'
                f'<span>{len(items)} design{"s" if len(items) != 1 else ""} <i aria-hidden="true">&rarr;</i></span>'
                f'</span></a>')
        shop_cats = f"""
<section class="block shop-cats" id="qisamein">
  <div class="wrap">
    <div class="center-head">
      <span class="pill">Shop by category</span>
      <h2>Qisam chunein</h2>
      <p class="sub">Jis qisam par click karein, neeche sirf wohi designs nazar aayenge.</p>
    </div>
    <div class="cat-grid cols-{cols}">{"".join(tiles)}</div>
  </div>
</section>"""

    social = "".join(f'<a href="{e(url)}" target="_blank" rel="noopener">{label}</a>'
                     for label, url in (("Instagram", site["instagram"]), ("Facebook", site["facebook"])) if url)
    og_image = ""
    if site["link"] and products:
        og_image = f'<meta property="og:image" content="{e(site["link"].rstrip("/") + "/" + hero_imgs[0]["img"])}">'

    faq = [
        ("Order ke baad kitne din lagte hain?",
         f"Har piece order par haath se banta hai, is mein {days} din lagte hain. Phir courier 2-3 din mein ghar pohancha deta hai. "
         "Jis cheez par 'Tayyar hai' likha ho, wo foran bhej di jaati hai."),
        ("Advance kyun lete hain?",
         (site["advance"] + " ").strip() + " Kyunke har piece khaas aap ke liye banaya jata hai."),
        ("Kya rang badal sakte hain?",
         "Ji haan, zyada tar designs aap ki pasand ke rang mein ban jaate hain. Order karte waqt WhatsApp par bata dein."),
        ("Delivery charges kitne hain?",
         site["delivery_charges"] or "Order par sheher ke hisaab se bata diye jaate hain."),
    ]
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)

    grid = "".join(cards) if cards else '<p class="empty">Nayi collection jald aa rahi hai.</p>'
    about = site["about"] or "Har cheez ghar par, haathon se banti hai."

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(shop)} | {e(tagline)}</title>
<meta name="description" content="{e(shop)}: {e(tagline)}. Order par haath se bani cheezein, WhatsApp par order.">
<meta property="og:title" content="{e(shop)}">
<meta property="og:description" content="{e(tagline)}">
{og_image}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Jost:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="top">
  <div class="wrap">
    <a class="brand" href="#">{e(shop)}</a>
    <nav aria-label="Menu">
      <a href="#collection">Collection</a>
      <a href="#order">Order kaise karein</a>
      <a href="#sawal">Sawal jawab</a>
    </nav>
    <a class="btn btn-small btn-wa" href="{e(wa_hello)}" target="_blank" rel="noopener">{WA_ICON} WhatsApp</a>
  </div>
</header>

<main>
<section class="hero">
  <div class="wrap">
    <div class="hero-text">
      <p class="eyebrow">Handmade in Pakistan</p>
      <h1>{title_html}</h1>
      <p class="lead">Har piece order par, khaas aap ke liye, haathon se banaya jata hai.</p>
    </div>
    <div class="hero-actions">
      <a class="btn" href="#collection">Collection dekhein</a>
      <a class="btn btn-ghost" href="{e(wa_hello)}" target="_blank" rel="noopener">WhatsApp par baat karein</a>
    </div>
    <div class="fan">{hero_fan}</div>
  </div>
</section>

<section class="trust" aria-label="Hamari khasiyat">
  <div class="wrap">
    <div><b>100% haath se bana</b>ek ek moti piro kar</div>
    <div><b>Order par tayyar</b>{e(days)} din, sirf aap ke liye</div>
    <div><b>WhatsApp par order</b>poore Pakistan mein delivery</div>
  </div>
</section>
{shop_cats}

<section class="block" id="collection">
  <div class="wrap">
    <div class="head">
      <div><h2>Collection</h2><p class="sub">Photo par click karein, bari photo aur tafseel dekhein.</p></div>
      {chips}
    </div>
    <div class="grid">{grid}
    </div>
  </div>
</section>

<section class="block steps" id="order">
  <div class="wrap">
    <div class="head"><h2>Order kaise karein</h2></div>
    <ol class="step-list">
      <li><b>Pasand chunein</b><p>Jo piece pasand aaye us par "Order karein" dabayein.</p></li>
      <li><b>WhatsApp message</b><p>Product ka naam aur code khud likha aayega, bas bhej dein.</p></li>
      <li><b>Advance bhejein</b><p>{e(site["advance"] or "Advance se order pakka ho jata hai.")}</p></li>
      <li><b>{e(days)} din mein tayyar</b><p>Haath se banne ke baad courier se aap ke ghar tak.</p></li>
    </ol>
  </div>
</section>

<section class="block about" id="hamare-baare-mein">
  <div class="wrap">
    <blockquote>"{e(tagline)}"</blockquote>
    <p>{e(about)}</p>
  </div>
</section>

<section class="block faq" id="sawal">
  <div class="wrap">
    <div class="head"><h2>Sawal jawab</h2></div>
    {faq_html}
  </div>
</section>
</main>

<footer>
  <div class="wrap">
    <a class="brand" href="#">{e(shop)}</a>
    <nav aria-label="Social">{social}<a href="{e(wa_hello)}" target="_blank" rel="noopener">WhatsApp</a></nav>
    <span>© {year} {e(shop)}. Haath se bana, Pakistan mein.</span>
  </div>
</footer>

<a class="wa-float" href="{e(wa_hello)}" target="_blank" rel="noopener" aria-label="WhatsApp par baat karein">{WA_ICON}</a>

<dialog id="product" aria-labelledby="p-name">
  <div class="dlg">
    <button class="close" type="button" aria-label="Band karein">×</button>
    <img id="p-img" src="" alt="">
    <div class="dlg-body">
      <p class="cat" id="p-cat"></p>
      <h3 id="p-name"></h3>
      <p class="price" id="p-price"></p>
      <p class="making" id="p-making"></p>
      <p class="code">Code: <span id="p-code"></span></p>
      <a class="btn btn-wa" id="p-order" href="#" target="_blank" rel="noopener">{WA_ICON} WhatsApp par order karein</a>
      <p class="note">{e(site["advance"])}</p>
    </div>
  </div>
</dialog>
<script src="app.js"></script>
</body>
</html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", help="Drive ki jagah is folder se photos")
    ap.add_argument("--name", help="preview ke liye dukaan ka naam (settings khaali ho to)")
    ap.add_argument("--out", help="site kahan banani hai (default: site/)")
    args = ap.parse_args(argv)

    load_local_secrets()
    settings = load_settings()
    shop = settings["dukaan_ka_naam"] or args.name or "Aapki Dukaan"
    if not settings["whatsapp_number"]:
        print("  ! settings.yaml mein WhatsApp number nahi hai: order buttons abhi kaam nahi karenge.")

    out = Path(args.out) if args.out else SITE_DIR
    if out.exists():
        shutil.rmtree(out)
    (out / "img").mkdir(parents=True)
    for asset in ("style.css", "app.js"):
        shutil.copy(ASSETS / asset, out / asset)
    (out / ".nojekyll").write_text("", encoding="utf-8")

    if args.local:
        source = LocalSource(args.local)
    else:
        source = DriveSource(secret("GDRIVE_FOLDER_ID"), secret("GDRIVE_SA_JSON"))
    products, categories = collect(source, settings, out / "img")

    (out / "index.html").write_text(render(products, categories, settings, shop), encoding="utf-8")
    print(f"Website ban gayi: {len(products)} products, {len(categories)} qisamein -> {out / 'index.html'}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
