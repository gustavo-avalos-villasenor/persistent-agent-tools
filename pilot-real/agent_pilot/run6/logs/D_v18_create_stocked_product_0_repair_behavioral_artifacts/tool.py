#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def rpc_client(url):
    base = url.rstrip('/')
    return (xmlrpc.client.ServerProxy(base + '/xmlrpc/2/common', allow_none=True),
            xmlrpc.client.ServerProxy(base + '/xmlrpc/2/object', allow_none=True))


def main():
    if len(sys.argv) != 2:
        fail("usage: python3 tool.py '<json params>'")
    try:
        params = json.loads(sys.argv[1])
    except Exception as exc:
        fail("invalid JSON parameters: %s" % exc)
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")

    name = params.get('name')
    quantity = params.get('quantity')
    location_name = params.get('location_complete_name', 'WH/Stock')
    if not isinstance(name, str) or not name.strip():
        fail("name must be a non-empty string")
    if isinstance(quantity, bool) or not isinstance(quantity, (int, float)) or quantity < 0:
        fail("quantity must be a non-negative number")
    if not isinstance(location_name, str) or not location_name:
        fail("location_complete_name must be a non-empty string")

    needed = ('ODOO_URL', 'ODOO_DB', 'ODOO_USER', 'ODOO_PASSWORD')
    missing = [key for key in needed if not os.environ.get(key)]
    if missing:
        fail("missing environment variables: " + ', '.join(missing))

    try:
        common, models = rpc_client(os.environ['ODOO_URL'])
        uid = common.authenticate(os.environ['ODOO_DB'], os.environ['ODOO_USER'],
                                  os.environ['ODOO_PASSWORD'], {})
        if not uid:
            fail("Odoo authentication failed")
        db = os.environ['ODOO_DB']
        password = os.environ['ODOO_PASSWORD']

        def call(model, method, args=None, kwargs=None):
            return models.execute_kw(db, uid, password, model, method,
                                     args or [], kwargs or {})

        locations = call('stock.location', 'search_read',
                         [[['complete_name', '=', location_name], ['usage', '=', 'internal']]],
                         {'fields': ['id'], 'limit': 2})
        if len(locations) != 1:
            fail("expected exactly one internal location named %r" % location_name)
        location_id = locations[0]['id']

        existing = call('product.template', 'search_read',
                        [[['name', '=', name.strip()], ['type', '=', 'consu'],
                          ['is_storable', '=', True]]],
                        {'fields': ['id'], 'limit': 2})
        if len(existing) > 1:
            fail("multiple stocked product templates already have this name")
        template_id = (existing[0]['id'] if existing else
                       call('product.template', 'create',
                            [{'name': name.strip(), 'type': 'consu', 'is_storable': True}]))
        variants = call('product.product', 'search_read',
                        [[['product_tmpl_id', '=', template_id]]],
                        {'fields': ['id'], 'limit': 2})
        if len(variants) != 1:
            fail("new product template did not produce exactly one variant")
        product_id = variants[0]['id']

        quants = call('stock.quant', 'search_read',
                      [[['product_id', '=', product_id], ['location_id', '=', location_id]]],
                      {'fields': ['id', 'inventory_quantity'], 'limit': 2})
        if len(quants) > 1:
            fail("multiple stock quants found for the new product and location")
        if quants:
            quant_id = quants[0]['id']
        else:
            quant_id = call('stock.quant', 'create',
                            [{'product_id': product_id, 'location_id': location_id}])
        call('stock.quant', 'write', [[quant_id], {'inventory_quantity': quantity}])
        try:
            call('stock.quant', 'action_apply_inventory', [[quant_id]])
        except (TypeError, xmlrpc.client.Fault) as exc:
            # Some Odoo deployments return XML-RPC None from this action.  The
            # server can still commit the adjustment; verify it below.
            if 'cannot marshal None' not in str(exc) and 'cannot marshal None' not in getattr(exc, 'faultString', ''):
                raise
        state = call('stock.quant', 'read', [[quant_id]],
                     {'fields': ['quantity', 'inventory_quantity']})
        if not state or state[0].get('quantity') != quantity:
            fail("inventory adjustment was not applied")
        print(json.dumps({'result': template_id}, separators=(',', ':')))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: %s" % exc)


if __name__ == '__main__':
    main()
