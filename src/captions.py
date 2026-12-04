"""Har din ka caption: item ka naam, price, delivery, WhatsApp, qisam ke hashtags."""

import re
from pathlib import Path

TEMPLATES = [
    "✨ {name} ✨\nHaath se bani, pyaar se tayyar ki gayi.\n\n{price_line}\n{delivery}\n📲 Order ke liye WhatsApp karein: {whatsapp}\n\n{hashtags}",
    "Har design haath se banta hai 💛\n\n{name}\n{price_line}\n\nOrder ke liye DM karein ya WhatsApp: {whatsapp}\n{delivery}\n\n{hashtags}",
    "Shaadi, Eid ya rozana ke liye: {name} 🌸\n\n{price_line}\n📲 WhatsApp: {whatsapp}\n{delivery}\n\n{hashtags}",
    "Handmade by {shop} 🤍\n{name}\n\n{price_line}\nApna order book karwayein 👉 WhatsApp {whatsapp}\n{delivery}\n\n{hashtags}",
    "Simple, khoobsurat, handmade ✨\n\n{name}\n{price_line}\n\n{delivery}\nWhatsApp karein: {whatsapp}\n\n{hashtags}",
    "Ye design kaisa laga? Comment mein batayein 👇\n\n{name}\n{price_line}\n📲 Order: {whatsapp}\n{delivery}\n\n{hashtags}",
    "Gift ke liye perfect 🎁\n{name}\n\n{price_line}\n{delivery}\n📲 WhatsApp: {whatsapp}\n\n{hashtags}",
    "Machine se nahi, haathon se bana 🙌\n\n{name}\n{price_line}\n\nOrder ke liye message karein: {whatsapp}\n{delivery}\n\n{hashtags}",
]

CAMERA_NAME = re.compile(
    r"^(img|pxl|dsc|dcim|mvimg|photo|image|whatsapp|screenshot|snapchat|"
    r"received|wa\d*|picsart|camscanner|pic|pexels|unnamed|copy)$", re.I)


def is_ready(file_name):
    """Naam mein 'ready' ho to cheez pehle se tayyar hai."""
    return "ready" in [p.lower() for p in re.split(r"[\s_\-\.\(\)]+", Path(file_name).stem)]


def parse_name(file_name):
    """'dil-keychain-350.jpg' -> ('Dil Keychain', 350). Camera wale naam -> (None, None)."""
    parts = [p for p in re.split(r"[\s_\-\.\(\)]+", Path(file_name).stem) if p and p.lower() != "ready"]
    price = None
    if len(parts) >= 2 and parts[-1].isdigit() and 2 <= len(parts[-1]) <= 6:
        price = int(parts[-1])
        parts = parts[:-1]
    words = [p for p in parts if not p.isdigit()]
    if (not words or CAMERA_NAME.match(words[0])
            or any(p.isdigit() and len(p) >= 6 for p in parts)):
        return None, None
    return " ".join(w[:1].upper() + w[1:] for w in words), price


def hashtags_for(category, settings):
    for q in settings["qisamein"]:
        if q["folder"].strip().lower() == category.lower():
            return q.get("hashtags") or settings["aam_hashtags"]
    return settings["aam_hashtags"]


def make_caption(file_name, category, settings, day):
    name, price = parse_name(file_name)
    if not name:
        name = f"Handmade {category}" if category != "Mix" else "Handmade Jewellery"
    price_line = f"💰 Price: Rs {price:,}" if price else "💰 Price ke liye DM ya WhatsApp karein"
    if is_ready(file_name):
        making = "✅ Tayyar hai, order par foran bhej denge"
    else:
        making = f"🧵 Order par haath se banaya jata hai ({settings['banane_ke_din']} din)"
    link = settings["website"].get("link") if isinstance(settings.get("website"), dict) else ""
    delivery = making + "\n" + settings["delivery"] + (f"\n🛍️ Poori collection: {link}" if link else "")
    template = TEMPLATES[day.toordinal() % len(TEMPLATES)]
    return template.format(
        name=name, price_line=price_line, delivery=delivery,
        whatsapp=settings["whatsapp_number"] or "[WhatsApp number]",
        shop=settings["dukaan_ka_naam"] or "hamari dukaan",
        hashtags=hashtags_for(category, settings))
