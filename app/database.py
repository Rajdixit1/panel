
import os
import sqlite3
import re
from pathlib import Path
from contextlib import contextmanager


# ==========================================
# PROJECT PATHS
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

DATA = Path(os.getenv("DATA_DIR", str(ROOT)))
DATA.mkdir(parents=True, exist_ok=True)

UPLOADS = DATA / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA / "nawaz-database.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
USE_POSTGRES = bool(DATABASE_URL)


class PostgresConnection:
    def __init__(self, conn):
        self.conn = conn

    def execute(self, query, params=()):
        # Existing application uses SQLite positional placeholders.
        query = query.strip()
        if query.upper() == "BEGIN IMMEDIATE":
            # Serialize legacy write transactions until routers are migrated.
            return self.conn.execute("SELECT pg_advisory_xact_lock(81427001)")
        # Preserve existing UTC text timestamps, including COALESCE expressions.
        if re.match(r"^(INSERT|UPDATE)\b", query, re.IGNORECASE):
            query = re.sub(
                r"\bCURRENT_TIMESTAMP\b(?!\s+AT\s+TIME\s+ZONE)",
                "to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')",
                query,
                flags=re.IGNORECASE,
            )
        query = query.replace("?", "%s")
        return self.conn.execute(query, params)

    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip():
                self.conn.execute(statement)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()


@contextmanager
def db():
    if USE_POSTGRES:
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(DATABASE_URL, row_factory=dict_row,
                             connect_timeout=15, options="-c timezone=UTC") as conn:
            yield PostgresConnection(conn)
        return
    with sqlite_db() as conn:
        yield conn


@contextmanager
def sqlite_db():

    conn = sqlite3.connect(DB_PATH, timeout=30)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")

    try:

        with conn:
            yield conn

    finally:

        conn.close()


# ==========================================
# AUTOMATIC DATABASE MIGRATION
# ==========================================

def add_columns(conn, table, columns):

    if USE_POSTGRES:
        for name, definition in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {name} {definition}")
        return

    existing_columns = {
        row["name"]
        for row in conn.execute(
            f"PRAGMA table_info({table})"
        )
    }

    for name, definition in columns:

        if name not in existing_columns:

            conn.execute(
                f"ALTER TABLE {table} "
                f"ADD COLUMN {name} {definition}"
            )

            existing_columns.add(name)

            print(f"[MIGRATION] Added {table}.{name}")


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_db():

    with db() as c:

        schema = """

        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,

            blocked INTEGER NOT NULL DEFAULT 0,

            role TEXT NOT NULL DEFAULT 'user',
            status TEXT NOT NULL DEFAULT 'pending',

            approved_by TEXT,
            approved_at TEXT,

            rejected_by TEXT,
            rejected_at TEXT,

            blocked_by TEXT,
            blocked_at TEXT,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT,
            last_login TEXT
        );


        CREATE TABLE IF NOT EXISTS profiles (
            username TEXT PRIMARY KEY,

            full_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            telegram TEXT NOT NULL DEFAULT '',

            country TEXT NOT NULL DEFAULT '',
            company TEXT NOT NULL DEFAULT '',
            experience TEXT NOT NULL DEFAULT '',

            traffic_sources TEXT NOT NULL DEFAULT '[]',
            campaign_types TEXT NOT NULL DEFAULT '[]',

            website TEXT NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT '',

            terms_accepted INTEGER NOT NULL DEFAULT 0,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT,

            FOREIGN KEY (username)
                REFERENCES users(username)
        );


        CREATE TABLE IF NOT EXISTS campaigns (
            slug TEXT PRIMARY KEY,

            owner TEXT NOT NULL
                REFERENCES users(username),

            name TEXT NOT NULL,
            url TEXT NOT NULL,

            reward REAL NOT NULL,
            referral_reward REAL NOT NULL,

            telegram TEXT NOT NULL,
            steps TEXT NOT NULL,

            active INTEGER DEFAULT 1
        );


        CREATE TABLE IF NOT EXISTS referrals (
            code TEXT PRIMARY KEY,

            slug TEXT REFERENCES campaigns(slug),

            created_by TEXT NOT NULL,

            UNIQUE(slug, created_by)
        );


        CREATE TABLE IF NOT EXISTS clicks (
            id INTEGER PRIMARY KEY,

            slug TEXT REFERENCES campaigns(slug),

            code TEXT REFERENCES referrals(code),

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );


        CREATE TABLE IF NOT EXISTS uploads (
            id TEXT PRIMARY KEY,

            owner TEXT REFERENCES users(username),

            filename TEXT NOT NULL
        );


        CREATE TABLE IF NOT EXISTS public_visits (
            token TEXT PRIMARY KEY,

            slug TEXT NOT NULL
                REFERENCES campaigns(slug),

            code TEXT REFERENCES referrals(code),

            phone TEXT NOT NULL,

            reward_paise INTEGER NOT NULL,
            referral_paise INTEGER NOT NULL,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );


        CREATE TABLE IF NOT EXISTS conversions (
            token TEXT PRIMARY KEY
                REFERENCES public_visits(token),

            external_id TEXT NOT NULL UNIQUE,

            status TEXT NOT NULL DEFAULT 'pending',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );


        CREATE TABLE IF NOT EXISTS payouts (
            token TEXT REFERENCES conversions(token),

            kind TEXT NOT NULL,

            amount_paise INTEGER NOT NULL,

            status TEXT NOT NULL DEFAULT 'pending',

            reference TEXT NOT NULL DEFAULT '',

            PRIMARY KEY(token, kind)
        );


        CREATE TABLE IF NOT EXISTS access_requests (
            username TEXT REFERENCES users(username),

            slug TEXT REFERENCES campaigns(slug),

            status TEXT DEFAULT 'pending',

            PRIMARY KEY(username, slug)
        );


        CREATE TABLE IF NOT EXISTS withdrawals (
            id INTEGER PRIMARY KEY,

            username TEXT REFERENCES users(username),

            amount_paise INTEGER NOT NULL,

            status TEXT DEFAULT 'pending',

            reference TEXT DEFAULT '',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );


        CREATE TABLE IF NOT EXISTS user_activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT NOT NULL
                REFERENCES users(username),

            performed_by TEXT
                REFERENCES users(username),

            action TEXT NOT NULL,

            old_status TEXT,
            new_status TEXT,

            description TEXT DEFAULT '',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        """
        if USE_POSTGRES:
            schema = schema.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY")
            schema = schema.replace("id INTEGER PRIMARY KEY", "id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY")
            schema = schema.replace("TEXT DEFAULT CURRENT_TIMESTAMP", "TEXT DEFAULT (to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'))")
            schema = schema.replace("REAL", "DOUBLE PRECISION")
        c.executescript(schema)


        # ==========================================
        # MIGRATE EXISTING USERS TABLE
        # ==========================================

        add_columns(c, "users", [

            (
                "blocked",
                "INTEGER NOT NULL DEFAULT 0"
            ),

            (
                "role",
                "TEXT NOT NULL DEFAULT 'user'"
            ),

            (
                "status",
                "TEXT NOT NULL DEFAULT 'pending'"
            ),

            ("approved_by", "TEXT"),
            ("approved_at", "TEXT"),

            ("rejected_by", "TEXT"),
            ("rejected_at", "TEXT"),

            ("blocked_by", "TEXT"),
            ("blocked_at", "TEXT"),

            ("created_at", "TEXT"),
            ("updated_at", "TEXT"),
            ("last_login", "TEXT")

        ])


        # ==========================================
        # MIGRATE EXISTING PROFILES TABLE
        # ==========================================

        add_columns(c, "profiles", [

            (
                "country",
                "TEXT NOT NULL DEFAULT ''"
            ),

            (
                "company",
                "TEXT NOT NULL DEFAULT ''"
            ),

            (
                "experience",
                "TEXT NOT NULL DEFAULT ''"
            ),

            (
                "traffic_sources",
                "TEXT NOT NULL DEFAULT '[]'"
            ),

            (
                "campaign_types",
                "TEXT NOT NULL DEFAULT '[]'"
            ),

            (
                "website",
                "TEXT NOT NULL DEFAULT ''"
            ),

            (
                "description",
                "TEXT NOT NULL DEFAULT ''"
            ),

            (
                "terms_accepted",
                "INTEGER NOT NULL DEFAULT 0"
            ),

            ("created_at", "TEXT"),
            ("updated_at", "TEXT")

        ])


        # ==========================================
        # MIGRATE CAMPAIGN CONFIGURATION
        # ==========================================

        if USE_POSTGRES:
            existing_campaign_columns = {row["column_name"] for row in c.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = 'campaigns'"
            )}
        else:
            existing_campaign_columns = {
                row["name"] for row in c.execute("PRAGMA table_info(campaigns)")
            }

        add_columns(c, "campaigns", [
            ('advertiser', "TEXT NOT NULL DEFAULT ''"),
            ('campaign_type', "TEXT NOT NULL DEFAULT 'CPA'"),
            ('description', "TEXT NOT NULL DEFAULT ''"),
            ('preview_url', "TEXT DEFAULT ''"),
            ('revenue', 'REAL NOT NULL DEFAULT 0'),
            ('currency', "TEXT NOT NULL DEFAULT 'INR'"),
            ('countries', "TEXT NOT NULL DEFAULT '[]'"),
            ('operating_systems', "TEXT NOT NULL DEFAULT '[]'"),
            ('devices', "TEXT NOT NULL DEFAULT '[]'"),
            ('traffic_sources', "TEXT NOT NULL DEFAULT '[]'"),
            ('daily_click_cap', 'INTEGER NOT NULL DEFAULT 0'),
            ('daily_conversion_cap', 'INTEGER NOT NULL DEFAULT 0'),
            ('monthly_conversion_cap', 'INTEGER NOT NULL DEFAULT 0'),
            ('total_conversion_cap', 'INTEGER NOT NULL DEFAULT 0'),
            ('start_date', 'TEXT'),
            ('end_date', 'TEXT'),
            ('events', "TEXT NOT NULL DEFAULT '[]'"),
            ('access_type', "TEXT NOT NULL DEFAULT 'approval'"),
            ('campaign_status', "TEXT NOT NULL DEFAULT 'active'"),
            ('created_at', 'TEXT'),
            ('updated_at', 'TEXT'),
        ])

        # Preserve archived campaigns during migration.
        if "campaign_status" not in existing_campaign_columns:
            c.execute("""
                UPDATE campaigns SET campaign_status =
                    CASE WHEN active = 1 THEN 'active' ELSE 'archived' END
            """)

        timestamp = "to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')" if USE_POSTGRES else "CURRENT_TIMESTAMP"
        c.execute(f"UPDATE campaigns SET created_at = {timestamp} WHERE created_at IS NULL")

        # ==========================================
        # DATABASE INDEXES
        # ==========================================

        c.executescript("""

        CREATE INDEX IF NOT EXISTS idx_campaign_status
        ON campaigns(campaign_status);

        CREATE INDEX IF NOT EXISTS idx_campaign_type
        ON campaigns(campaign_type);

        CREATE INDEX IF NOT EXISTS idx_campaign_created
        ON campaigns(created_at);

        CREATE INDEX IF NOT EXISTS idx_click_campaign_date
        ON clicks(slug, created_at);

        CREATE UNIQUE INDEX IF NOT EXISTS one_superadmin
        ON users(role)
        WHERE role = 'superadmin';


        CREATE INDEX IF NOT EXISTS idx_campaign_owner
        ON campaigns(owner);


        CREATE INDEX IF NOT EXISTS idx_referral_slug
        ON referrals(slug);


        CREATE INDEX IF NOT EXISTS idx_click_slug
        ON clicks(slug);


        CREATE INDEX IF NOT EXISTS idx_click_code
        ON clicks(code);


        CREATE INDEX IF NOT EXISTS idx_users_role
        ON users(role);


        CREATE INDEX IF NOT EXISTS idx_users_status
        ON users(status);


        CREATE INDEX IF NOT EXISTS idx_users_approved_by
        ON users(approved_by);


        CREATE INDEX IF NOT EXISTS idx_profiles_country
        ON profiles(country);


        CREATE INDEX IF NOT EXISTS idx_activity_username
        ON user_activity_logs(username);


        CREATE INDEX IF NOT EXISTS idx_activity_admin
        ON user_activity_logs(performed_by);


        CREATE INDEX IF NOT EXISTS idx_activity_created_at
        ON user_activity_logs(created_at);


        CREATE INDEX IF NOT EXISTS idx_access_status
        ON access_requests(status);


        CREATE INDEX IF NOT EXISTS idx_conversion_status
        ON conversions(status);


        CREATE INDEX IF NOT EXISTS idx_withdrawal_username
        ON withdrawals(username);

        """)


        # ==========================================
        # DEFAULT TIMESTAMPS FOR NEW RECORDS
        # ==========================================

        if USE_POSTGRES:
            for table in ("campaigns", "users", "profiles"):
                c.execute(f"ALTER TABLE {table} ALTER COLUMN created_at SET DEFAULT (to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'))")
        else:
            c.executescript("""

        CREATE TRIGGER IF NOT EXISTS campaigns_created_at
        AFTER INSERT ON campaigns
        WHEN NEW.created_at IS NULL
        BEGIN
            UPDATE campaigns SET created_at = CURRENT_TIMESTAMP
            WHERE slug = NEW.slug;
        END;

        -- Keep legacy active toggles consistent with campaign status.
        CREATE TRIGGER IF NOT EXISTS campaigns_sync_active
        AFTER UPDATE OF active ON campaigns
        WHEN (NEW.active = 1 AND NEW.campaign_status != 'active')
          OR (COALESCE(NEW.active, 0) != 1 AND NEW.campaign_status = 'active')
        BEGIN
            UPDATE campaigns SET campaign_status =
                CASE WHEN NEW.active = 1 THEN 'active' ELSE 'archived' END,
                updated_at = CURRENT_TIMESTAMP
            WHERE slug = NEW.slug;
        END;

        CREATE TRIGGER IF NOT EXISTS users_created_at
        AFTER INSERT ON users
        WHEN NEW.created_at IS NULL
        BEGIN

            UPDATE users
            SET created_at = CURRENT_TIMESTAMP
            WHERE username = NEW.username;

        END;


        CREATE TRIGGER IF NOT EXISTS profiles_created_at
        AFTER INSERT ON profiles
        WHEN NEW.created_at IS NULL
        BEGIN

            UPDATE profiles
            SET created_at = CURRENT_TIMESTAMP
            WHERE username = NEW.username;

        END;

        """)


    print("[OK] Database initialized successfully")
    print("[OK] Database migration completed")
    print("[OK] Database: PostgreSQL" if USE_POSTGRES else f"[OK] Database path: {DB_PATH}")


# ==========================================
# USER ACTIVITY LOG HELPER
# ==========================================

def log_user_activity(
    username,
    performed_by,
    action,
    old_status=None,
    new_status=None,
    description="",
    conn=None
):

    query = """

        INSERT INTO user_activity_logs (
            username,
            performed_by,
            action,
            old_status,
            new_status,
            description
        )

        VALUES (?, ?, ?, ?, ?, ?)

    """

    values = (
        username,
        performed_by,
        action,
        old_status,
        new_status,
        description
    )

    if conn is not None:

        conn.execute(query, values)

    else:

        with db() as c:

            c.execute(query, values)


# ==========================================
# DIRECT EXECUTION
# ==========================================

if __name__ == "__main__":

    init_db()
