from fastapi import APIRouter, Depends
from app.database import db
from app.routers.users import current_user

router = APIRouter(prefix="/api/clients")


@router.get("/reports")
def reports(user=Depends(current_user)):

    with db() as c:

        rows = c.execute(
            """
            SELECT
                slug,
                name,

                (
                    SELECT COUNT(*)
                    FROM clicks
                    WHERE clicks.slug = campaigns.slug
                ) AS clicks,

                (
                    SELECT COUNT(*)
                    FROM conversions
                    JOIN public_visits USING(token)
                    WHERE public_visits.slug = campaigns.slug
                    AND conversions.status = 'approved'
                ) AS approved

            FROM campaigns

            WHERE owner = ?
            """,
            (user,)
        ).fetchall()

    return [dict(row) for row in rows]