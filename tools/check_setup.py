"""Setup check: Drive aur Meta ki chaabiyan sahi hain? Koi post nahi lagti.
Chaabiyan screen par nahi dikhayi jaatin."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import meta  # noqa: E402
from src.config import load_local_secrets, load_settings, secret  # noqa: E402
from src.sources import DriveSource  # noqa: E402


def main():
    load_local_secrets()
    settings = load_settings()
    ok = True

    print("\n1) Settings")
    print(f"   Dukaan: {settings['dukaan_ka_naam'] or 'KHAALI (settings.yaml mein likhein)'}")
    print(f"   WhatsApp: {settings['whatsapp_number'] or 'KHAALI (settings.yaml mein likhein)'}")
    ok &= bool(settings["dukaan_ka_naam"] and settings["whatsapp_number"])

    print("\n2) Google Drive")
    try:
        drive = DriveSource(secret("GDRIVE_FOLDER_ID"), secret("GDRIVE_SA_JSON"))
        library = drive.list(settings)
        if library:
            for cat, photos in library.items():
                print(f"   {cat}: {len(photos)} photos")
        else:
            print("   Folder mil gaya magar koi photo nahi. Qisam wale folders mein photos daalein.")
            ok = False
    except SystemExit as err:
        print(f"   {err}")
        ok = False
    except Exception as err:
        print(f"   Drive nahi khula: {err}")
        print("   Check: folder service account ki email ke saath 'Share' kiya hai?")
        ok = False

    print("\n3) Facebook + Instagram")
    try:
        page, ig = meta.whoami(secret("META_PAGE_ID"), secret("META_IG_USER_ID"), secret("META_PAGE_TOKEN"))
        print(f"   Facebook Page: {page}")
        print(f"   Instagram: @{ig}")
    except (SystemExit, meta.MetaError) as err:
        print(f"   {err}")
        ok = False

    print("\n" + ("Sab theek hai! System post lagane ke liye tayyar hai." if ok
                  else "Upar jo masla likha hai wo theek karein, phir dobara chalayein."))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
