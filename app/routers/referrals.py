import secrets

from html import escape

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse

from app.database import db
from app.routers.campaigns import public
from app.routers.offers import phone_number
from app.ui import STYLE

router = APIRouter()


# ==========================================
# REFERRAL REGISTRATION PAGE
# ==========================================

@router.get("/refer/{slug}", response_class=HTMLResponse)
def page(slug: str):

    campaign = public(slug)

    return STYLE + f'''
    <main class="offer-card">

        <h1>Refer & Earn: {escape(campaign["name"])}</h1>

        <form method="post">

            <label>Mobile number</label>

            <input
                name="phone"
                required
                pattern="[6-9][0-9]{{9}}"
            >

            <p>
                Use your own number.
                Rewards require verified conversions.
            </p>

            <button class="action">
                Generate referral link
            </button>

        </form>

    </main>
    '''


# ==========================================
# GENERATE REFERRAL LINK
# ==========================================

@router.post("/refer/{slug}", response_class=HTMLResponse)
def generate(
    slug: str,
    phone: str = Form(...)
):

    public(slug)

    phone = phone_number(phone)

    created_by = "public:" + phone

    with db() as c:

        c.execute(
            """
            INSERT INTO referrals (
                code,
                slug,
                created_by
            )

            VALUES (?, ?, ?)

            ON CONFLICT (slug, created_by)
            DO NOTHING
            """,
            (
                secrets.token_urlsafe(24),
                slug,
                created_by
            )
        )

        row = c.execute(
            """
            SELECT code

            FROM referrals

            WHERE slug = ?

            AND created_by = ?
            """,
            (
                slug,
                created_by
            )
        ).fetchone()

        if not row:

            raise HTTPException(
                500,
                "Unable to generate referral link"
            )

        code = row["code"]

    link = f"/offer/{slug}?refer={code}"

    return STYLE + f'''
    <main class="offer-card">

        <h1>Your referral link</h1>

        <input
            id="link"
            readonly
            value="{escape(link)}"
        >

        <button onclick="
            navigator.clipboard.writeText(
                new URL(
                    document.getElementById('link').value,
                    location.origin
                ).href
            )
        ">
            Copy link
        </button>

        <p>
            <a href="{escape(link)}">
                Open offer
            </a>
        </p>

    </main>
    '''