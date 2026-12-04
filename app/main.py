
import os
import secrets

from contextlib import asynccontextmanager
from urllib.parse import urlencode, quote

from fastapi import FastAPI, Request, HTTPException

from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    JSONResponse
)

from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv


load_dotenv()


from app.database import init_db, db

from app.routers import (
    users,
    campaigns,
    uploads,
    admin,
    clients,
    offers,
    referrals,
    conversions,
    payments,
    affiliate
)

from app.security import bootstrap_admin

from app.extra_ui import (
    admin_page,
    status_page,
    reports_page
)

from app.ui import PAGE, offer_page

from app.portal import (
    login_page as portal_login,
    dashboard as portal_dashboard,
    CSS,
    JS
)

from app.registration_ui import registration_page
from app.campaign_studio import campaign_studio


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("[INFO] Initializing database...")

    init_db()

    print("[OK] Database initialized")

    bootstrap_admin()

    print("[OK] Affiliate Panel started successfully")

    yield

    print("[INFO] Affiliate Panel stopped")


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(

    title="Affiliate Panel",

    description=(
        "Affiliate Marketing, Campaign Management, "
        "Conversion Tracking and Reporting Platform"
    ),

    version="3.0.0",

    lifespan=lifespan
)


# ==========================================
# SESSION CONFIGURATION
# ==========================================

secret = os.getenv("SECRET_KEY")

production = (
    bool(os.getenv("RENDER"))
    or os.getenv("ENVIRONMENT", "").lower() == "production"
)

if production and not secret:

    raise RuntimeError(
        "Set SECRET_KEY environment variable"
    )

if not secret:

    print(
        "[WARNING] SECRET_KEY not configured. "
        "Sessions may expire after server restart."
    )

app.add_middleware(

    SessionMiddleware,

    secret_key=secret or secrets.token_hex(32),

    session_cookie="affiliate_session",

    https_only=production,

    same_site="lax",

    max_age=86400 * 7
)


# ==========================================
# ORIGIN SECURITY MIDDLEWARE
# ==========================================

@app.middleware("http")
async def origin_guard(
    request: Request,
    call_next
):

    if request.method in (
        "POST",
        "PUT",
        "DELETE",
        "PATCH"
    ):

        origin = request.headers.get("origin")

        allowed_origins = {

            str(request.base_url).rstrip("/"),

            os.getenv(
                "PUBLIC_URL",
                ""
            ).rstrip("/")

        }

        if (
            origin
            and origin.rstrip("/") not in allowed_origins
        ):

            return JSONResponse(

                {"detail": "Invalid origin"},

                status_code=403
            )

    return await call_next(request)


# ==========================================
# SECURITY RESPONSE HEADERS
# ==========================================

@app.middleware("http")
async def security_headers(
    request: Request,
    call_next
):

    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = (
        "strict-origin-when-cross-origin"
    )

    if request.url.path.startswith(
        (
            "/campaign-studio",
            "/api/campaigns",
            "/dashboard",
            "/admin/",
            "/superadmin/",
            "/client/",
            "/pending",
            "/login",
            "/register",
            "/api/admin/",
            "/api/users/",
            "/api/affiliate/"
        )
    ):

        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate"
        )

    return response


# ==========================================
# REGISTER API ROUTERS
# ==========================================

app.include_router(affiliate.router)

app.include_router(users.router)

app.include_router(campaigns.router)

app.include_router(uploads.router)

for module in (

    admin,
    clients,
    offers,
    referrals,
    conversions,
    payments

):

    app.include_router(module.router)


# ==========================================
# ROLE BASED ROUTES
# ==========================================

LOGIN_ROUTES = {

    "user": "/login",

    "admin": "/admin/login",

    "superadmin": "/superadmin/login"

}


DASHBOARD_ROUTES = {

    "user": "/dashboard",

    "admin": "/admin/dashboard",

    "superadmin": "/superadmin/dashboard"

}


# ==========================================
# GET AUTHENTICATED ACCOUNT
# ==========================================

def get_session_account(request: Request):

    username = request.session.get("user")

    if not username:

        return None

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

        request.session.clear()

        return None

    if (
        row["blocked"]
        or row["status"] in (
            "blocked",
            "rejected"
        )
    ):

        request.session.clear()

        return None

    return dict(row)


# ==========================================
# ROLE BASED DASHBOARD REDIRECT
# ==========================================

def account_destination(account):

    if account["status"] == "pending":

        return "/pending"

    if account["status"] != "approved":

        return "/login"

    return DASHBOARD_ROUTES.get(
        account["role"],
        "/login"
    )


# ==========================================
# LOGIN PAGE HANDLER
# ==========================================

def render_login(
    request: Request,
    role: str
):

    account = get_session_account(request)

    if account:

        return RedirectResponse(

            account_destination(account),

            status_code=303
        )

    return portal_login(role)


# ==========================================
# PROTECTED DASHBOARD HANDLER
# ==========================================

def render_dashboard(
    request: Request,
    role: str
):

    account = get_session_account(request)

    if not account:

        return RedirectResponse(

            LOGIN_ROUTES.get(role, "/login"),

            status_code=303
        )

    if account["status"] == "pending":

        return RedirectResponse(

            "/pending",

            status_code=303
        )

    if account["status"] != "approved":

        request.session.clear()

        return RedirectResponse(

            LOGIN_ROUTES.get(role, "/login"),

            status_code=303
        )

    if account["role"] != role:

        return RedirectResponse(

            account_destination(account),

            status_code=303
        )

    return portal_dashboard(request, role)


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health():
    try:
        with db() as c:
            c.execute("SELECT 1 AS ready").fetchone()
    except Exception:
        return JSONResponse(
            {"status": "unavailable", "database": "unavailable"},
            status_code=503
        )

    return {
        "status": "ok",
        "service": "Affiliate Panel",
        "version": "3.0.0",
        "database": "connected"
    }


# ==========================================
# HOME PAGE
# ==========================================

@app.get("/", response_class=HTMLResponse)
def home(request: Request):

    account = get_session_account(request)

    if account:

        return RedirectResponse(

            account_destination(account),

            status_code=303
        )

    return RedirectResponse(

        "/login",

        status_code=303
    )


# ==========================================
# AFFILIATE USER LOGIN
# ==========================================

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):

    return render_login(request, "user")


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.get(
    "/admin/login",
    response_class=HTMLResponse
)
def staff_login(request: Request):

    return render_login(request, "admin")


# ==========================================
# SUPER ADMIN LOGIN
# ==========================================

@app.get(
    "/superadmin/login",
    response_class=HTMLResponse
)
def super_login(request: Request):

    return render_login(request, "superadmin")


# ==========================================
# AFFILIATE REGISTRATION
# ==========================================

@app.get(
    "/register",
    response_class=HTMLResponse
)
def register_page(request: Request):

    account = get_session_account(request)

    if account:

        return RedirectResponse(

            account_destination(account),

            status_code=303
        )

    if os.getenv(
        "ALLOW_REGISTRATION",
        "true"
    ).lower() != "true":

        return HTMLResponse(

            """
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <title>Registration Closed</title>
            </head>
            <body style="
                font-family:system-ui;
                background:#f5f3ff;
                text-align:center;
                padding:100px 20px;
            ">
                <h1>Registration is currently closed</h1>

                <p>
                    Please contact the administrator
                    for more information.
                </p>

                <a href="/login">Back to Login</a>
            </body>
            </html>
            """,

            status_code=403
        )

    return registration_page()


# ==========================================
# AFFILIATE USER DASHBOARD
# ==========================================

@app.get(
    "/dashboard",
    response_class=HTMLResponse
)
def dashboard_page(request: Request):

    return render_dashboard(request, "user")


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.get(
    "/admin/dashboard",
    response_class=HTMLResponse
)
def admin_dashboard(request: Request):

    return render_dashboard(request, "admin")


# ==========================================
# SUPER ADMIN DASHBOARD
# ==========================================

@app.get(
    "/superadmin/dashboard",
    response_class=HTMLResponse
)
def super_dashboard(request: Request):

    return render_dashboard(request, "superadmin")


# ==========================================
# PROTECTED CAMPAIGN STUDIO
# ==========================================

@app.get("/campaign-studio", response_class=HTMLResponse)
def campaign_studio_page(request: Request):
    account = get_session_account(request)

    if not account:
        return RedirectResponse("/admin/login", status_code=303)

    if account["status"] == "pending":
        return RedirectResponse("/pending", status_code=303)

    if account["status"] != "approved" or account["role"] not in ("admin", "superadmin"):
        raise HTTPException(403, "Administrator access required")

    return HTMLResponse(campaign_studio())


# ==========================================
# LEGACY CLIENT DASHBOARD
# ==========================================

@app.get(
    "/client/dashboard",
    response_class=HTMLResponse
)
def client_dashboard(request: Request):

    return render_dashboard(request, "user")


# ==========================================
# CLIENT REPORTS
# ==========================================

@app.get(
    "/client/reports",
    response_class=HTMLResponse
)
def client_reports(request: Request):

    account = get_session_account(request)

    if not account:

        return RedirectResponse(
            "/login",
            status_code=303
        )

    if (
        account["role"] != "user"
        or account["status"] != "approved"
    ):

        return RedirectResponse(

            account_destination(account),

            status_code=303
        )

    return reports_page()


# ==========================================
# PENDING ACCOUNT APPROVAL PAGE
# ==========================================

@app.get(
    "/pending",
    response_class=HTMLResponse
)
def pending(request: Request):

    account = get_session_account(request)

    if not account:

        return RedirectResponse(

            "/login",

            status_code=303
        )

    if account["status"] != "pending":

        return RedirectResponse(

            account_destination(account),

            status_code=303
        )

    return """
<!DOCTYPE html>
<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>Account Under Review | Affiliate Panel</title>

<style>

* {
    box-sizing: border-box;
}

body {

    margin: 0;
    font-family: system-ui, sans-serif;
    background: #f5f3fb;
    color: #172033;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 25px;

}

.container {

    width: 100%;
    max-width: 560px;
    background: white;
    border: 1px solid #e8e4f1;
    border-radius: 24px;
    padding: 40px;
    box-shadow: 0 15px 60px #34206110;

}

.brand {

    font-size: 22px;
    font-weight: 800;
    color: #7028d8;
    text-align: center;
    margin-bottom: 35px;

}

.icon-box {

    width: 85px;
    height: 85px;
    background: #fff4db;
    color: #d97706;
    border-radius: 50%;
    margin: auto;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 42px;

}

h1 {

    text-align: center;
    font-size: 27px;
    margin: 22px 0 10px;

}

.subtitle {

    color: #64748b;
    text-align: center;
    line-height: 1.7;
    font-size: 14px;

}

.badge {

    display: table;
    margin: 20px auto;
    background: #fff4db;
    color: #b45309;
    border-radius: 30px;
    padding: 8px 18px;
    font-size: 12px;
    font-weight: 700;

}

.steps {

    margin: 30px 0;
    padding: 22px;
    background: #faf9fd;
    border: 1px solid #eeeaf5;
    border-radius: 15px;

}

.step {

    display: flex;
    align-items: center;
    gap: 14px;
    margin: 20px 0;

}

.step:first-child {
    margin-top: 0;
}

.step:last-child {
    margin-bottom: 0;
}

.circle {

    width: 34px;
    height: 34px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    flex-shrink: 0;

}

.done {

    background: #dcfce7;
    color: #15803d;

}

.waiting {

    background: #fff4db;
    color: #d97706;

}

.inactive {

    background: #e9e7ef;
    color: #94a3b8;

}

.step strong {

    font-size: 14px;

}

.step small {

    display: block;
    margin-top: 4px;
    color: #64748b;

}

.account {

    background: #f4efff;
    border-radius: 10px;
    padding: 15px;
    font-size: 13px;
    color: #6336b1;
    overflow-wrap: anywhere;

}

.buttons {

    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-top: 25px;

}

button {

    border: none;
    padding: 14px;
    border-radius: 10px;
    cursor: pointer;
    font-weight: 700;
    font-size: 14px;

}

button:disabled {

    opacity: 0.6;
    cursor: not-allowed;

}

.primary {

    background: linear-gradient(
        120deg,
        #6824cf,
        #9339ec
    );

    color: white;

}

.secondary {

    background: #f0edf5;
    color: #475569;

}

#message {

    font-size: 13px;
    text-align: center;
    margin-top: 18px;
    color: #64748b;
    line-height: 1.6;

}

.footer {

    text-align: center;
    margin-top: 25px;
    font-size: 12px;
    color: #94a3b8;

}

@media(max-width: 500px) {

    .container {
        padding: 25px;
    }

    h1 {
        font-size: 23px;
    }

    .buttons {
        grid-template-columns: 1fr;
    }

}

</style>

</head>

<body>

<div class="container">

    <div class="brand">
        AffiliatePanel
    </div>

    <div class="icon-box">
        &#9203;
    </div>

    <h1>Account Under Review</h1>

    <p class="subtitle">

        Thank you for joining our affiliate network.
        Your application is currently being reviewed
        by our administration team.

    </p>

    <div class="badge">

        PENDING APPROVAL

    </div>

    <div class="steps">

        <div class="step">

            <div class="circle done">
                &#10003;
            </div>

            <div>

                <strong>Registration Completed</strong>

                <small>
                    Your account has been created.
                </small>

            </div>

        </div>

        <div class="step">

            <div class="circle waiting">
                2
            </div>

            <div>

                <strong>Administrator Review</strong>

                <small>
                    Waiting for account approval.
                </small>

            </div>

        </div>

        <div class="step">

            <div class="circle inactive">
                3
            </div>

            <div>

                <strong>Account Activated</strong>

                <small>
                    Access campaigns and your dashboard.
                </small>

            </div>

        </div>

    </div>

    <div class="account">

        Registered account:

        <strong id="email">
            Loading...
        </strong>

    </div>

    <div class="buttons">

        <button
            class="primary"
            id="refreshButton"
            onclick="checkStatus(true)"
        >

            Refresh Status

        </button>

        <button
            class="secondary"
            onclick="logout()"
        >

            Logout

        </button>

    </div>

    <div id="message" role="status">

        Your status is checked automatically
        every 15 seconds.

    </div>

    <div class="footer">

        Affiliate Panel | Account Verification

    </div>

</div>

<script>

let checking = false;

let timer = null;


async function loadProfile() {

    try {

        const response = await fetch(
            '/api/users/me',
            {cache: 'no-store'}
        );

        if (!response.ok) {

            if (
                response.status === 401 ||
                response.status === 403
            ) {

                location.replace('/login');

                return;

            }

            throw new Error('Unable to load profile');

        }

        const data = await response.json();

        document.getElementById(
            'email'
        ).textContent = data.email || data.username;

    } catch (error) {

        document.getElementById(
            'email'
        ).textContent = 'Unable to load account';

    }

}


async function checkStatus(manual = false) {

    if (checking) return;

    checking = true;

    const button = document.getElementById(
        'refreshButton'
    );

    const message = document.getElementById(
        'message'
    );

    button.disabled = true;

    if (manual) {

        button.textContent = 'Checking...';

    }

    try {

        const response = await fetch(

            '/api/users/status',

            {cache: 'no-store'}

        );

        if (
            response.status === 401 ||
            response.status === 403
        ) {

            clearInterval(timer);

            message.textContent =
                'Your session or account is unavailable.';

            setTimeout(() => {

                location.replace('/login');

            }, 1500);

            return;

        }

        if (!response.ok) {

            throw new Error('Unable to check status');

        }

        const data = await response.json();

        if (data.status === 'approved') {

            clearInterval(timer);

            message.style.color = '#15803d';

            message.textContent =
                'Account approved! Opening your dashboard...';

            setTimeout(() => {

                location.replace('/dashboard');

            }, 1200);

            return;

        }

        if (data.status !== 'pending') {

            clearInterval(timer);

            location.replace('/login');

            return;

        }

        if (manual) {

            message.style.color = '#b45309';

            message.textContent =
                'Your account is still under review.';

        }

    } catch (error) {

        message.style.color = '#dc2626';

        message.textContent =
            'Unable to check status. Please try again.';

    } finally {

        checking = false;

        button.disabled = false;

        button.textContent = 'Refresh Status';

    }

}


async function logout() {

    try {

        const response = await fetch(

            '/api/users/logout',

            {method: 'POST'}

        );

        if (!response.ok) {

            throw new Error('Logout failed');

        }

        clearInterval(timer);

        location.replace('/login');

    } catch (error) {

        document.getElementById(
            'message'
        ).textContent = 'Logout failed. Please try again.';

    }

}


loadProfile();

checkStatus();

timer = setInterval(

    () => checkStatus(false),

    15000

);

</script>

</body>

</html>
"""


# ==========================================
# PUBLIC CAMPAIGN OFFER
# ==========================================

@app.get(
    "/offer/{slug}",
    response_class=HTMLResponse
)
def offer(
    slug: str,
    refer: str | None = None
):

    return offer_page(
        campaigns.public(slug),
        refer
    )


# ==========================================
# PUBLIC CONVERSION STATUS
# ==========================================

@app.get(
    "/status/{token}",
    response_class=HTMLResponse
)
def status(token: str):

    with db() as c:

        row = c.execute(
            """
            SELECT

                public_visits.slug,
                conversions.status

            FROM public_visits

            LEFT JOIN conversions
                USING(token)

            WHERE token = ?
            """,
            (token,)
        ).fetchone()

        if not row:

            raise HTTPException(
                404,
                "Unknown status link"
            )

        payouts = [

            dict(r)

            for r in c.execute(
                """
                SELECT

                    kind,
                    amount_paise,
                    status

                FROM payouts

                WHERE token = ?
                """,
                (token,)
            )
        ]

    return status_page(

        token,

        row["status"] or "awaiting verification",

        payouts
    )


# ==========================================
# OLD PHP URL COMPATIBILITY
# ==========================================

@app.get("/index.php")
@app.get("/camps/")
def old(
    camp: str,
    refer: str | None = None
):

    url = "/offer/" + quote(camp, safe="")

    if refer:

        url += "?" + urlencode(
            {"refer": refer}
        )

    return RedirectResponse(url)


# ==========================================
# DIRECT PYTHON EXECUTION
# ==========================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(

        app,

        host="0.0.0.0",

        port=int(os.getenv("PORT", 8000))

    )
