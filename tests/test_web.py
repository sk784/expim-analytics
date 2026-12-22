from fastapi.testclient import TestClient
import main

def test_web(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DB',str(tmp_path/'web.sqlite3'))
    with TestClient(main.app) as c:
        r=c.get('/'); assert r.status_code==200 and '1 610,00 ₽' in r.text
        assert c.get('/static/style.css').status_code==200
        r=c.post('/operations',data=dict(kind='sale',product=1,market=2,day='2026-12-08',qty=1,price='1500')); assert r.status_code==200 and '2 110,00 ₽' in r.text
        r=c.post('/operations',data=dict(kind='sale',product=1,market=2,day='2026-12-09',qty=1,price='1500')); assert 'Недостаточно товара' in r.text and '2 110,00 ₽' in r.text
        r=c.post('/operations',data=dict(kind='receipt',product=1,day='2026-12-09',qty=2,price='1200')); assert '2 400,00 ₽' in r.text

def test_period_and_charts(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', str(tmp_path/'period.sqlite3'))
    with TestClient(main.app) as c:
        r = c.get('/')
        assert r.status_code == 200
        assert '01.12.2026 — 07.12.2026' in r.text
        assert '9999-12-31' not in r.text and '0001-01-01' not in r.text
        assert 'Прибыль по товарам' in r.text and 'Структура выручки' in r.text
        r = c.get('/?start=2026-12-06&end=2026-12-07')
        assert '960,00 ₽' in r.text and '24,62%' in r.text
        r = c.get('/?start=2026-12-10&end=2026-12-11')
        assert 'Нет выручки за период.' in r.text
        r = c.get('/?start=2026-12-11&end=2026-12-10')
        assert 'Начало периода позже окончания' in r.text
        r = c.post('/operations', data=dict(kind='sale', product=1, market=2,
                   day='2026-12-08', qty=1, price='1', commission='2000'))
        assert 'Расходы и себестоимость превышают выручку' in r.text
        assert 'class="loss"' in r.text
        assert '01.12.2026 — 08.12.2026' in c.get('/').text

def test_blank_fees_and_localized_error(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DB', str(tmp_path/'polish.sqlite3'))
    with TestClient(main.app) as c:
        r = c.post('/operations', data=dict(kind='sale', product=1, market=2, day='2026-12-08', qty='01', price='01500.00', commission='', logistics='', advertising=''))
        assert '2 110,00 ₽' in r.text
        r = c.post('/operations', data=dict(kind='sale', product=1, market=2, day='2026-12-09', qty=1, price='1500'))
        assert 'от 09.12.2026: не хватает 1 шт.' in r.text
        assert '2 110,00 ₽' in r.text
