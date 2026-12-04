import secrets
import re

from urllib.parse import (
    urlsplit,
    urlunsplit,
    parse_qsl,
    urlencode
)

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import RedirectResponse
from app.database import db

router = APIRouter()


# ==========================================
# VALIDATE PHONE NUMBER
# ==========================================

def phone_number(phone):

    phone = phone.strip()

    if not re.fullmatch(r"[6-9][0-9]{9}", phone):

        raise HTTPException(
            400,
            "Enter a valid 10 digit Indian mobile number"
        )

    return phone


# ==========================================
# START OFFER
# ==========================================

@router.post("/offer/{slug}/start")
def start(
    slug: str,
    phone: str = Form(...),
    refer: str = Form("")
):

    phone = phone_number(phone)

    token = secrets.token_urlsafe(24)

    with db() as c:

        row = c.execute(
            """
            SELECT campaigns.*

            FROM campaigns

            JOIN users
                ON users.username = campaigns.owner

            WHERE campaigns.slug = ?

            AND campaigns.active = 1

            AND campaigns.campaign_status = 'active'

            AND users.blocked = 0

            AND users.status = 'approved'
            """,
            (slug,)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "Offer unavailable"
            )

        if refer:

            ref = c.execute(
                """
                SELECT created_by

                FROM referrals

                WHERE slug = ?

                AND code = ?
                """,
                (slug, refer)
            ).fetchone()

            if not ref or ref["created_by"] == "public:" + phone:

                raise HTTPException(
                    400,
                    "Invalid referral"
                )

        c.execute(
            """
            INSERT INTO public_visits (

                token,
                slug,
                code,
                phone,
                reward_paise,
                referral_paise

            )

            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                token,
                slug,
                refer or None,
                phone,
                round(row["reward"] * 100),
                round(row["referral_reward"] * 100)
            )
        )

        c.execute(
            """
            INSERT INTO clicks (
                slug,
                code
            )

            VALUES (?, ?)
            """,
            (
                slug,
                refer or None
            )
        )

    return RedirectResponse(
        "/status/" + token,
        status_code=303
    )


# ==========================================
# REDIRECT TO ADVERTISER
# ==========================================

@router.get("/status/{token}/continue")
def onward(token: str):

    with db() as c:

        row = c.execute(
            """
            SELECT campaigns.url AS url

            FROM public_visits

            JOIN campaigns USING(slug)

            JOIN users
                ON users.username = campaigns.owner

            WHERE public_visits.token = ?

            AND campaigns.active = 1

            AND campaigns.campaign_status = 'active'

            AND users.blocked = 0

            AND users.status = 'approved'
            """,
            (token,)
        ).fetchone()

    if not row:

        raise HTTPException(
            404,
            "Offer unavailable"
        )

    u = urlsplit(row["url"])

    query = [
        (k, v)
        for k, v in parse_qsl(
            u.query,
            keep_blank_values=True
        )
        if k != "click_id"
    ]

    query.append(("click_id", token))

    destination = urlunsplit(
        (
            u.scheme,
            u.netloc,
            u.path,
            urlencode(query),
            u.fragment
        )
    )

    return RedirectResponse(
        destination,
        status_code=303
    )