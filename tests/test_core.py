import pytest
from core import initialize,report,add
@pytest.fixture
def db(tmp_path):
    p=tmp_path/'test.sqlite3'; initialize(p); return p
def get(db,start='2026-12-01',end='2026-12-31'): return report(db,start,end)
def test_baseline(db):
    r=get(db); assert [s['cogs'] for s in r['sales']]==[180000,100000,120000]
    assert [r['total'][k] for k in ('revenue','cogs','expenses','profit')]==[690000,400000,129000,161000]
    assert r['stock_value']==280000
    assert [(s['qty'],s['value']) for s in r['stock']]==[(1,100000),(3,180000)]
def test_period(db):
    r=get(db,'2026-12-06','2026-12-07'); assert r['total']['profit']==96000; assert r['total']['cogs']==220000
    assert get(db,end='2026-12-05')['stock_value']==500000
    assert get(db,'2026-12-08','2026-12-09')['total']['margin'] is None
def test_backdated_and_atomic(db):
    add(db,'receipt',1,'2026-11-30',1,50000)
    r=get(db); assert r['total']['cogs']==350000; assert r['total']['profit']==211000
    with pytest.raises(ValueError): add(db,'sale',1,'2026-12-02',3,150000,1,[0,0,0])
    assert get(db)['total']==r['total']
    initialize(db); assert get(db)['total']==r['total']
def test_new_operations(db):
    add(db,'receipt',1,'2026-12-08',2,120000); assert get(db)['stock'][0]['value']==340000
    add(db,'sale',1,'2026-12-09',1,150000,2,[0,0,0]); assert get(db)['total']['profit']==211000
    with pytest.raises(ValueError): add(db,'sale',1,'2026-12-10',3,150000,1,[0,0,0])
    assert get(db)['stock'][0]['qty']==2
