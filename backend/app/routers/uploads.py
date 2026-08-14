from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from app.deps import fail, get_current_user, ok
from app.models import User

router = APIRouter(prefix="/uploads", tags=["上传"])

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_SIZE = 2 * 1024 * 1024


def ensure_upload_dir() -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_DIR


@router.post("")
async def upload_image(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    filename = file.filename or "image.jpg"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail=fail(400, "仅支持 jpg/png/webp/gif"))
    data = await file.read()
    if len(data) > MAX_SIZE:
        raise HTTPException(status_code=400, detail=fail(400, "图片不能超过 2MB"))
    name = f"{user.id}_{uuid4().hex}{ext}"
    dest = ensure_upload_dir() / name
    dest.write_bytes(data)
    return ok({"url": f"/uploads/{name}", "filename": name})
