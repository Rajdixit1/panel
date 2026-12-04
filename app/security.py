
import os
import secrets
import hmac

from fastapi import Depends, HTTPException

from app.database import db
from app.routers.users import current_user, digest


# ==========================================
# SUPER ADMIN CONFIGURATION
# ==========================================

def admin_email():

    return os.getenv(
        "ADMIN_EMAIL",
        ""
    ).strip().lower()


# ==========================================
# GET ACCOUNT INFORMATION
# ==========================================

def get_account(username):

    with db() as c:

        row = c.execute(
            """
            SELECT
                username,
                role,
                status,
                blocked

            FROM users

            WHERE username = ?
            """,
            (username,)
        ).fetchone()

    if not row:

        raise HTTPException(
            status_code=401,
            detail="Account not found"
        )

    if row["blocked"] or row["status"] == "blocked":

        raise HTTPException(
            status_code=403,
            detail="Account blocked"
        )

    if row["status"] != "approved":

        raise HTTPException(
            status_code=403,
            detail="Account is not approved"
        )

    return dict(row)


# ==========================================
# ADMIN ACCESS
# ==========================================

def require_admin(
    user=Depends(current_user)
):

    account = get_account(user)

    if account["role"] not in (
        "admin",
        "superadmin"
    ):

        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return user


# ==========================================
# SUPER ADMIN ACCESS
# ==========================================

def require_superadmin(
    user=Depends(current_user)
):

    account = get_account(user)

    if account["role"] != "superadmin":

        raise HTTPException(
            status_code=403,
            detail="Super Admin access required"
        )

    return user


# ==========================================
# AFFILIATE USER ACCESS
# ==========================================

def require_user(
    user=Depends(current_user)
):

    account = get_account(user)

    if account["role"] != "user":

        raise HTTPException(
            status_code=403,
            detail="Affiliate user access required"
        )

    return user


# ==========================================
# CAMPAIGN MANAGEMENT ACCESS
# ==========================================

def require_campaign_manager(
    user=Depends(require_admin)
):

    return user


# ==========================================
# INITIALIZE SUPER ADMIN
# ==========================================

def bootstrap_admin():

    email = admin_email()

    password = os.getenv(
        "ADMIN_PASSWORD",
        ""
    )

    if not email and not password:

        print(
            "[WARNING] Super Admin credentials not configured"
        )

        return


    # Validate environment configuration

    if (
        "@" not in email
        or len(password) < 12
        or len(password) > 128
    ):

        raise RuntimeError(
            "Set valid ADMIN_EMAIL and ADMIN_PASSWORD "
            "(12-128 characters)"
        )


    with db() as c:

        # Lock database during initialization

        c.execute("BEGIN IMMEDIATE")


        # ==================================
        # CHECK EXISTING SUPER ADMIN
        # ==================================

        existing = c.execute(
            """
            SELECT username

            FROM users

            WHERE role = 'superadmin'
            """
        ).fetchone()

        if existing and existing["username"] != email:

            raise RuntimeError(
                "Super Admin already configured. "
                "Explicit migration is required."
            )


        # ==================================
        # CHECK CONFIGURED ACCOUNT
        # ==================================

        row = c.execute(
            """
            SELECT

                username,
                password,
                role,
                status,
                blocked

            FROM users

            WHERE username = ?
            """,
            (email,)
        ).fetchone()


        if row:

            # Verify existing password

            try:

                old_salt, old_hash = (
                    row["password"].split(":", 1)
                )

                valid_password = hmac.compare_digest(

                    digest(password, old_salt),

                    old_hash

                )

            except (ValueError, TypeError):

                valid_password = False


            if not valid_password:

                raise RuntimeError(
                    "Configured Super Admin password "
                    "does not match the existing account."
                )


            # Prevent accidental privilege escalation

            if row["role"] != "superadmin":

                raise RuntimeError(
                    "Configured Super Admin email belongs "
                    "to an existing non-Super-Admin account. "
                    "Explicit migration is required."
                )


            # Restore configured Super Admin access

            c.execute(
                """
                UPDATE users

                SET

                    status = 'approved',

                    blocked = 0,

                    approved_at = COALESCE(
                        approved_at,
                        CURRENT_TIMESTAMP
                    ),

                    updated_at = CURRENT_TIMESTAMP

                WHERE username = ?

                AND role = 'superadmin'
                """,
                (email,)
            )

            print("[OK] Super Admin verified")


        else:

            # ==================================
            # CREATE NEW SUPER ADMIN
            # ==================================

            salt = secrets.token_hex(16)

            hashed_password = (
                salt + ":" + digest(password, salt)
            )

            c.execute(
                """
                INSERT INTO users (

                    username,
                    password,
                    role,
                    status,
                    blocked,
                    approved_at,
                    created_at,
                    updated_at

                )

                VALUES (

                    ?,
                    ?,
                    'superadmin',
                    'approved',
                    0,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP

                )
                """,
                (
                    email,
                    hashed_password
                )
            )


            # Create Super Admin profile

            c.execute(
                """
                INSERT INTO profiles (

                    username,
                    full_name,
                    phone,
                    telegram,
                    created_at,
                    updated_at

                )

                VALUES (

                    ?,
                    'Super Admin',
                    '',
                    '',
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP

                )
                """,
                (email,)
            )

            print("[OK] Super Admin created successfully")


# ==========================================
# ROLE PERMISSION CONFIGURATION
# ==========================================

ROLE_PERMISSIONS = {

    "superadmin": {

        "create_admin",
        "manage_admins",
        "view_users",
        "approve_users",
        "reject_users",
        "block_users",
        "create_campaign",
        "manage_campaigns",
        "approve_offers",
        "view_reports",
        "manage_payouts",
        "view_activity"

    },

    "admin": {

        "view_users",
        "approve_users",
        "reject_users",
        "block_users",
        "create_campaign",
        "manage_campaigns",
        "approve_offers",
        "view_reports",
        "manage_payouts",
        "view_activity"

    },

    "user": {

        "view_offers",
        "request_offer",
        "generate_tracking_link",
        "view_own_reports",
        "view_own_wallet",
        "request_withdrawal",
        "view_own_profile"

    }

}


# ==========================================
# CHECK SPECIFIC PERMISSION
# ==========================================

def has_permission(username, permission):

    account = get_account(username)

    permissions = ROLE_PERMISSIONS.get(
        account["role"],
        set()
    )

    return permission in permissions


# ==========================================
# PERMISSION DEPENDENCY
# ==========================================

def require_permission(permission):

    def permission_checker(
        user=Depends(current_user)
    ):

        if not has_permission(user, permission):

            raise HTTPException(
                status_code=403,
                detail="Permission denied"
            )

        return user

    return permission_checker
