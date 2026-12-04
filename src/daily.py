"""Roz ki post: aaj ki qisam chuno -> photo chuno -> tayyar karo -> Facebook + Instagram.

Chalane ke tareeqe:
  python -m src.daily                     asal post (GitHub par roz subah)
  python -m src.daily --dry-run           sirf tayyar karo, post nahi (output/ folder mein dekho)
  python -m src.daily --dry-run --local FOLDER   Drive ki jagah computer ka folder
"""

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

from . import captions, meta, photo
from .config import OUTPUT_DIR, STATE_FILE, TZ, load_local_secrets, load_settings, secret
from .sources import DriveSource, LocalSource

LOG_LIMIT = 400


def load_state(path):
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
    else:
        state = {}
    state.setdefault("category_index", 0)
    state.setdefault("last_post_date", None)
    state.setdefault("pending", None)
    state.setdefault("photos", {})
    state.setdefault("log", [])
    return state


def save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    state["log"] = state["log"][-LOG_LIMIT:]
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def choose_photo(photos, seen):
    """Pehle nayi (sabse purani upload pehle). Nayi na ho to jo sabse pehle lagi thi."""
    new = [p for p in photos if p.id not in seen]
    if new:
        return min(new, key=lambda p: (p.created, p.name)), "new"
    oldest = min(photos, key=lambda p: (seen[p.id].get("last_posted") or "", p.name))
    return oldest, "old"


def record(state, today, category, chosen, kind, look, fb_id, ig_id):
    info = state["photos"].setdefault(chosen.id, {
        "name": chosen.name, "category": category, "first_posted": today, "times_posted": 0, "looks_used": 0})
    info["name"] = chosen.name
    info["last_posted"] = today
    info["times_posted"] += 1
    if kind == "old":
        info["looks_used"] += 1
    state["category_index"] += 1
    state["last_post_date"] = today
    state["log"].append({"date": today, "category": category, "photo": chosen.name, "kind": kind,
                         "look": look, "facebook": fb_id, "instagram": ig_id})


def retry_instagram(state, state_path):
    """Kal/aaj Facebook lag gayi thi magar Instagram reh gayi: sirf Instagram dobara."""
    p = state["pending"]
    token, ig = secret("META_PAGE_TOKEN"), secret("META_IG_USER_ID")
    url = meta.facebook_image_url(p["facebook"], token)
    ig_id = meta.instagram_photo(ig, token, url, p["caption"])
    for entry in reversed(state["log"]):
        if entry["date"] == p["date"]:
            entry["instagram"] = ig_id
            break
    state["pending"] = None
    save_state(state_path, state)
    print(f"Instagram par reh jaane wali post ab lag gayi (id {ig_id}).")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="post nahi, sirf tayyar")
    ap.add_argument("--local", help="Drive ki jagah is folder se photos")
    ap.add_argument("--state", help="test ke liye alag history file")
    ap.add_argument("--date", help="test ke liye koi aur din (YYYY-MM-DD)")
    ap.add_argument("--force", action="store_true", help="aaj post ho chuki ho tab bhi")
    args = ap.parse_args(argv)

    load_local_secrets()
    settings = load_settings()
    state_path = Path(args.state) if args.state else STATE_FILE
    keep_state = not args.dry_run or bool(args.state)
    state = load_state(state_path)
    today = (date.fromisoformat(args.date) if args.date else datetime.now(TZ).date()).isoformat()

    if not args.dry_run:
        if not settings["dukaan_ka_naam"] or not settings["whatsapp_number"]:
            raise SystemExit("settings.yaml mein dukaan ka naam aur WhatsApp number likhein, "
                             "warna caption mein khaali jagah jayegi. Post nahi lagayi.")
        if state["pending"]:
            try:
                retry_instagram(state, state_path)
            except meta.MetaError as err:
                if state["pending"]["date"] == today:
                    raise
                print(f"Pichli Instagram post dobara bhi nahi lagi, usay chhor diya: {err}")
                state["pending"] = None
                save_state(state_path, state)

    if state["last_post_date"] == today and not args.force:
        print(f"Aaj ({today}) ki post pehle hi lag chuki hai. Kuch nahi kiya.")
        return 0

    if args.local:
        source = LocalSource(args.local)
    else:
        source = DriveSource(secret("GDRIVE_FOLDER_ID"), secret("GDRIVE_SA_JSON"))
    library = source.list(settings)
    if not library:
        raise SystemExit("Drive folder mein koi photo nahi mili. Qisam wale folders mein photos daalein.")

    categories = list(library)
    category = categories[state["category_index"] % len(categories)]
    chosen, kind = choose_photo(library[category], state["photos"])
    look_index = None if kind == "new" else state["photos"][chosen.id].get("looks_used", 0)

    shop_on_photo = settings["dukaan_ka_naam"] if settings["photo_par_naam"] else ""
    jpeg, look = photo.make_post_image(source.read(chosen), look_index, shop_on_photo)
    caption = captions.make_caption(chosen.name, category, settings, date.fromisoformat(today))

    OUTPUT_DIR.mkdir(exist_ok=True)
    preview = OUTPUT_DIR / f"{today}-{category}.jpg"
    preview.write_bytes(jpeg)
    preview.with_suffix(".txt").write_text(caption, encoding="utf-8")

    what = "nayi photo" if kind == "new" else f"purani photo, nayi look: {look}"
    print(f"{today} | qisam: {category} | {what} | {chosen.name}")
    print(f"Tayyar post: {preview}")

    if args.dry_run:
        print("\n----- caption -----\n" + caption + "\n-------------------")
        print("Test tha, koi post nahi lagi.")
        if keep_state:
            record(state, today, category, chosen, kind, look, "test", "test")
            save_state(state_path, state)
        return 0

    token = secret("META_PAGE_TOKEN")
    page_id, ig_user = secret("META_PAGE_ID"), secret("META_IG_USER_ID")

    fb_id = meta.facebook_photo(page_id, token, jpeg, caption)
    print(f"Facebook par lag gayi (photo id {fb_id}).")
    record(state, today, category, chosen, kind, look, fb_id, None)
    save_state(state_path, state)  # Facebook ho gayi; dobara chalne par Facebook dobara na lage

    try:
        url = meta.facebook_image_url(fb_id, token)
        ig_id = meta.instagram_photo(ig_user, token, url, caption)
    except meta.MetaError as err:
        state["pending"] = {"date": today, "facebook": fb_id, "caption": caption}
        save_state(state_path, state)
        print(f"\nInstagram par nahi lagi: {err}")
        print("Agli dafa system chalega to sirf Instagram dobara koshish karega.")
        return 1

    state["log"][-1]["instagram"] = ig_id
    save_state(state_path, state)
    print(f"Instagram par lag gayi (media id {ig_id}). Mubarak ho!")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    try:
        sys.exit(main())
    except meta.MetaError as err:
        print(f"\nMasla: {err}")
        sys.exit(1)
