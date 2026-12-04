import uuid
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import FileResponse
from app.database import db, UPLOADS
from app.routers.users import current_user
router=APIRouter(prefix='/api/uploads',tags=['uploads'])
@router.post('')
async def upload(file:UploadFile=File(...),user=Depends(current_user)):
    data=await file.read(10*1024*1024+1)
    if len(data)>10*1024*1024: raise HTTPException(413,'Maximum 10 MB')
    key=uuid.uuid4().hex; path=UPLOADS/key; path.write_bytes(data)
    with db() as c: c.execute('INSERT INTO uploads VALUES (?,?,?)',(key,user,file.filename or 'file'))
    return {'id':key}
@router.get('/{key}')
def download(key:str,user=Depends(current_user)):
    with db() as c: row=c.execute('SELECT filename FROM uploads WHERE id=? AND owner=?',(key,user)).fetchone()
    if not row: raise HTTPException(404,'File not found')
    return FileResponse(UPLOADS/key,filename=row[0],media_type='application/octet-stream')
