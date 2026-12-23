"""Sync the fixed reference library using authorized Google credentials."""
import hashlib
import os
from pathlib import Path
REFERENCE_FOLDER="1sLyTtTrxvLnDaTWQiQJOX0tTAD0robgE"

def sync(destination):
    import google.auth
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    credentials,_=google.auth.default(scopes=["https://www.googleapis.com/auth/drive.readonly"])
    drive=build("drive","v3",credentials=credentials,cache_discovery=False)
    root=Path(destination)
    root.mkdir(parents=True,exist_ok=True)
    result=[]
    visited=set()
    def visit(folder):
        if folder in visited:
            return
        visited.add(folder)
        token=None
        while True:
            page=drive.files().list(q=f"'{folder}' in parents and trashed = false",
                fields="nextPageToken,files(id,name,mimeType,md5Checksum,modifiedTime)",
                pageToken=token,pageSize=100,supportsAllDrives=True,
                includeItemsFromAllDrives=True).execute()
            for item in page.get("files",[]):
                mime=item["mimeType"]
                if mime=="application/vnd.google-apps.folder":
                    visit(item["id"])
                elif mime.startswith("video/"):
                    suffix=Path(item["name"]).suffix.lower()
                    if suffix not in {".mp4",".mov",".mkv",".webm",".avi",".m4v"}:
                        suffix=".mp4"
                    key=hashlib.sha256((item["id"]+item.get("md5Checksum",item.get("modifiedTime",""))).encode()).hexdigest()
                    path=root/(key+suffix)
                    if not path.exists():
                        tmp=path.with_suffix(".partial")
                        try:
                            with tmp.open("wb") as out:
                                dl=MediaIoBaseDownload(out,drive.files().get_media(fileId=item["id"],supportsAllDrives=True))
                                done=False
                                while not done:
                                    _,done=dl.next_chunk()
                            if item.get("md5Checksum"):
                                with tmp.open("rb") as f:
                                    if hashlib.file_digest(f,"md5").hexdigest()!=item["md5Checksum"]:
                                        raise IOError("Reference checksum mismatch")
                            os.replace(tmp,path)
                        finally:
                            tmp.unlink(missing_ok=True)
                    result.append({"name":item["name"],"path":str(path),"id":item["id"]})
            token=page.get("nextPageToken")
            if not token:
                break
    visit(REFERENCE_FOLDER)
    return result
