from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.database import db
from app.security import require_admin


router = APIRouter(
    prefix="/api/payments",
    tags=["payments"],
    dependencies=[Depends(require_admin)]
)


# ==========================================
# PAYMENT MODEL
# ==========================================

class Payment(BaseModel):

    reference: str = Field(
        min_length=1,
        max_length=200
    )


# ==========================================
# MARK PAYOUT AS PAID
# ==========================================

@router.post("/{token}/{kind}/paid")
def paid(
    token: str,
    kind: str,
    data: Payment
):

    reference = data.reference.strip()

    if not reference:

        raise HTTPException(
            400,
            "Payment reference required"
        )

    if kind not in ("user", "referral"):

        raise HTTPException(
            400,
            "Invalid payout type"
        )

    with db() as c:

        result = c.execute(
            """
            UPDATE payouts

            SET status = 'paid',
                reference = ?

            WHERE token = ?

            AND kind = ?

            AND status = 'pending'
            """,
            (
                reference,
                token,
                kind
            )
        )

        if result.rowcount != 1:

            raise HTTPException(
                409,
                "No pending payout"
            )

    return {
        "ok": True,
        "status": "paid",
        "message": "Payout marked as paid successfully"
    }