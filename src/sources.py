"""Photos kahan se aati hain: Google Drive (asal) ya computer ka folder (test)."""

import io
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
LOOSE_CATEGORY = "Mix"  # jo photo kisi qisam ke folder mein nahi


@dataclass
class Photo:
    id: str
    name: str
    category: str
    created: str  # ISO time, purani pehle


def order_categories(found, settings):
    """Settings wali tarteeb pehle, baqi folders A-Z. Khaali folders nikal do."""
    wanted = [q["folder"].strip().lower() for q in settings["qisamein"]]
    names = [c for c in found if found[c]]
    names.sort(key=lambda c: (wanted.index(c.lower()) if c.lower() in wanted else len(wanted), c.lower()))
    return {c: found[c] for c in names}


class LocalSource:
    def __init__(self, root):
        self.root = Path(root)

    def list(self, settings):
        found = {}
        for item in sorted(self.root.iterdir()):
            if item.is_dir():
                found[item.name] = self._photos(item, item.name)
        loose = self._photos(self.root, LOOSE_CATEGORY)
        if loose:
            found.setdefault(LOOSE_CATEGORY, []).extend(loose)
        return order_categories(found, settings)

    def _photos(self, folder, category):
        out = []
        for p in folder.iterdir():
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                created = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat()
                out.append(Photo(str(p.relative_to(self.root)), p.name, category, created))
        return out

    def read(self, photo):
        return (self.root / photo.id).read_bytes()


class DriveSource:
    FOLDER = "application/vnd.google-apps.folder"

    def __init__(self, folder_id, service_account_json):
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        info = json.loads(service_account_json)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/drive.readonly"])
        self.svc = build("drive", "v3", credentials=creds, cache_discovery=False)
        self.root = folder_id

    def _query(self, q):
        files, token = [], None
        while True:
            res = self.svc.files().list(
                q=q, pageSize=1000, pageToken=token,
                fields="nextPageToken, files(id, name, mimeType, createdTime)",
                supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
            files += res.get("files", [])
            token = res.get("nextPageToken")
            if not token:
                return files

    def _photos(self, parent_id, category):
        q = f"'{parent_id}' in parents and trashed = false and mimeType contains 'image/'"
        return [Photo(f["id"], f["name"], category, f["createdTime"]) for f in self._query(q)]

    def list(self, settings):
        folders = self._query(f"'{self.root}' in parents and trashed = false and mimeType = '{self.FOLDER}'")
        found = {f["name"]: self._photos(f["id"], f["name"]) for f in folders}
        loose = self._photos(self.root, LOOSE_CATEGORY)
        if loose:
            found.setdefault(LOOSE_CATEGORY, []).extend(loose)
        return order_categories(found, settings)

    def read(self, photo):
        from googleapiclient.http import MediaIoBaseDownload

        buf = io.BytesIO()
        downloader = MediaIoBaseDownload(buf, self.svc.files().get_media(fileId=photo.id))
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buf.getvalue()
