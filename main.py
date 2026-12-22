import os, sqlite3, re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from contextlib import asynccontextmanager
from urllib.parse import urlencode
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from core import initialize,report,add,connection
ROOT=Path(__file__).parent
DB=os.environ.get('EXPIM_DB',str(ROOT/'expim.sqlite3'))
@asynccontextmanager
async def lifespan(app):
    initialize(DB); yield
app=FastAPI(lifespan=lifespan)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
templates=Jinja2Templates(directory=ROOT/'templates')
templates.env.filters['money']=lambda v:f'{Decimal(v)/100:,.2f}'.replace(',',' ').replace('.',',')+' ₽'
templates.env.filters['pct']=lambda v:'—' if v is None else f'{v:.2f}%'.replace('.',',')
def day(v): return date.fromisoformat(v).isoformat()
def localize_error(message):
    return re.sub(r'\b(\d{4})-(\d{2})-(\d{2})\b', r'\3.\2.\1', message)
templates.env.filters['ru_date'] = lambda value: date.fromisoformat(value).strftime('%d.%m.%Y')

def history_bounds():
    with connection(DB) as db:
        row = db.execute("SELECT MIN(day), MAX(day) FROM (SELECT day FROM receipts UNION ALL SELECT day FROM sales)").fetchone()
    today = date.today().isoformat()
    return row[0] or today, row[1] or today

def period(start, end):
    first, last = history_bounds()
    # Accept links from the previous version without exposing sentinel dates.
    start = day(start) if start and start != '0001-01-01' else first
    end = day(end) if end and end != '9999-12-31' else last
    if start > end:
        raise ValueError('Начало периода позже окончания')
    return start, end

def chart_scale(rows):
    return max((abs(r['profit']) for _, r in rows), default=0) or 1

def money(v):
    try: d=Decimal(v)
    except InvalidOperation: raise ValueError('Некорректная сумма')
    if not d.is_finite() or d<0 or d>100000000 or d*100!=int(d*100): raise ValueError('Сумма должна быть от 0 до 100 млн, максимум два знака после запятой')
    return int(d*100)
@app.get('/')
def index(request:Request,start:str='',end:str='',error:str='',ok:str=''):
    try:
        start,end=period(start,end)
    except ValueError as e:
        start,end=history_bounds(); error=str(e)
    data=report(DB,start,end)
    return templates.TemplateResponse(request=request,name='index.html',context={**data,'product_scale':chart_scale(data['by_product']),'market_scale':chart_scale(data['by_market']),'start':start,'end':end,'error':error,'ok':ok})
@app.post('/operations')
async def operation(request:Request):
    f=await request.form(); start,end=history_bounds()
    try:
        start,end=period(str(f.get('start','')),str(f.get('end','')))
        kind=str(f['kind']); d=day(str(f['day'])); qty=int(str(f['qty'])); product=int(str(f['product']))
        if not 0<qty<=1000000: raise ValueError('Количество должно быть от 1 до 1 000 000')
        price=money(str(f['price'])); market=int(str(f['market'])) if kind=='sale' else None
        fees=[money(str(f.get(k) or '0')) for k in ('commission','logistics','advertising')] if kind=='sale' else []
        add(DB,kind,product,d,qty,price,market,fees)
        start=min(start,d); end=max(end,d); status={'ok':'Операция сохранена. Показатели пересчитаны.'}
    except (ValueError,KeyError,TypeError,sqlite3.IntegrityError) as e: status={'error':localize_error(str(e)) if not isinstance(e,sqlite3.IntegrityError) else 'Некорректный товар, площадка или операция'}
    return RedirectResponse('/?'+urlencode(dict(start=start,end=end,**status)),status_code=303)
