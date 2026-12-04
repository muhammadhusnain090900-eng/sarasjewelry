"""Facebook Page aur Instagram par post lagana (Meta ka official Graph API).

Tareeqa: pehle photo Facebook Page par lagti hai. Phir usi photo ka Facebook
wala link Instagram ko diya jaata hai, kyunke Instagram ko photo ka internet link chahiye.
"""

import time

import requests

GRAPH = "https://graph.facebook.com/v23.0"


class MetaError(RuntimeError):
    pass


def _check(resp, what):
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if resp.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        code, msg = err.get("code"), err.get("message", resp.text[:300])
        hint = ""
        if code == 190:
            hint = " (Chaabi/token kharab ya expire ho gaya. META-SETUP dobara chalayein.)"
        elif code in (10, 200, 3):
            hint = " (Ijazat (permission) nahi mili. Token banate waqt saari permissions tick karein.)"
        elif code in (4, 17, 32, 613):
            hint = " (Meta ne thori der ke liye rok diya. Baad mein khud dobara chalega.)"
        raise MetaError(f"{what} nahi hua: [{code}] {msg}{hint}")
    return data


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def facebook_photo(page_id, token, jpeg_bytes, caption):
    """Page par photo post. Wapsi: photo ka id."""
    resp = requests.post(
        f"{GRAPH}/{page_id}/photos", headers=_auth(token), timeout=180,
        data={"message": caption, "published": "true"},
        files={"source": ("post.jpg", jpeg_bytes, "image/jpeg")})
    return _check(resp, "Facebook post")["id"]


def facebook_image_url(photo_id, token):
    resp = requests.get(f"{GRAPH}/{photo_id}", headers=_auth(token), timeout=60,
                        params={"fields": "images"})
    images = _check(resp, "Facebook photo ka link").get("images") or []
    if not images:
        raise MetaError("Facebook photo ka link nahi mila.")
    return max(images, key=lambda i: i.get("width", 0))["source"]


def instagram_photo(ig_user_id, token, image_url, caption):
    """Instagram par photo post. Wapsi: Instagram media id."""
    resp = requests.post(f"{GRAPH}/{ig_user_id}/media", headers=_auth(token), timeout=120,
                         data={"image_url": image_url, "caption": caption})
    container = _check(resp, "Instagram photo tayyari")["id"]

    for _ in range(20):  # Instagram photo process karta hai, 1-2 minute tak intezaar
        resp = requests.get(f"{GRAPH}/{container}", headers=_auth(token), timeout=60,
                            params={"fields": "status_code"})
        status = _check(resp, "Instagram status").get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise MetaError(f"Instagram ne photo qabool nahi ki (status {status}).")
        time.sleep(6)

    resp = requests.post(f"{GRAPH}/{ig_user_id}/media_publish", headers=_auth(token), timeout=120,
                         data={"creation_id": container})
    return _check(resp, "Instagram post")["id"]


def whoami(page_id, ig_user_id, token):
    """Setup check: post kiye baghair dekhna ke chaabi sahi hai."""
    page = _check(requests.get(f"{GRAPH}/{page_id}", headers=_auth(token), timeout=60,
                               params={"fields": "name"}), "Facebook Page check")
    ig = _check(requests.get(f"{GRAPH}/{ig_user_id}", headers=_auth(token), timeout=60,
                             params={"fields": "username"}), "Instagram check")
    return page.get("name"), ig.get("username")
