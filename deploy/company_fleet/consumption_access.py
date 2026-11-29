"""Explicit per-vessel consumption posting for authenticated company accounts."""
from . import fleet_access as access
from . import company_fleet
from .fleet_tank_readings import vessel
from .store import Problem


def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS fleet_consumption_grants (
        user_id TEXT NOT NULL, site_id TEXT NOT NULL, scope_version INTEGER NOT NULL,
        PRIMARY KEY(user_id, site_id))""")


def site_grants(c, uid):
    """Tie supplemental permissions to the scope revision a current admin approved."""
    if not company_fleet.enabled():
        return [dict(row) for row in c.execute("SELECT site_id,role FROM fleet_site_grants WHERE user_id=?", (uid,))]
    rows = c.execute("""
        SELECT g.site_id, g.role, f.scope_version = s.version AS consumption
        FROM fleet_site_grants g
        LEFT JOIN fleet_account_scope s ON s.user_id = g.user_id
        LEFT JOIN fleet_consumption_grants f ON f.user_id = g.user_id AND f.site_id = g.site_id
        WHERE g.user_id = ?
        ORDER BY g.site_id
    """, (uid,))
    return [dict(site_id=row["site_id"], role=row["role"], consumption=bool(row["consumption"])) for row in rows]


def allowed(c, actor, sid):
    if not access.allowed(c, actor, sid):
        return False
    if access.is_admin(c, actor):
        return True
    return c.execute("""
        SELECT 1 FROM fleet_consumption_grants f
        JOIN fleet_account_scope s ON s.user_id = f.user_id AND s.version = f.scope_version
        WHERE f.user_id = ? AND f.site_id = ?
    """, (actor["user_id"], sid)).fetchone() is not None


def require(c, actor, sid):
    site = vessel(c, actor, sid)
    if not allowed(c, actor, sid):
        raise Problem(403, "You can view this vessel, but do not have permission to post consumption.")
    return site


def checked(grant, site, mode, previous):
    enabled = grant.get("consumption", site["id"] in previous and site["kind"] == "vessel"
                        and mode != "project_user")
    if type(enabled) is not bool or (enabled and (site["kind"] != "vessel" or mode == "project_user")):
        raise Problem(422, "Consumption posting requires an active vessel grant.")
    return enabled


def replace(c, uid, scope_version, grants):
    c.execute("DELETE FROM fleet_consumption_grants WHERE user_id=?", (uid,))
    c.executemany("""INSERT INTO fleet_consumption_grants (user_id, site_id, scope_version)
                     VALUES (?, ?, ?)""",
                  [(uid, g["site_id"], scope_version) for g in grants if g["consumption"]])
