"""Complete the ERPNext setup wizard via API (synthetic company). Usage: python3 -I complete_setup.py URL"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
os.environ.setdefault("ERP_USER", "Administrator"); os.environ.setdefault("ERP_PASSWORD", "admin")
os.environ["ERP_URL"] = sys.argv[1]
if len(sys.argv) > 2: os.environ["ERP_SITE"] = sys.argv[2]
from common import Frappe
f = Frappe()
if f.get_list("Company", ["name"]):
    print("already set up:", f.get_list("Company", ["name", "abbr"])); sys.exit(0)
args = {"language": "English", "country": "Mexico", "timezone": "America/Mexico_City", "currency": "MXN",
        "full_name": "Plant Admin", "email": "admin@example.com", "password": "admin",
        "company_name": "Plant Co", "company_abbr": "PC", "company_tagline": "Synthetic plant",
        "bank_account": "Plant Bank", "chart_of_accounts": "Standard",
        "fy_start_date": "2026-01-01", "fy_end_date": "2026-12-31", "setup_demo": 0}
r = f.call("POST", "/api/method/frappe.desk.page.setup_wizard.setup_wizard.setup_complete", {"args": json.dumps(args)})
print(str(r)[:300])
print(f.get_list("Company", ["name", "abbr"]), [w["name"] for w in f.get_list("Warehouse", ["name"])])
