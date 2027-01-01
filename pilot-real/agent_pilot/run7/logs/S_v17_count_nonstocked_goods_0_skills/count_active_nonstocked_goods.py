import os
import xmlrpc.client


def main():
    url = os.environ["ODOO_URL"].rstrip("/")
    db = os.environ["ODOO_DB"]
    user = os.environ["ODOO_USER"]
    password = os.environ["ODOO_PASSWORD"]

    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    uid = common.authenticate(db, user, password, {})
    if not uid:
        raise RuntimeError("Odoo authentication failed")

    models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    count = models.execute_kw(
        db,
        uid,
        password,
        "product.template",
        "search_count",
        [[("active", "=", True), ("type", "=", "consu")]],
    )
    print(count)


if __name__ == "__main__":
    main()
