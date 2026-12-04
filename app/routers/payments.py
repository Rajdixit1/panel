from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from app.database import db
from app.security import require_admin
router=APIRouter(prefix='/api/payments',dependencies=[Depends(require_admin)])
class Payment(BaseModel):
    reference:str=Field(min_length=1,max_length=200)
@router.post('/{token}/{kind}/paid')
def paid(token:str,kind:str,data:Payment):
    if not data.reference.strip(): raise HTTPException(400,'Payment reference required')
    with db() as c:
        if not c.execute("UPDATE payouts SET status='paid',reference=? WHERE token=? AND kind=? AND status='pending'",(data.reference.strip(),token,kind)).rowcount: raise HTTPException(409,'No pending payout')
    return {'ok':True}
