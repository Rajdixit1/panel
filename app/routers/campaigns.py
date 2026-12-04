
import json
import sqlite3
from psycopg import IntegrityError as PostgresIntegrityError
from psycopg.errors import UniqueViolation
import secrets

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from app.database import db
from app.models import Campaign
from app.security import require_admin


router = APIRouter(
    prefix="/api/campaigns",
    tags=["campaigns"]
)


# ==========================================
# ADVANCED CAMPAIGN FIELDS
# ==========================================

CAMPAIGN_DEFAULTS = {
    "advertiser": "",
    "campaign_type": "CPA",
    "description": "",
    "preview_url": "",
    "revenue": 0,
    "currency": "INR",
    "countries": [],
    "operating_systems": [],
    "devices": [],
    "traffic_sources": [],
    "daily_click_cap": 0,
    "daily_conversion_cap": 0,
    "monthly_conversion_cap": 0,
    "total_conversion_cap": 0,
    "start_date": None,
    "end_date": None,
    "events": [],
    "access_type": "approval",
    "campaign_status": "active"
}


JSON_FIELDS = {
    "steps",
    "countries",
    "operating_systems",
    "devices",
    "traffic_sources",
    "events"
}


# ==========================================
# HELPERS
# ==========================================

def unpack(row):

    data = dict(row)

    for field in JSON_FIELDS:

        value = data.get(field)

        if isinstance(value, list):
            continue

        try:

            data[field] = json.loads(value or "[]")

        except (TypeError, ValueError):

            data[field] = []

    return data


def owned(c, slug, user):

    row = c.execute(
        """
        SELECT *
        FROM campaigns
        WHERE slug = ?
        """,
        (slug,)
    ).fetchone()

    if not row:

        raise HTTPException(
            404,
            "Campaign not found"
        )

    return row

def campaign_values(data):

    values = data.model_dump(mode="json")

    result = {
        "name": values["name"],
        "url": str(values["url"]),
        "reward": values["reward"],
        "referral_reward": values["referral_reward"],
        "telegram": values.get("telegram", ""),
        "steps": values.get("steps", [])
    }

    for key, default in CAMPAIGN_DEFAULTS.items():

        result[key] = values.get(key, default)

    # Handle empty preview URL
    result["preview_url"] = result["preview_url"] or ""

    result["active"] = int(
        result["campaign_status"] == "active"
    )

    for field in JSON_FIELDS:

        if field in result:

            result[field] = json.dumps(
                result[field] or [],
                ensure_ascii=False
            )

    return result

# ==========================================
# LIST ALL CAMPAIGNS
# ==========================================

@router.get("")
def listing(
    search: str = "",
    campaign_type: str = "",
    status: str = "",
    user=Depends(require_admin)
):

    query = "SELECT * FROM campaigns WHERE 1=1"

    params = []

    if search:

        query += """
            AND (
                slug LIKE ?
                OR name LIKE ?
                OR advertiser LIKE ?
            )
        """

        value = f"%{search}%"

        params.extend([value, value, value])

    if campaign_type:

        query += " AND campaign_type = ?"

        params.append(campaign_type.upper())

    if status:

        query += " AND campaign_status = ?"

        params.append(status.lower())

    query += " ORDER BY created_at DESC"

    with db() as c:

        rows = c.execute(
            query,
            params
        ).fetchall()

    return [unpack(row) for row in rows]


# ==========================================
# CAMPAIGN STATISTICS
# ==========================================

@router.get("/summary")
def summary(user=Depends(require_admin)):

    with db() as c:

        row = c.execute(
            """
            SELECT

                COUNT(*) AS total_campaigns,

                COALESCE(SUM(
                    CASE WHEN campaign_status = 'active'
                    THEN 1 ELSE 0 END
                ), 0) AS active_campaigns,

                COALESCE(SUM(
                    CASE WHEN campaign_status = 'paused'
                    THEN 1 ELSE 0 END
                ), 0) AS paused_campaigns,

                COALESCE(SUM(
                    CASE WHEN campaign_status = 'draft'
                    THEN 1 ELSE 0 END
                ), 0) AS draft_campaigns,

                COALESCE(SUM(
                    CASE WHEN campaign_status = 'archived'
                    THEN 1 ELSE 0 END
                ), 0) AS archived_campaigns

            FROM campaigns
            """
        ).fetchone()

    return dict(row)


# ==========================================
# CREATE CAMPAIGN
# ==========================================

@router.post("", status_code=201)
def create(
    data: Campaign,
    user=Depends(require_admin)
):

    values = campaign_values(data)

    values["slug"] = data.slug

    values["owner"] = user

    columns = ", ".join(values.keys())

    placeholders = ", ".join(
        ["?"] * len(values)
    )

    try:

        with db() as c:

            c.execute(
                f"""
                INSERT INTO campaigns ({columns})
                VALUES ({placeholders})
                """,
                tuple(values.values())
            )

    except (sqlite3.IntegrityError, PostgresIntegrityError) as error:

        if (
            isinstance(error, sqlite3.IntegrityError)
            and "UNIQUE constraint failed: campaigns.slug" in str(error)
        ) or (
            isinstance(error, UniqueViolation)
            and error.diag.table_name == "campaigns"
            and error.diag.constraint_name == "campaigns_pkey"
        ):

            raise HTTPException(
                409,
                "Campaign short name already exists"
            )

        raise HTTPException(
            400,
            "Invalid campaign configuration"
        )

    return {
        "ok": True,
        "slug": data.slug,
        "name": data.name,
        "status": values["campaign_status"],
        "message": "Campaign created successfully"
    }


# ==========================================
# GET COMPLETE CAMPAIGN DETAILS
# ==========================================

@router.get("/{slug}")
def details(
    slug: str,
    user=Depends(require_admin)
):

    with db() as c:

        row = owned(c, slug, user)

    return unpack(row)


# ==========================================
# EDIT CAMPAIGN
# ==========================================

@router.put("/{slug}")
def edit(
    slug: str,
    data: Campaign,
    user=Depends(require_admin)
):

    if slug != data.slug:

        raise HTTPException(
            400,
            "Campaign short name cannot change"
        )

    values = campaign_values(data)

    assignments = ", ".join(
        f"{key} = ?" for key in values
    )

    with db() as c:

        owned(c, slug, user)

        c.execute(
            f"""
            UPDATE campaigns

            SET {assignments},

                updated_at = CURRENT_TIMESTAMP

            WHERE slug = ?
            """,
            (*values.values(), slug)
        )

    return {
        "ok": True,
        "slug": slug,
        "message": "Campaign updated successfully"
    }


# ==========================================
# UPDATE CAMPAIGN STATUS
# ==========================================

@router.post("/{slug}/status")
def update_status(
    slug: str,
    status: str,
    user=Depends(require_admin)
):

    status = status.strip().lower()

    if status not in (
        "active",
        "paused",
        "draft",
        "archived"
    ):

        raise HTTPException(
            400,
            "Invalid campaign status"
        )

    with db() as c:

        owned(c, slug, user)

        c.execute(
            """
            UPDATE campaigns

            SET campaign_status = ?,

                active = ?,

                updated_at = CURRENT_TIMESTAMP

            WHERE slug = ?
            """,
            (
                status,
                int(status == "active"),
                slug
            )
        )

    return {
        "ok": True,
        "slug": slug,
        "status": status,
        "message": "Campaign status updated"
    }


# ==========================================
# ARCHIVE CAMPAIGN
# ==========================================

@router.delete("/{slug}")
def archive(
    slug: str,
    user=Depends(require_admin)
):

    return update_status(
        slug,
        "archived",
        user
    )


# ==========================================
# RESTORE CAMPAIGN
# ==========================================

@router.post("/{slug}/restore")
def restore(
    slug: str,
    user=Depends(require_admin)
):

    return update_status(
        slug,
        "active",
        user
    )


# ==========================================
# DUPLICATE CAMPAIGN
# ==========================================

@router.post("/{slug}/duplicate", status_code=201)
def duplicate(
    slug: str,
    user=Depends(require_admin)
):

    with db() as c:

        row = owned(c, slug, user)

        values = dict(row)

        values.pop("created_at", None)

        values.pop("updated_at", None)

        new_slug = (
            slug[:30]
            + "-copy-"
            + secrets.token_hex(4)
        )

        values["slug"] = new_slug

        values["owner"] = user

        values["name"] = (
            values["name"][:140] + " (Copy)"
        )

        values["active"] = 0

        values["campaign_status"] = "draft"

        columns = ", ".join(values.keys())

        placeholders = ", ".join(
            ["?"] * len(values)
        )

        c.execute(
            f"""
            INSERT INTO campaigns ({columns})
            VALUES ({placeholders})
            """,
            tuple(values.values())
        )

    return {
        "ok": True,
        "slug": new_slug,
        "status": "draft",
        "message": "Campaign duplicated successfully"
    }


# ==========================================
# PUBLIC CAMPAIGN DETAILS
# ==========================================

@router.get("/{slug}/public")
def public(slug: str):

    with db() as c:

        row = c.execute(
            """
            SELECT campaigns.*

            FROM campaigns

            JOIN users
                ON users.username = campaigns.owner

            WHERE campaigns.slug = ?

            AND campaigns.active = 1

            AND users.blocked = 0

            AND users.status = 'approved'
            """,
            (slug,)
        ).fetchone()

    if not row:

        raise HTTPException(
            404,
            "Campaign not available"
        )

    data = unpack(row)

    # Only expose public campaign information.

    public_fields = (
        "slug",
        "name",
        "reward",
        "referral_reward",
        "telegram",
        "steps",
        "active",
        "campaign_type",
        "description",
        "preview_url",
        "currency"
    )

    return {
        key: data.get(key)
        for key in public_fields
    }


# ==========================================
# GENERATE ADMIN REFERRAL LINK
# ==========================================

@router.post("/{slug}/referrals")
def referral(
    slug: str,
    user=Depends(require_admin)
):

    public(slug)

    with db() as c:

        c.execute("BEGIN IMMEDIATE")

        owned(c, slug, user)

        row = c.execute(
            """
            SELECT code
            FROM referrals
            WHERE slug = ?
            AND created_by = ?
            """,
            (slug, user)
        ).fetchone()

        if row:

            code = row["code"]

        else:

            code = secrets.token_urlsafe(24)

            c.execute(
                """
                INSERT INTO referrals (
                    code,
                    slug,
                    created_by
                )
                VALUES (?, ?, ?)
                """,
                (code, slug, user)
            )

    return {
        "code": code,
        "link": f"/offer/{slug}?refer={code}"
    }


# ==========================================
# CAMPAIGN REFERRAL STATISTICS
# ==========================================

@router.get("/{slug}/stats")
def stats(
    slug: str,
    user=Depends(require_admin)
):

    with db() as c:

        owned(c, slug, user)

        rows = c.execute(
            """
            SELECT

                referrals.code,

                referrals.created_by,

                COUNT(clicks.id) AS clicks

            FROM referrals

            LEFT JOIN clicks

                ON clicks.code = referrals.code

                AND clicks.slug = referrals.slug

            WHERE referrals.slug = ?

            GROUP BY

                referrals.code,

                referrals.created_by
            """,
            (slug,)
        ).fetchall()

    return [dict(row) for row in rows]


# ==========================================
# CAMPAIGN PERFORMANCE REPORT
# ==========================================

@router.get("/{slug}/performance")
def performance(
    slug: str,
    user=Depends(require_admin)
):

    with db() as c:

        campaign = owned(c, slug, user)

        clicks = c.execute(
            """
            SELECT COUNT(*) AS total_clicks
            FROM clicks
            WHERE slug = ?
            """,
            (slug,)
        ).fetchone()["total_clicks"]

        conversions = c.execute(
            """
            SELECT

                COUNT(*) AS total,

                COALESCE(SUM(
                    CASE WHEN conversions.status = 'approved'
                    THEN 1 ELSE 0 END
                ), 0) AS approved,

                COALESCE(SUM(
                    CASE WHEN conversions.status = 'pending'
                    THEN 1 ELSE 0 END
                ), 0) AS pending,

                COALESCE(SUM(
                    CASE WHEN conversions.status = 'rejected'
                    THEN 1 ELSE 0 END
                ), 0) AS rejected

            FROM conversions

            JOIN public_visits USING(token)

            WHERE public_visits.slug = ?
            """,
            (slug,)
        ).fetchone()

        approved = conversions["approved"]

        estimated_revenue = (
            approved * campaign["revenue"]
        )

        estimated_payout = (
            approved * campaign["referral_reward"]
        )

    return {
        "slug": slug,
        "name": campaign["name"],
        "clicks": clicks,
        "total_conversions": conversions["total"],
        "approved_conversions": approved,
        "pending_conversions": conversions["pending"],
        "rejected_conversions": conversions["rejected"],
        "conversion_rate": round(
            approved / clicks * 100, 2
        ) if clicks else 0,
        "currency": campaign["currency"],
        "estimated_revenue": round(
            estimated_revenue, 2
        ),
        "estimated_affiliate_payout": round(
            estimated_payout, 2
        )
    }


# ==========================================
# CAMPAIGN REDIRECT AND CLICK TRACKING
# ==========================================

@router.get("/{slug}/go")
def go(
    slug: str,
    refer: str | None = None
):

    with db() as c:

        row = c.execute(
            """
            SELECT campaigns.url

            FROM campaigns

            JOIN users

                ON users.username = campaigns.owner

            WHERE campaigns.slug = ?

            AND campaigns.active = 1

            AND users.blocked = 0

            AND users.status = 'approved'
            """,
            (slug,)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "Campaign not available"
            )

        if refer:

            affiliate = c.execute(
                """
                SELECT

                    users.username,

                    users.role,

                    users.status,

                    users.blocked

                FROM referrals

                JOIN users

                    ON users.username = referrals.created_by

                WHERE referrals.code = ?

                AND referrals.slug = ?
                """,
                (refer, slug)
            ).fetchone()

            if not affiliate:

                raise HTTPException(
                    404,
                    "Invalid referral"
                )

            if (
                affiliate["blocked"]
                or affiliate["status"] != "approved"
            ):

                raise HTTPException(
                    403,
                    "Affiliate account unavailable"
                )

            if affiliate["role"] == "user":

                access = c.execute(
                    """
                    SELECT 1

                    FROM access_requests

                    WHERE username = ?

                    AND slug = ?

                    AND status = 'approved'
                    """,
                    (
                        affiliate["username"],
                        slug
                    )
                ).fetchone()

                if not access:

                    raise HTTPException(
                        403,
                        "Campaign access not approved"
                    )

        c.execute(
            """
            INSERT INTO clicks (
                slug,
                code
            )
            VALUES (?, ?)
            """,
            (slug, refer)
        )

        destination = row["url"]

    return RedirectResponse(
        destination,
        status_code=303
    )
