import uuid
import re

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Depends,
    HTTPException
)

from fastapi.responses import FileResponse

from app.database import db, UPLOADS
from app.routers.users import current_user


router = APIRouter(
    prefix="/api/uploads",
    tags=["uploads"]
)

MAX_FILE_SIZE = 10 * 1024 * 1024


# ==========================================
# UPLOAD FILE
# ==========================================

@router.post("")
async def upload(
    file: UploadFile = File(...),
    user=Depends(current_user)
):

    try:
        data = await file.read(MAX_FILE_SIZE + 1)
    finally:
        await file.close()

    if len(data) > MAX_FILE_SIZE:

        raise HTTPException(
            413,
            "Maximum 10 MB"
        )

    if not data:

        raise HTTPException(
            400,
            "Empty file is not allowed"
        )

    key = uuid.uuid4().hex

    path = UPLOADS / key

    filename = file.filename or "file"

    try:

        UPLOADS.mkdir(
            parents=True,
            exist_ok=True
        )

        path.write_bytes(data)

        with db() as c:

            c.execute(
                """
                INSERT INTO uploads (
                    id,
                    owner,
                    filename
                )

                VALUES (?, ?, ?)
                """,
                (
                    key,
                    user,
                    filename
                )
            )

    except Exception as e:

        path.unlink(missing_ok=True)

        raise HTTPException(
            500,
            "Unable to upload file"
        ) from e

    return {
        "id": key,
        "filename": filename,
        "size": len(data),
        "message": "File uploaded successfully"
    }


# ==========================================
# DOWNLOAD FILE
# ==========================================

@router.get("/{key}")
def download(
    key: str,
    user=Depends(current_user)
):

    if not re.fullmatch(r"[a-f0-9]{32}", key):

        raise HTTPException(
            400,
            "Invalid file ID"
        )

    with db() as c:

        row = c.execute(
            """
            SELECT filename

            FROM uploads

            WHERE id = ?

            AND owner = ?
            """,
            (
                key,
                user
            )
        ).fetchone()

    if not row:

        raise HTTPException(
            404,
            "File not found"
        )

    path = UPLOADS / key

    if not path.is_file():

        raise HTTPException(
            404,
            "Uploaded file is no longer available"
        )

    return FileResponse(
        path,
        filename=row["filename"],
        media_type="application/octet-stream"
    )