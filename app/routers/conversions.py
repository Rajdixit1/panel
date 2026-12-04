import os
import hmac

from fastapi import (
    APIRouter,
    Header,
    HTTPException,
    Depends
)

from pydantic import BaseModel, Field

from app.database import db
from app.security import require_admin


router = APIRouter(
    prefix="/api/conversions",
    tags=["conversions"]
)


# ==========================================
# POSTBACK MODEL
# ==========================================

class Postback(BaseModel):

    click_id: str = Field(
        min_length=20,
        max_length=100
    )

    external_id: str = Field(
        min_length=1,
        max_length=200
    )


# ==========================================
# RECEIVE ADVERTISER POSTBACK
# ==========================================

@router.post("/postback")
def postback(
    data: Postback,
    x_postback_key: str = Header("")
):

    key = os.getenv("POSTBACK_KEY", "")

    if not key or not hmac.compare_digest(
        key,
        x_postback_key
    ):

        raise HTTPException(
            403,
            "Invalid postback key"
        )

    with db() as c:

        c.execute("BEGIN IMMEDIATE")

        visit = c.execute(
            """
            SELECT token
            FROM public_visits
            WHERE token = ?
            """,
            (data.click_id,)
        ).fetchone()

        if not visit:

            raise HTTPException(
                404,
                "Unknown click"
            )

        old = c.execute(
            """
            SELECT token, external_id

            FROM conversions

            WHERE token = ?
            OR external_id = ?
            """,
            (
                data.click_id,
                data.external_id
            )
        ).fetchall()

        if old:

            if (
                len(old) == 1
                and old[0]["token"] == data.click_id
                and old[0]["external_id"] == data.external_id
            ):

                return {
                    "ok": True,
                    "duplicate": True
                }

            raise HTTPException(
                409,
                "Conversion conflict"
            )

        c.execute(
            """
            INSERT INTO conversions (
                token,
                external_id
            )

            VALUES (?, ?)
            """,
            (
                data.click_id,
                data.external_id
            )
        )

    return {
        "ok": True
    }


# ==========================================
# APPROVE / REJECT CONVERSION
# ==========================================

@router.post(
    "/{token}/review",
    dependencies=[Depends(require_admin)]
)
def review(
    token: str,
    approve: bool
):

    with db() as c:

        c.execute("BEGIN IMMEDIATE")

        row = c.execute(
            """
            SELECT
                conversions.status,
                public_visits.*

            FROM conversions

            JOIN public_visits USING(token)

            WHERE token = ?
            """,
            (token,)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "Conversion not found"
            )

        if row["status"] != "pending":

            raise HTTPException(
                409,
                "Already reviewed"
            )

        new_status = (
            "approved" if approve else "rejected"
        )

        c.execute(
            """
            UPDATE conversions

            SET status = ?

            WHERE token = ?
            """,
            (
                new_status,
                token
            )
        )

        if approve:

            rewards = [
                (
                    "user",
                    row["reward_paise"]
                ),
                (
                    "referral",
                    row["referral_paise"]
                    if row["code"]
                    else 0
                )
            ]

            for kind, amount in rewards:

                if amount > 0:

                    c.execute(
                        """
                        INSERT INTO payouts (
                            token,
                            kind,
                            amount_paise
                        )

                        VALUES (?, ?, ?)
                        """,
                        (
                            token,
                            kind,
                            amount
                        )
                    )

    return {
        "ok": True,
        "status": new_status
    }