"""Private Fleet operations use the server-selected deployment mode."""
import os
from .store import Problem


def enabled():
    return os.environ.get("WAVELINK_DEPLOYMENT_MODE") == "COMPANY"


def require():
    if not enabled():
        raise Problem(404, "Fleet operation not available.")


def ensure(connection):
    if enabled():
        from . import fleet_positions, fleet_tank_readings, fleet_consumption, fleet_consumption_access
        for module in (fleet_positions, fleet_tank_readings, fleet_consumption, fleet_consumption_access):
            module.ensure(connection)
