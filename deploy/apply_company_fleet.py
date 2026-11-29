"""Install the private Fleet position, stock balance, reporting, and transfer changes together."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "3217f919702dda57e814676834cd417ead6be7dc6a7e38a6752c53d66e3085aa"
OVERLAYS = (
    "apply_company_fleet_backend.py",
    "apply_company_fleet_transfer.py",
    "apply_company_fleet_ui.py",
    "apply_company_fleet_reports.py",
    "apply_company_fleet_messages_pt.py",
)


if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(
        Path(sys.argv[1]),
        parent=PARENT,
        overlays=OVERLAYS,
        previous_cache="ui162-company-startup",
        cache="ui162-company-fleet-operations",
        suffix="company-fleet-operations",
        scope="Company Fleet manual positions, tank readings, consumption and scoped reports.",
    )
