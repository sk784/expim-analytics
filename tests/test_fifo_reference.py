"""Independent reference: FIFO allocations via overlap of cumulative quantity intervals."""
from core import add, initialize, report, connection

def test_fifo_against_interval_reference(tmp_path):
    db = tmp_path / 'reference.sqlite3'
    initialize(db)
    # Change the opening lot and add later operations at different prices.
    add(db, 'receipt', 1, '2026-11-30', 2, 50000)
    add(db, 'receipt', 2, '2026-12-08', 3, 90123)
    add(db, 'sale', 1, '2026-12-09', 2, 123456, 2, [37, 23, 11])
    add(db, 'sale', 2, '2026-12-10', 5, 89012, 1, [100, 200, 300])
    with connection(db) as c:
        lots = list(c.execute('SELECT * FROM receipts ORDER BY day,id'))
        sales = list(c.execute('SELECT * FROM sales ORDER BY day,id'))
    for start, end in [('2026-11-01','2026-12-31'),('2026-12-06','2026-12-09'),('2026-12-01','2026-12-05')]:
        actual = report(db, start, end)
        expected = {}
        inventory = {}
        for product in (1,2):
            offset = 0
            intervals = []
            for lot in [r for r in lots if r['product_id']==product and r['day']<=end]:
                intervals.append((offset, offset+lot['qty'],lot['cost']))
                offset += lot['qty']
            sold = 0
            for sale in [s for s in sales if s['product_id']==product and s['day']<=end]:
                stop = sold+sale['qty']
                cost = sum(max(0,min(stop,b)-max(sold,a))*price for a,b,price in intervals)
                if sale['day']>=start:
                    expected[sale['id']] = cost
                sold = stop
            inventory[product] = (offset-sold,sum(max(0,b-max(a,sold))*price for a,b,price in intervals))
        assert {s['id']:s['cogs'] for s in actual['sales']} == expected
        assert [(r['qty'],r['value']) for r in actual['stock']] == list(inventory.values())
