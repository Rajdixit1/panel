
import os
import sqlite3
from psycopg import IntegrityError as PostgresIntegrityError
from psycopg.errors import UniqueViolation
import secrets
import hashlib
import hmac
import json

from fastapi import (
    APIRouter,
    Request,
    HTTPException,
    Depends
)

from app.database import db, log_user_activity
from app.models import Credentials, Registration


router = APIRouter(
    prefix="/api/users",
    tags=["users"]
)


# ==========================================
# CHECK AUTHENTICATED USER
# ==========================================

def session_user(request: Request):

    user = request.session.get("user")

    if not user:

        raise HTTPException(
            status_code=401,
            detail="Login required"
        )

    with db() as c:

        row = c.execute(
            """
            SELECT blocked, status
            FROM users
            WHERE username = ?
            """,
            (user,)
        ).fetchone()

    if (
        not row
        or row["blocked"]
        or row["status"] in ("blocked", "rejected")
    ):

        request.session.clear()

        raise HTTPException(
            status_code=403,
            detail="Account unavailable"
        )

    return user


# ==========================================
# CHECK APPROVED USER
# ==========================================

def current_user(request: Request):

    user = session_user(request)

    with db() as c:

        row = c.execute(
            """
            SELECT status, blocked
            FROM users
            WHERE username = ?
            """,
            (user,)
        ).fetchone()

    if not row:

        request.session.clear()

        raise HTTPException(
            status_code=401,
            detail="Account not found"
        )

    if row["blocked"] or row["status"] != "approved":

        raise HTTPException(
            status_code=403,
            detail="Account pending approval"
        )

    return user


# ==========================================
# SECURE PASSWORD HASHING
# ==========================================

def digest(password, salt):

    return hashlib.scrypt(
        password.encode(),
        salt=bytes.fromhex(salt),
        n=16384,
        r=8,
        p=1
    ).hex()


# ==========================================
# SAFE JSON LIST PARSER
# ==========================================

def parse_json_list(value):

    try:

        result = json.loads(value or "[]")

        return result if isinstance(result, list) else []

    except (ValueError, TypeError):

        return []


# ==========================================
# REGISTER NEW AFFILIATE ACCOUNT
# ==========================================

@router.post("/register", status_code=201)
def register(data: Registration):

    if os.getenv(
        "ALLOW_REGISTRATION",
        "true"
    ).lower() != "true":

        raise HTTPException(
            status_code=403,
            detail="Registration is currently disabled."
        )


    # Personal information

    email = str(data.email).strip().lower()

    full_name = data.full_name.strip()

    phone = data.phone.strip()

    telegram = data.telegram.strip()

    country = data.country.strip()

    company = data.company.strip()


    # Affiliate information

    experience = data.experience

    traffic_sources = json.dumps(
        data.traffic_sources,
        ensure_ascii=False
    )

    campaign_types = json.dumps(
        data.campaign_types,
        ensure_ascii=False
    )

    website = (
        str(data.website)
        if data.website
        else ""
    )

    description = data.description.strip()

    terms_accepted = int(data.terms_accepted)


    # Reserved Super Admin account

    if email == os.getenv(
        "ADMIN_EMAIL",
        ""
    ).strip().lower():

        raise HTTPException(
            status_code=403,
            detail="Reserved account"
        )


    # Full name validation

    if len(full_name) < 2:

        raise HTTPException(
            status_code=400,
            detail="Please enter a valid full name."
        )


    # Password validation

    if data.password != data.confirm_password:

        raise HTTPException(
            status_code=400,
            detail="Passwords do not match."
        )


    # Registration confirmation

    if not data.terms_accepted:

        raise HTTPException(
            status_code=400,
            detail="Please confirm your registration details."
        )


    # Generate secure password hash

    salt = secrets.token_hex(16)

    hashed_password = (
        salt + ":" + digest(data.password, salt)
    )


    try:

        with db() as c:

            # Check existing account

            existing_user = c.execute(
                """
                SELECT username
                FROM users
                WHERE username = ?
                """,
                (email,)
            ).fetchone()

            if existing_user:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Email already registered. "
                        "Please sign in."
                    )
                )


            # ==================================
            # SAVE LOGIN ACCOUNT
            # ==================================

            c.execute(
                """
                INSERT INTO users (

                    username,
                    password,
                    role,
                    status,
                    blocked,
                    created_at,
                    updated_at

                )

                VALUES (
                    ?, ?, ?, ?, ?,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                )
                """,
                (
                    email,
                    hashed_password,
                    "user",
                    "pending",
                    0
                )
            )


            # ==================================
            # SAVE COMPLETE AFFILIATE PROFILE
            # ==================================

            c.execute(
                """
                INSERT INTO profiles (

                    username,
                    full_name,
                    phone,
                    telegram,

                    country,
                    company,
                    experience,

                    traffic_sources,
                    campaign_types,

                    website,
                    description,
                    terms_accepted,

                    created_at,
                    updated_at

                )

                VALUES (
                    ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?,
                    ?, ?, ?,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                )
                """,
                (
                    email,
                    full_name,
                    phone,
                    telegram,

                    country,
                    company,
                    experience,

                    traffic_sources,
                    campaign_types,

                    website,
                    description,
                    terms_accepted
                )
            )


            # ==================================
            # REGISTRATION ACTIVITY LOG
            # ==================================

            log_user_activity(

                username=email,

                performed_by=email,

                action="registration",

                old_status=None,

                new_status="pending",

                description=(
                    "New affiliate account registered"
                ),

                conn=c
            )


    except (sqlite3.IntegrityError, PostgresIntegrityError) as error:

        if (
            isinstance(error, sqlite3.IntegrityError)
            and "UNIQUE constraint failed: users.username" in str(error)
        ) or (
            isinstance(error, UniqueViolation)
            and error.diag.table_name == "users"
            and error.diag.constraint_name == "users_pkey"
        ):

            raise HTTPException(
                status_code=409,
                detail="Account already exists."
            )

        raise HTTPException(
            status_code=500,
            detail="Unable to create account."
        )


    return {

        "success": True,

        "message": (
            "Account created successfully. "
            "Please wait for administrator approval."
        ),

        "username": email,

        "email": email,

        "full_name": full_name,

        "role": "user",

        "status": "pending"

    }


# ==========================================
# LOGIN ACCOUNT
# ==========================================

@router.post("/login")
def login(data: Credentials, request: Request):

    username = data.username.strip()

    if "@" in username:

        username = username.lower()


    # Get account information

    with db() as c:

        row = c.execute(
            """
            SELECT

                users.username,
                users.password,
                users.blocked,
                users.role,
                users.status,

                users.approved_by,
                users.approved_at,

                profiles.full_name

            FROM users

            LEFT JOIN profiles
                ON users.username = profiles.username

            WHERE users.username = ?
            """,
            (username,)
        ).fetchone()


    # ======================================
    # PASSWORD VERIFICATION
    # ======================================

    try:

        salt, expected = (

            row["password"].split(":", 1)

            if row

            else ("00" * 16, "0" * 128)

        )

        valid_password = hmac.compare_digest(

            digest(data.password, salt),

            expected

        )

    except (ValueError, TypeError):

        valid_password = False


    if not row or not valid_password:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )


    # ======================================
    # CHECK ACCOUNT STATUS
    # ======================================

    if row["blocked"] or row["status"] == "blocked":

        raise HTTPException(
            status_code=403,
            detail="Your account has been blocked."
        )


    if row["status"] == "rejected":

        raise HTTPException(
            status_code=403,
            detail="Your account registration was rejected."
        )


    # ======================================
    # UPDATE LAST LOGIN
    # ======================================

    with db() as c:

        result = c.execute(
            """
            UPDATE users

            SET last_login = CURRENT_TIMESTAMP

            WHERE username = ?

            AND blocked = 0

            AND status IN ('pending', 'approved')
            """,
            (row["username"],)
        )

        if result.rowcount != 1:

            raise HTTPException(
                status_code=403,
                detail="Account unavailable"
            )

        account = c.execute(
            """
            SELECT role, status
            FROM users
            WHERE username = ?
            """,
            (row["username"],)
        ).fetchone()

        log_user_activity(

            username=row["username"],

            performed_by=row["username"],

            action="login",

            old_status=account["status"],

            new_status=account["status"],

            description="Account login successful",

            conn=c
        )


    # ======================================
    # CREATE AUTHENTICATED SESSION
    # ======================================

    request.session.clear()

    request.session["user"] = row["username"]


    # Redirect destination

    if account["status"] == "pending":

        redirect_url = "/pending"

    elif account["role"] == "superadmin":

        redirect_url = "/superadmin/dashboard"

    elif account["role"] == "admin":

        redirect_url = "/admin/dashboard"

    else:

        redirect_url = "/dashboard"


    return {

        "success": True,

        "message": "Login successful.",

        "role": account["role"],

        "status": account["status"],

        "username": row["username"],

        "full_name": (
            row["full_name"] or row["username"]
        ),

        "redirect_url": redirect_url

    }


# ==========================================
# LOGOUT ACCOUNT
# ==========================================

@router.post("/logout")
def logout(request: Request):

    request.session.clear()

    return {

        "ok": True,

        "message": "Logged out successfully."

    }


# ==========================================
# GET COMPLETE CURRENT USER PROFILE
# ==========================================

@router.get("/me")
def me(
    request: Request,
    user=Depends(session_user)
):

    with db() as c:

        row = c.execute(
            """
            SELECT

                users.username,
                users.role,
                users.status,
                users.blocked,

                users.approved_by,
                users.approved_at,

                users.created_at,
                users.updated_at,
                users.last_login,

                profiles.full_name,
                profiles.phone,
                profiles.telegram,

                profiles.country,
                profiles.company,
                profiles.experience,

                profiles.traffic_sources,
                profiles.campaign_types,

                profiles.website,
                profiles.description,
                profiles.terms_accepted

            FROM users

            LEFT JOIN profiles

                ON users.username = profiles.username

            WHERE users.username = ?
            """,
            (user,)
        ).fetchone()


    if not row:

        request.session.clear()

        raise HTTPException(
            status_code=401,
            detail="User account not found."
        )


    return {

        # Account information

        "username": row["username"],

        "email": row["username"],

        "role": row["role"],

        "status": row["status"],

        "blocked": bool(row["blocked"]),


        # Personal information

        "full_name": (
            row["full_name"] or row["username"]
        ),

        "phone": row["phone"] or "",

        "telegram": row["telegram"] or "",

        "country": row["country"] or "",

        "company": row["company"] or "",


        # Affiliate information

        "experience": row["experience"] or "",

        "traffic_sources": parse_json_list(
            row["traffic_sources"]
        ),

        "campaign_types": parse_json_list(
            row["campaign_types"]
        ),

        "website": row["website"] or "",

        "description": row["description"] or "",

        "terms_accepted": bool(
            row["terms_accepted"]
        ),


        # Account timestamps

        "created_at": row["created_at"],

        "updated_at": row["updated_at"],

        "last_login": row["last_login"],

        "approved_at": row["approved_at"]

    }


# ==========================================
# CHECK CURRENT ACCOUNT STATUS
# ==========================================

@router.get("/status")
def account_status(
    request: Request,
    user=Depends(session_user)
):

    with db() as c:

        row = c.execute(
            """
            SELECT

                username,
                role,
                status,
                blocked,
                approved_at,
                created_at

            FROM users

            WHERE username = ?
            """,
            (user,)
        ).fetchone()


    if not row:

        request.session.clear()

        raise HTTPException(
            status_code=401,
            detail="Account not found"
        )


    status = row["status"]

    if row["blocked"]:

        status = "blocked"


    if status == "approved":

        message = "Your account has been approved."

        redirect_url = (

            "/dashboard"

            if row["role"] == "user"

            else "/" + row["role"] + "/dashboard"

        )

    elif status == "pending":

        message = "Your account is under review."

        redirect_url = "/pending"

    else:

        message = "Your account is unavailable."

        redirect_url = "/login"


    return {

        "username": row["username"],

        "role": row["role"],

        "status": status,

        "message": message,

        "approved_at": row["approved_at"],

        "created_at": row["created_at"],

        "redirect_url": redirect_url

    }
