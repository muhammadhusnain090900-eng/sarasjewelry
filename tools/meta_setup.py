"""Meta (Facebook + Instagram) ki chaabi banane wala madadgar.

Ye AAP khud chalayenge (META-SETUP.bat). Ye aap se 3 cheezein poochega:
  1. App ID          (developers.facebook.com > aapki app > App settings > Basic)
  2. App Secret      (usi jagah, "Show" daba kar)
  3. User token      (Graph API Explorer se, saari permissions tick kar ke)

Phir ye hamesha chalne wali Page chaabi bana kar "secrets.local.env" file mein likh dega.
Chaabiyan sirf aapke computer par rehti hain. Ye file GitHub par nahi jaati.
"""

import getpass
import sys
from pathlib import Path

import requests

GRAPH = "https://graph.facebook.com/v23.0"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "secrets.local.env"


def get(path, **params):
    r = requests.get(f"{GRAPH}/{path}", params=params, timeout=60)
    data = r.json()
    if "error" in data:
        raise SystemExit(f"\nMasla: {data['error'].get('message')}\n"
                         "App ID / Secret / token dobara check karein.")
    return data


def write_env(values):
    lines = []
    if OUT.exists():
        lines = [l for l in OUT.read_text(encoding="utf-8").splitlines()
                 if l.split("=", 1)[0].strip() not in values]
    lines += [f"{k}={v}" for k, v in values.items()]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    print("\n=== Meta (Facebook + Instagram) setup ===\n")
    app_id = input("App ID paste karein: ").strip()
    app_secret = getpass.getpass("App Secret paste karein (screen par nazar nahi aayega): ").strip()
    short_token = getpass.getpass("User token paste karein (nazar nahi aayega): ").strip()

    print("\nLambi chaabi bana raha hoon...")
    long_user = get("oauth/access_token", grant_type="fb_exchange_token", client_id=app_id,
                    client_secret=app_secret, fb_exchange_token=short_token)["access_token"]

    pages = get("me/accounts", access_token=long_user,
                fields="id,name,access_token,instagram_business_account{id,username}").get("data", [])
    if not pages:
        raise SystemExit("\nKoi Facebook Page nahi mila. Token banate waqt Page select karna zaroori hai.")

    print("\nAapke Facebook Pages:")
    for i, p in enumerate(pages, 1):
        ig = (p.get("instagram_business_account") or {}).get("username")
        print(f"  {i}. {p['name']}   (Instagram: {('@' + ig) if ig else 'JURA HUA NAHI'})")
    choice = 1
    if len(pages) > 1:
        choice = int(input("\nKaunsa Page? Number likhein: ").strip() or "1")
    page = pages[choice - 1]

    ig = page.get("instagram_business_account")
    if not ig:
        raise SystemExit("\nIs Page ke saath Instagram professional account jura hua nahi hai.\n"
                         "Instagram > Settings > Account type and tools se Page jor kar dobara chalayein.")

    check = get("debug_token", input_token=page["access_token"], access_token=f"{app_id}|{app_secret}")
    expires = check.get("data", {}).get("expires_at", -1)

    write_env({"META_PAGE_ID": page["id"], "META_PAGE_TOKEN": page["access_token"],
               "META_IG_USER_ID": ig["id"]})

    print(f"\nHo gaya! Page: {page['name']}  |  Instagram: @{ig.get('username')}")
    print("Ye chaabi kabhi expire nahi hogi." if expires == 0 else
          "Note: is chaabi ki expiry date hai. Claude ko batayein.")
    print(f"\nChaabiyan yahan likh di gayi hain: {OUT}")
    print("Ab GitHub ke Secrets mein ye 3 daalni hain (GUIDE mein tareeqa likha hai):")
    print("  META_PAGE_ID, META_PAGE_TOKEN, META_IG_USER_ID")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
