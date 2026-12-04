
import json

from fastapi import APIRouter, Depends, HTTPException

from app.database import db, log_user_activity

from app.security import require_admin, admin_email


router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)]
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
# ADMIN DASHBOARD OVERVIEW
# ==========================================

@router.get("/overview")
def overview():

    with db() as c:

        clients = [

            dict(row)

            for row in c.execute(
                """
                SELECT

                    u.username,
                    u.blocked,
                    u.role,
                    u.status,

                    u.approved_by,
                    u.approved_at,

                    u.rejected_by,
                    u.rejected_at,

                    u.blocked_by,
                    u.blocked_at,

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

                AND u.username != ?

                ORDER BY u.created_at DESC
                """,
                (admin_email(),)
            )
        ]


        campaigns = [

            dict(row)

            for row in c.execute(
                """
                SELECT

                    slug,
                    name,
                    owner,
                    active,
                    reward,
                    referral_reward, advertiser, campaign_type,
                    revenue, currency, campaign_status, access_type,
                    start_date, end_date, created_at, updated_at

                FROM campaigns

                ORDER BY name
                """
            )
        ]


        conversions = [

            dict(row)

            for row in c.execute(
                """
                SELECT

                    conversions.*,

                    public_visits.slug

                FROM conversions

                JOIN public_visits USING(token)

                ORDER BY conversions.created_at DESC
                """
            )
        ]


        payouts = [

            dict(row)

            for row in c.execute(
                """
                SELECT *

                FROM payouts
                """
            )
        ]


        offer_requests = [

            dict(row)

            for row in c.execute(
                """
                SELECT

                    a.username,
                    a.slug,
                    a.status,

                    campaigns.name AS campaign_name,

                    profiles.full_name

                FROM access_requests a

                JOIN campaigns

                    ON campaigns.slug = a.slug

                LEFT JOIN profiles

                    ON profiles.username = a.username
                """
            )
        ]


        total_clicks = c.execute(
            """
            SELECT COUNT(*) AS total_clicks
            FROM clicks
            """
        ).fetchone()["total_clicks"]


        pending_payout = c.execute(
            """
            SELECT COALESCE(SUM(amount_paise), 0) AS amount_paise

            FROM payouts

            WHERE status = 'pending'
            """
        ).fetchone()["amount_paise"]


        paid_payout = c.execute(
            """
            SELECT COALESCE(SUM(amount_paise), 0) AS amount_paise

            FROM payouts

            WHERE status = 'paid'
            """
        ).fetchone()["amount_paise"]


    # ======================================
    # DASHBOARD STATISTICS
    # ======================================

    statistics = {

        "total_users": len(clients),

        "pending_users": sum(
            u["status"] == "pending"
            and not u["blocked"]
            for u in clients
        ),

        "approved_users": sum(
            u["status"] == "approved"
            and not u["blocked"]
            for u in clients
        ),

        "rejected_users": sum(
            u["status"] == "rejected"
            and not u["blocked"]
            for u in clients
        ),

        "blocked_users": sum(
            bool(u["blocked"])
            or u["status"] == "blocked"
            for u in clients
        ),

        "total_campaigns": len(campaigns),

        "active_campaigns": sum(
            bool(c["active"])
            for c in campaigns
        ),

        "inactive_campaigns": sum(
            not c["active"]
            for c in campaigns
        ),

        "total_clicks": total_clicks,

        "total_conversions": len(conversions),

        "approved_conversions": sum(
            c["status"] == "approved"
            for c in conversions
        ),

        "pending_conversions": sum(
            c["status"] == "pending"
            for c in conversions
        ),

        "rejected_conversions": sum(
            c["status"] == "rejected"
            for c in conversions
        ),

        "pending_offer_requests": sum(
            r["status"] == "pending"
            for r in offer_requests
        ),

        "approved_offer_requests": sum(
            r["status"] == "approved"
            for r in offer_requests
        ),

        "pending_payout_paise": pending_payout,

        "paid_payout_paise": paid_payout,

        "pending_payout": pending_payout / 100,

        "paid_payout": paid_payout / 100

    }


    for status in ("paused", "draft", "archived"):
        statistics[f"{status}_campaigns"] = sum(
            c["campaign_status"] == status for c in campaigns
        )

    statistics["conversion_rate"] = round(

        statistics["approved_conversions"]
        / total_clicks * 100,

        2

    ) if total_clicks else 0


    return {

        "clients": clients,

        "campaigns": campaigns,

        "conversions": conversions,

        "payouts": payouts,

        "offer_requests": offer_requests,

        "statistics": statistics

    }


# ==========================================
# VIEW COMPLETE AFFILIATE PROFILE
# ==========================================

@router.get("/user-profile/{username}")
def user_profile(username: str):

    username = username.strip().lower()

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
            (username,)
        ).fetchone()


        if not row:

            raise HTTPException(
                status_code=404,
                detail="User not found"
            )


        profile = dict(row)

        profile["email"] = profile["username"]

        profile["blocked"] = bool(
            profile["blocked"]
        )

        profile["terms_accepted"] = bool(
            profile["terms_accepted"]
        )

        profile["traffic_sources"] = parse_json_list(
            profile["traffic_sources"]
        )

        profile["campaign_types"] = parse_json_list(
            profile["campaign_types"]
        )


        # User activity history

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
                (username,)
            )
        ]


        # User campaign access

        profile["offer_requests"] = [

            dict(item)

            for item in c.execute(
                """
                SELECT

                    a.slug,
                    a.status,

                    campaigns.name AS campaign_name,

                    campaigns.referral_reward

                FROM access_requests a

                JOIN campaigns

                    ON campaigns.slug = a.slug

                WHERE a.username = ?
                """,
                (username,)
            )
        ]


    return profile


# ==========================================
# BLOCK / UNBLOCK AFFILIATE USER
# ==========================================

@router.post("/clients/{username}/block")
def block(
    username: str,
    blocked: bool = True,
    actor=Depends(require_admin)
):

    username = username.strip().lower()

    if username == admin_email().strip().lower():

        raise HTTPException(
            status_code=400,
            detail="Cannot block Super Admin"
        )


    with db() as c:

        row = c.execute(
            """
            SELECT status, blocked

            FROM users

            WHERE username = ?

            AND role = 'user'
            """,
            (username,)
        ).fetchone()


        if not row:

            raise HTTPException(
                status_code=404,
                detail="Client not found"
            )


        old_status = row["status"]


        # Block user

        if blocked:

            new_status = "blocked"

            c.execute(
                """
                UPDATE users

                SET

                    blocked = 1,

                    status = 'blocked',

                    blocked_by = ?,

                    blocked_at = CURRENT_TIMESTAMP,

                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?

                AND role = 'user'
                """,
                (actor, username)
            )


        # Unblock user

        else:

            # Restore previous account status.
            # Unblocking must not automatically approve
            # an account that was never approved.

            previous = c.execute(
                """
                SELECT old_status

                FROM user_activity_logs

                WHERE username = ?

                AND new_status = 'blocked'

                AND action IN (
                    'user_blocked',
                    'user_status_changed'
                )

                AND old_status IN (
                    'approved',
                    'pending',
                    'rejected'
                )

                ORDER BY id DESC

                LIMIT 1
                """,
                (username,)
            ).fetchone()


            if old_status in (
                "approved",
                "pending",
                "rejected"
            ):

                new_status = old_status

            elif previous:

                new_status = previous["old_status"]

            else:

                new_status = "pending"


            c.execute(
                """
                UPDATE users

                SET

                    blocked = 0,

                    status = ?,

                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?

                AND role = 'user'
                """,
                (new_status, username)
            )


        if (
            old_status != new_status
            or bool(row["blocked"]) != blocked
        ):

            log_user_activity(

                username=username,

                performed_by=actor,

                action=(
                    "user_blocked"
                    if blocked
                    else "user_unblocked"
                ),

                old_status=old_status,

                new_status=new_status,

                description=(
                    "Account blocked by administrator"
                    if blocked
                    else "Account unblocked by administrator"
                ),

                conn=c
            )


    return {

        "ok": True,

        "username": username,

        "blocked": blocked,

        "status": new_status,

        "message": (
            "User blocked successfully"
            if blocked
            else "User unblocked successfully"
        )

    }


# ==========================================
# ACTIVATE / DEACTIVATE CAMPAIGN
# ==========================================

@router.post("/campaigns/{slug}/active")
def active(
    slug: str,
    active: bool
):

    with db() as c:

        campaign = c.execute(
            """
            SELECT slug, name, active, campaign_status

            FROM campaigns

            WHERE slug = ?
            """,
            (slug,)
        ).fetchone()


        if not campaign:

            raise HTTPException(
                status_code=404,
                detail="Campaign not found"
            )


        new_status = ("active" if active else
                      campaign["campaign_status"] if campaign["campaign_status"] in ("draft", "archived")
                      else "paused")

        c.execute(
            """
            UPDATE campaigns

            SET active = ?, campaign_status = ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE slug = ?
            """,
            (int(active), new_status, slug)
        )


    return {

        "ok": True,

        "slug": slug,

        "name": campaign["name"],

        "active": active,
        "campaign_status": new_status,

        "message": (
            "Campaign activated successfully"
            if active
            else "Campaign deactivated successfully"
        )

    }


# ==========================================
# RECENT ADMIN ACTIVITY
# ==========================================

@router.get("/activity")
def recent_activity(
    limit: int = 100
):

    limit = max(1, min(limit, 500))

    with db() as c:

        rows = c.execute(
            """
            SELECT

                logs.id,
                logs.username,
                logs.performed_by,
                logs.action,
                logs.old_status,
                logs.new_status,
                logs.description,
                logs.created_at,

                users.role AS actor_role

            FROM user_activity_logs logs

            JOIN users

                ON users.username = logs.performed_by

            WHERE users.role IN (
                'admin',
                'superadmin'
            )

            ORDER BY logs.id DESC

            LIMIT ?
            """,
            (limit,)
        ).fetchall()


    return [dict(row) for row in rows]


# ==========================================
# GET PENDING AFFILIATE APPLICATIONS
# ==========================================

@router.get("/pending-users")
def pending_users():

    with db() as c:

        rows = c.execute(
            """
            SELECT

                u.username,
                u.status,
                u.created_at,

                p.full_name,
                p.phone,
                p.telegram,

                p.country,
                p.company,
                p.experience,

                p.traffic_sources,
                p.campaign_types,

                p.website,
                p.description

            FROM users u

            LEFT JOIN profiles p

                ON p.username = u.username

            WHERE u.role = 'user'

            AND u.status = 'pending'

            AND u.blocked = 0

            ORDER BY u.created_at DESC
            """
        ).fetchall()


    result = []

    for row in rows:

        user = dict(row)

        user["traffic_sources"] = parse_json_list(
            user["traffic_sources"]
        )

        user["campaign_types"] = parse_json_list(
            user["campaign_types"]
        )

        result.append(user)


    return result
