
import secrets
import sqlite3
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.database import db, log_user_activity

from app.security import (
    require_admin,
    require_superadmin
)

from app.routers.users import (
    current_user,
    digest
)


router = APIRouter(
    prefix="/api/affiliate",
    tags=["affiliate"]
)


# ==========================================
# ADMIN ACCOUNT MODEL
# ==========================================

class AdminAccount(BaseModel):

    email: EmailStr

    password: str = Field(
        min_length=12,
        max_length=128
    )


# ==========================================
# JSON LIST HELPER
# ==========================================

def parse_json_list(value):

    try:

        result = json.loads(value or "[]")

        return result if isinstance(result, list) else []

    except (ValueError, TypeError):

        return []


# ==========================================
# CREATE ADMIN - SUPER ADMIN ONLY
# ==========================================

@router.post("/admins")
def create_admin(
    data: AdminAccount,
    actor=Depends(require_superadmin)
):

    email = str(data.email).strip().lower()

    salt = secrets.token_hex(16)

    password = salt + ":" + digest(
        data.password,
        salt
    )

    try:

        with db() as c:

            c.execute(
                """
                INSERT INTO users (

                    username,
                    password,
                    role,
                    status,
                    blocked,
                    approved_by,
                    approved_at,
                    created_at,
                    updated_at

                )

                VALUES (
                    ?, ?,
                    'admin',
                    'approved',
                    0,
                    ?,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                )
                """,
                (email, password, actor)
            )

            log_user_activity(
                username=email,
                performed_by=actor,
                action="admin_created",
                new_status="approved",
                description="Admin account created by Super Admin",
                conn=c
            )

    except sqlite3.IntegrityError:

        raise HTTPException(
            409,
            "Account already exists"
        )

    return {
        "ok": True,
        "message": "Admin created successfully",
        "username": email,
        "role": "admin",
        "status": "approved"
    }


# ==========================================
# GET ALL ADMIN ACCOUNTS
# ==========================================

@router.get("/admins")
def admins(
    actor=Depends(require_superadmin)
):

    with db() as c:

        rows = c.execute(
            """
            SELECT

                username,
                role,
                status,
                blocked,
                approved_by,
                approved_at,
                blocked_by,
                blocked_at,
                created_at,
                last_login

            FROM users

            WHERE role = 'admin'

            ORDER BY created_at DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


# ==========================================
# ENABLE / BLOCK ADMIN
# ==========================================

@router.post("/admins/{email}/status")
def admin_status(
    email: str,
    approved: bool,
    actor=Depends(require_superadmin)
):

    email = email.strip().lower()

    new_status = (
        "approved" if approved else "blocked"
    )

    with db() as c:

        row = c.execute(
            """
            SELECT status
            FROM users
            WHERE username = ?
            AND role = 'admin'
            """,
            (email,)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "Admin not found"
            )

        if approved:

            c.execute(
                """
                UPDATE users

                SET status = 'approved',
                    blocked = 0,
                    approved_by = ?,
                    approved_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?
                AND role = 'admin'
                """,
                (actor, email)
            )

        else:

            c.execute(
                """
                UPDATE users

                SET status = 'blocked',
                    blocked = 1,
                    blocked_by = ?,
                    blocked_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?
                AND role = 'admin'
                """,
                (actor, email)
            )

        log_user_activity(
            username=email,
            performed_by=actor,
            action="admin_status_changed",
            old_status=row["status"],
            new_status=new_status,
            description=f"Admin status changed to {new_status}",
            conn=c
        )

    return {
        "ok": True,
        "username": email,
        "status": new_status
    }


# ==========================================
# GET ALL AFFILIATE USERS
# ==========================================

@router.get("/users")
def list_users(
    status: str = "",
    search: str = "",
    actor=Depends(require_admin)
):

    query = """
        SELECT

            u.username,
            u.role,
            u.status,
            u.blocked,

            u.approved_by,
            u.approved_at,
            u.created_at,
            u.last_login,

            p.full_name,
            p.phone,
            p.telegram,
            p.country,
            p.company,
            p.experience

        FROM users u

        LEFT JOIN profiles p
            ON u.username = p.username

        WHERE u.role = 'user'
    """

    params = []

    if status:

        if status not in (
            "pending",
            "approved",
            "rejected",
            "blocked"
        ):

            raise HTTPException(
                400,
                "Invalid status"
            )

        query += " AND u.status = ?"

        params.append(status)

    if search:

        value = f"%{search.strip()}%"

        query += """
            AND (
                u.username LIKE ?
                OR p.full_name LIKE ?
                OR p.phone LIKE ?
                OR p.company LIKE ?
            )
        """

        params.extend([value] * 4)

    query += " ORDER BY u.created_at DESC"

    with db() as c:

        rows = c.execute(
            query,
            params
        ).fetchall()

    return [dict(row) for row in rows]


# ==========================================
# VIEW COMPLETE USER PROFILE
# ==========================================

@router.get("/users/{email}/profile")
def user_profile(
    email: str,
    actor=Depends(require_admin)
):

    email = email.strip().lower()

    with db() as c:

        row = c.execute(
            """
            SELECT

                u.username,
                u.role,
                u.status,
                u.blocked,

                u.approved_by,
                u.approved_at,

                u.rejected_by,
                u.rejected_at,

                u.blocked_by,
                u.blocked_at,

                u.created_at,
                u.updated_at,
                u.last_login,

                p.full_name,
                p.phone,
                p.telegram,

                p.country,
                p.company,
                p.experience,

                p.traffic_sources,
                p.campaign_types,

                p.website,
                p.description,
                p.terms_accepted

            FROM users u

            LEFT JOIN profiles p
                ON u.username = p.username

            WHERE u.username = ?
            AND u.role = 'user'
            """,
            (email,)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "User not found"
            )

        profile = dict(row)

        profile["email"] = profile["username"]

        profile["traffic_sources"] = parse_json_list(
            profile["traffic_sources"]
        )

        profile["campaign_types"] = parse_json_list(
            profile["campaign_types"]
        )

        profile["terms_accepted"] = bool(
            profile["terms_accepted"]
        )

        profile["blocked"] = bool(
            profile["blocked"]
        )

        profile["activity_logs"] = [

            dict(item)

            for item in c.execute(
                """
                SELECT

                    id,
                    performed_by,
                    action,
                    old_status,
                    new_status,
                    description,
                    created_at

                FROM user_activity_logs

                WHERE username = ?

                ORDER BY id DESC

                LIMIT 100
                """,
                (email,)
            )
        ]

        profile["offer_requests"] = [

            dict(item)

            for item in c.execute(
                """
                SELECT

                    a.slug,
                    a.status,
                    campaigns.name AS campaign_name

                FROM access_requests a

                JOIN campaigns
                    ON campaigns.slug = a.slug

                WHERE a.username = ?
                """,
                (email,)
            )
        ]

    return profile


# ==========================================
# APPROVE / REJECT / BLOCK USER
# ==========================================

@router.post("/users/{email}/status")
def user_status(
    email: str,
    status: str,
    reason: str = "",
    actor=Depends(require_admin)
):

    email = email.strip().lower()

    allowed_status = (
        "approved",
        "rejected",
        "blocked",
        "pending"
    )

    if status not in allowed_status:

        raise HTTPException(
            400,
            "Invalid status"
        )

    if len(reason) > 500:

        raise HTTPException(
            400,
            "Reason is too long"
        )

    with db() as c:

        row = c.execute(
            """
            SELECT status, blocked

            FROM users

            WHERE username = ?
            AND role = 'user'
            """,
            (email,)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "User not found"
            )

        old_status = row["status"]

        if (
            old_status == status
            and bool(row["blocked"]) == (status == "blocked")
        ):

            return {
                "ok": True,
                "message": f"User is already {status}",
                "status": status
            }

        if status == "approved":

            c.execute(
                """
                UPDATE users

                SET status = 'approved',
                    blocked = 0,
                    approved_by = ?,
                    approved_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?
                AND role = 'user'
                """,
                (actor, email)
            )

        elif status == "rejected":

            c.execute(
                """
                UPDATE users

                SET status = 'rejected',
                    blocked = 0,
                    rejected_by = ?,
                    rejected_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?
                AND role = 'user'
                """,
                (actor, email)
            )

        elif status == "blocked":

            c.execute(
                """
                UPDATE users

                SET status = 'blocked',
                    blocked = 1,
                    blocked_by = ?,
                    blocked_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?
                AND role = 'user'
                """,
                (actor, email)
            )

        else:

            c.execute(
                """
                UPDATE users

                SET status = 'pending',
                    blocked = 0,
                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?
                AND role = 'user'
                """,
                (email,)
            )

        log_user_activity(
            username=email,
            performed_by=actor,
            action=f"user_{status}",
            old_status=old_status,
            new_status=status,
            description=reason or f"Account marked as {status}",
            conn=c
        )

    return {
        "ok": True,
        "message": f"User successfully marked as {status}",
        "username": email,
        "old_status": old_status,
        "status": status,
        "performed_by": actor
    }


# ==========================================
# USER ACTIVITY HISTORY
# ==========================================

@router.get("/users/{email}/activity")
def user_activity(
    email: str,
    actor=Depends(require_admin)
):

    email = email.strip().lower()

    with db() as c:

        exists = c.execute(
            """
            SELECT 1
            FROM users
            WHERE username = ?
            AND role = 'user'
            """,
            (email,)
        ).fetchone()

        if not exists:

            raise HTTPException(
                404,
                "User not found"
            )

        rows = c.execute(
            """
            SELECT *

            FROM user_activity_logs

            WHERE username = ?

            ORDER BY id DESC

            LIMIT 200
            """,
            (email,)
        ).fetchall()

    return [dict(row) for row in rows]


# ==========================================
# ADMIN DASHBOARD COUNTS
# ==========================================

@router.get("/dashboard-stats")
def dashboard_stats(
    actor=Depends(require_admin)
):

    with db() as c:

        result = {
            "total_users": 0,
            "pending_users": 0,
            "approved_users": 0,
            "rejected_users": 0,
            "blocked_users": 0
        }

        rows = c.execute(
            """
            SELECT status, COUNT(*) AS total

            FROM users

            WHERE role = 'user'

            GROUP BY status
            """
        ).fetchall()

        for row in rows:

            result["total_users"] += row["total"]

            key = f"{row['status']}_users"

            if key in result:

                result[key] = row["total"]

        result["total_campaigns"] = c.execute(
            "SELECT COUNT(*) FROM campaigns"
        ).fetchone()[0]

        result["active_campaigns"] = c.execute(
            """
            SELECT COUNT(*)
            FROM campaigns
            WHERE active = 1
            """
        ).fetchone()[0]

        result["pending_requests"] = c.execute(
            """
            SELECT COUNT(*)
            FROM access_requests
            WHERE status = 'pending'
            """
        ).fetchone()[0]

        result["approved_requests"] = c.execute(
            """
            SELECT COUNT(*)
            FROM access_requests
            WHERE status = 'approved'
            """
        ).fetchone()[0]

        result["total_clicks"] = c.execute(
            "SELECT COUNT(*) FROM clicks"
        ).fetchone()[0]

        result["total_conversions"] = c.execute(
            "SELECT COUNT(*) FROM conversions"
        ).fetchone()[0]

    return result


# ==========================================
# GET AVAILABLE OFFERS
# ==========================================

@router.get("/offers")
def offers(
    user=Depends(current_user)
):

    with db() as c:

        rows = c.execute(
            """
            SELECT

                campaigns.slug,
                campaigns.name,
                campaigns.referral_reward,
                campaigns.campaign_type,
                campaigns.currency,
                campaigns.description,
                campaigns.preview_url,
                campaigns.countries,
                campaigns.operating_systems,
                campaigns.devices,
                campaigns.traffic_sources,
                campaigns.start_date,
                campaigns.end_date,

                COALESCE(
                    a.status,
                    'available'
                ) AS status

            FROM campaigns

            LEFT JOIN access_requests a

                ON a.slug = campaigns.slug

                AND a.username = ?

            WHERE campaigns.active = 1
            AND campaigns.campaign_status = 'active'
            AND campaigns.access_type = 'approval'
            AND campaigns.currency = 'INR'
            AND (campaigns.start_date IS NULL OR campaigns.start_date = '' OR date(campaigns.start_date) <= date('now'))
            AND (campaigns.end_date IS NULL OR campaigns.end_date = '' OR date(campaigns.end_date) >= date('now'))
            AND EXISTS (SELECT 1 FROM users owner_account WHERE owner_account.username = campaigns.owner AND owner_account.status = 'approved' AND owner_account.blocked = 0)

            ORDER BY campaigns.name
            """,
            (user,)
        ).fetchall()

    result = [dict(row) for row in rows]
    for row in result:
        for key in ("countries", "operating_systems", "devices", "traffic_sources"):
            row[key] = parse_json_list(row[key])
    return result


# ==========================================
# REQUEST OFFER ACCESS
# ==========================================

@router.post("/offers/{slug}/request")
def request_offer(
    slug: str,
    user=Depends(current_user)
):

    with db() as c:

        c.execute("BEGIN IMMEDIATE")
        campaign = c.execute(
            """
            SELECT 1

            FROM campaigns

            WHERE slug = ?
            AND campaigns.active = 1
            AND campaigns.campaign_status = 'active'
            AND campaigns.access_type = 'approval'
            AND campaigns.currency = 'INR'
            AND (campaigns.start_date IS NULL OR campaigns.start_date = '' OR date(campaigns.start_date) <= date('now'))
            AND (campaigns.end_date IS NULL OR campaigns.end_date = '' OR date(campaigns.end_date) >= date('now'))
            AND EXISTS (SELECT 1 FROM users owner_account WHERE owner_account.username = campaigns.owner AND owner_account.status = 'approved' AND owner_account.blocked = 0)
            """,
            (slug,)
        ).fetchone()

        if not campaign:

            raise HTTPException(
                404,
                "Offer unavailable"
            )

        existing = c.execute(
            """
            SELECT status

            FROM access_requests

            WHERE username = ?
            AND slug = ?
            """,
            (user, slug)
        ).fetchone()

        if existing:

            return {
                "ok": True,
                "message": "Offer request already exists",
                "status": existing["status"]
            }

        c.execute(
            """
            INSERT INTO access_requests (
                username,
                slug,
                status
            )

            VALUES (?, ?, 'pending')
            """,
            (user, slug)
        )

        log_user_activity(
            username=user,
            performed_by=user,
            action="offer_requested",
            new_status="pending",
            description=f"Requested offer: {slug}",
            conn=c
        )

    return {
        "ok": True,
        "message": "Offer access requested successfully",
        "status": "pending"
    }


# ==========================================
# GET ALL OFFER REQUESTS
# ==========================================

@router.get("/requests")
def requests(
    actor=Depends(require_admin)
):

    with db() as c:

        rows = c.execute(
            """
            SELECT

                a.username,
                a.slug,
                a.status,

                campaigns.name AS campaign_name,

                profiles.full_name,
                profiles.company,
                profiles.country,

                users.status AS user_status

            FROM access_requests a

            JOIN campaigns
                ON campaigns.slug = a.slug

            JOIN users
                ON users.username = a.username

            LEFT JOIN profiles
                ON profiles.username = a.username

            ORDER BY

                CASE a.status

                    WHEN 'pending' THEN 0

                    WHEN 'approved' THEN 1

                    ELSE 2

                END
            """
        ).fetchall()

    return [dict(row) for row in rows]


# ==========================================
# APPROVE / REJECT OFFER ACCESS
# ==========================================

@router.post("/requests/{slug}/{email}")
def approve_offer(
    slug: str,
    email: str,
    approve: bool,
    actor=Depends(require_admin)
):

    email = email.strip().lower()

    new_status = (
        "approved" if approve else "rejected"
    )

    with db() as c:

        c.execute("BEGIN IMMEDIATE")

        row = c.execute(
            """
            SELECT

                a.status,

                users.status AS user_status,

                users.blocked,

                CASE WHEN campaigns.active = 1
            AND campaigns.campaign_status = 'active'
            AND campaigns.access_type = 'approval'
            AND campaigns.currency = 'INR'
            AND (campaigns.start_date IS NULL OR campaigns.start_date = '' OR date(campaigns.start_date) <= date('now'))
            AND (campaigns.end_date IS NULL OR campaigns.end_date = '' OR date(campaigns.end_date) >= date('now'))
            AND EXISTS (SELECT 1 FROM users owner_account WHERE owner_account.username = campaigns.owner AND owner_account.status = 'approved' AND owner_account.blocked = 0) THEN 1 ELSE 0 END AS active

            FROM access_requests a

            JOIN users
                ON users.username = a.username

            JOIN campaigns
                ON campaigns.slug = a.slug

            WHERE a.slug = ?
            AND a.username = ?
            """,
            (slug, email)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "Request not found"
            )

        if approve and (
            row["user_status"] != "approved"
            or row["blocked"]
            or not row["active"]
        ):

            raise HTTPException(
                403,
                "User or campaign is unavailable"
            )

        if row["status"] == new_status:

            return {
                "ok": True,
                "status": new_status
            }

        c.execute(
            """
            UPDATE access_requests

            SET status = ?

            WHERE slug = ?
            AND username = ?
            """,
            (new_status, slug, email)
        )

        log_user_activity(
            username=email,
            performed_by=actor,
            action=f"offer_{new_status}",
            old_status=row["status"],
            new_status=new_status,
            description=f"Offer: {slug}",
            conn=c
        )

    return {
        "ok": True,
        "message": f"Offer request {new_status}",
        "status": new_status
    }


# ==========================================
# GENERATE APPROVED OFFER TRACKING LINK
# ==========================================

@router.post("/offers/{slug}/link")
def link(
    slug: str,
    user=Depends(current_user)
):

    with db() as c:

        c.execute("BEGIN IMMEDIATE")

        allowed = c.execute(
            """
            SELECT 1

            FROM access_requests

            JOIN campaigns USING(slug)

            WHERE username = ?

            AND slug = ?

            AND status = 'approved'

            AND campaigns.active = 1
            AND campaigns.campaign_status = 'active'
            AND campaigns.access_type = 'approval'
            AND campaigns.currency = 'INR'
            AND (campaigns.start_date IS NULL OR campaigns.start_date = '' OR date(campaigns.start_date) <= date('now'))
            AND (campaigns.end_date IS NULL OR campaigns.end_date = '' OR date(campaigns.end_date) >= date('now'))
            AND EXISTS (SELECT 1 FROM users owner_account WHERE owner_account.username = campaigns.owner AND owner_account.status = 'approved' AND owner_account.blocked = 0)
            """,
            (user, slug)
        ).fetchone()

        if not allowed:

            raise HTTPException(
                403,
                "Offer approval required"
            )

        c.execute(
            """
            INSERT OR IGNORE INTO referrals (
                code,
                slug,
                created_by
            )

            VALUES (?, ?, ?)
            """,
            (
                secrets.token_urlsafe(24),
                slug,
                user
            )
        )

        row = c.execute(
            """
            SELECT code

            FROM referrals

            WHERE slug = ?
            AND created_by = ?
            """,
            (slug, user)
        ).fetchone()

        if not row:

            raise HTTPException(
                500,
                "Unable to generate tracking link"
            )

        code = row["code"]

    return {
        "ok": True,
        "slug": slug,
        "code": code,
        "link": f"/offer/{slug}?refer={code}"
    }


# ==========================================
# AFFILIATE DASHBOARD STATISTICS
# ==========================================

@router.get("/stats")
def stats(
    user=Depends(current_user)
):

    with db() as c:

        rows = [

            dict(row)

            for row in c.execute(
                """
                SELECT

                    c.slug,
                    c.name,
                    c.referral_reward,

                    (
                        SELECT COUNT(*)

                        FROM clicks k

                        JOIN referrals r
                            ON k.code = r.code

                        WHERE r.created_by = ?

                        AND k.slug = c.slug

                    ) AS clicks,

                    (
                        SELECT COUNT(*)

                        FROM conversions v

                        JOIN public_visits p
                            USING(token)

                        JOIN referrals r
                            ON p.code = r.code

                        WHERE r.created_by = ?

                        AND p.slug = c.slug

                        AND v.status = 'approved'

                    ) AS conversions,

                    (
                        SELECT COALESCE(
                            SUM(pay.amount_paise),
                            0
                        )

                        FROM payouts pay

                        JOIN public_visits p
                            USING(token)

                        JOIN referrals r
                            ON p.code = r.code

                        JOIN conversions v
                            USING(token)

                        WHERE r.created_by = ?

                        AND p.slug = c.slug

                        AND pay.kind = 'referral'

                        AND v.status = 'approved'

                        AND pay.status IN (
                            'pending',
                            'paid'
                        )

                    ) AS earnings_paise

                FROM campaigns c

                JOIN access_requests a
                    USING(slug)

                WHERE a.username = ?

                AND (a.status = 'approved' OR EXISTS (SELECT 1 FROM referrals rr WHERE rr.slug = c.slug AND rr.created_by = a.username))
                """,
                (user, user, user, user)
            )
        ]

        balance = c.execute(
            """
            SELECT COALESCE(
                SUM(pay.amount_paise),
                0
            )

            FROM payouts pay

            JOIN public_visits p
                USING(token)

            JOIN referrals r
                ON p.code = r.code

            WHERE r.created_by = ?

            AND pay.kind = 'referral'

            AND pay.status = 'pending'
            """,
            (user,)
        ).fetchone()[0]

        paid = c.execute(
            """
            SELECT COALESCE(
                SUM(pay.amount_paise),
                0
            )

            FROM payouts pay

            JOIN public_visits p
                USING(token)

            JOIN referrals r
                ON p.code = r.code

            WHERE r.created_by = ?

            AND pay.kind = 'referral'

            AND pay.status = 'paid'
            """,
            (user,)
        ).fetchone()[0]

    total_clicks = sum(
        row["clicks"] for row in rows
    )

    total_conversions = sum(
        row["conversions"] for row in rows
    )

    total_earnings = sum(
        row["earnings_paise"] for row in rows
    )

    for row in rows:

        row["conversion_rate"] = round(

            row["conversions"] / row["clicks"] * 100,

            2

        ) if row["clicks"] else 0

        row["earnings"] = round(
            row["earnings_paise"] / 100,
            2
        )

    conversion_rate = round(

        total_conversions / total_clicks * 100,

        2

    ) if total_clicks else 0

    return {

        "offers": rows,

        "total_offers": len(rows),

        "total_clicks": total_clicks,

        "total_conversions": total_conversions,

        "conversion_rate": conversion_rate,

        "total_earnings_paise": total_earnings,

        "total_earnings": total_earnings / 100,

        "balance_paise": balance,

        "balance": balance / 100,

        "pending_balance": balance / 100,

        "paid_paise": paid,

        "paid_balance": paid / 100

    }
