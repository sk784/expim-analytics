from pathlib import Path
from collections import defaultdict, deque
from contextlib import contextmanager
import sqlite3
ROOT=Path(__file__).parent
SQL=ROOT/'sql'
@contextmanager
def connection(path):
    db=sqlite3.connect(path,timeout=10)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        with db: yield db
    finally: db.close()
def rebuild(db):
    db.execute('DELETE FROM fifo_allocations')
    events=db.execute('SELECT day,0 AS kind,id,product_id,qty FROM receipts UNION ALL SELECT day,1,id,product_id,qty FROM sales ORDER BY day,kind,id')
    queues=defaultdict(deque)
    for e in events:
        q=queues[e['product_id']]
        if e['kind']==0: q.append([e['id'],e['qty']]); continue
        left=e['qty']
        while left and q:
            lot=q[0]; used=min(left,lot[1]); left-=used; lot[1]-=used
            db.execute('INSERT INTO fifo_allocations VALUES(?,?,?)',(e['id'],lot[0],used))
            if not lot[1]: q.popleft()
        if left: raise ValueError(f"Недостаточно товара для продажи №{e['id']} от {e['day']}: не хватает {left} шт.")
def initialize(path):
    with connection(path) as db:
        db.executescript((SQL/'schema.sql').read_text())
        if not db.execute('SELECT 1 FROM metadata').fetchone():
            db.executescript('BEGIN IMMEDIATE;\n'+(SQL/'seed.sql').read_text())
            rebuild(db)
def add(path,kind,product,day,qty,price,market=None,fees=()):
    with connection(path) as db:
        db.execute('BEGIN IMMEDIATE')
        if kind=='receipt': db.execute('INSERT INTO receipts(product_id,day,qty,cost) VALUES(?,?,?,?)',(product,day,qty,price))
        elif kind=='sale':
            sid=db.execute('INSERT INTO sales(product_id,marketplace_id,day,qty,price) VALUES(?,?,?,?,?)',(product,market,day,qty,price)).lastrowid
            db.executemany('INSERT INTO financial_operations(sale_id,kind,amount) VALUES(?,?,?)',[(sid,k,v) for k,v in zip(('commission','logistics','advertising'),fees)])
        else: raise ValueError('Неизвестная операция')
        rebuild(db)
def totals(rows):
    out={k:sum(r[k] for r in rows) for k in ('revenue','cogs','expenses','profit','commission','logistics','advertising')}
    out['margin']=100*out['profit']/out['revenue'] if out['revenue'] else None
    return out
def report(path,start,end):
    with connection(path) as db:
        db.execute('BEGIN')
        sales=[dict(r) for r in db.execute((SQL/'reports.sql').read_text(),(start,end))]
        for s in sales:
            s['lots']=list(db.execute('SELECT r.day,r.cost,a.qty FROM fifo_allocations a JOIN receipts r ON r.id=a.receipt_id WHERE a.sale_id=? ORDER BY r.day,r.id',(s['id'],)))
        receipts=list(db.execute('SELECT r.*,p.name AS product FROM receipts r JOIN products p ON p.id=r.product_id WHERE day BETWEEN ? AND ? ORDER BY day,id',(start,end)))
        stock=list(db.execute('''WITH used AS (SELECT a.receipt_id,SUM(a.qty) qty FROM fifo_allocations a JOIN sales s ON s.id=a.sale_id WHERE s.day<=? GROUP BY a.receipt_id) SELECT p.name AS product,COALESCE(SUM(r.qty-COALESCE(u.qty,0)),0) qty,COALESCE(SUM((r.qty-COALESCE(u.qty,0))*r.cost),0) value FROM products p LEFT JOIN receipts r ON r.product_id=p.id AND r.day<=? LEFT JOIN used u ON u.receipt_id=r.id GROUP BY p.id ORDER BY p.id''',(end,end)))
        products=list(db.execute('SELECT * FROM products')); markets=list(db.execute('SELECT * FROM marketplaces'))
        return dict(sales=sales,receipts=receipts,stock=stock,products=products,markets=markets,total=totals(sales),by_product=[(p['name'],totals([s for s in sales if s['product_id']==p['id']])) for p in products],by_market=[(m['name'],totals([s for s in sales if s['marketplace_id']==m['id']])) for m in markets],stock_value=sum(r['value'] for r in stock))
