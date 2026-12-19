from datetime import date, timedelta
from decimal import Decimal
from openpyxl import load_workbook

def rows(book,sheet):
    it=book[sheet].values; headers=next(it)
    return [dict(zip(headers,r),_row=i) for i,r in enumerate(it,2) if any(v is not None for v in r)]

def num(v):
    if v is None: raise ValueError('Missing numeric value')
    d=Decimal(str(v))
    if not d.is_finite(): raise ValueError('Invalid number')
    return d

def report(path,today=None):
    today=today or date.today(); b=load_workbook(path,read_only=True)
    try:
        exp=rows(b,'Expenses'); orders=rows(b,'Commitments'); needs={r['Category']:r['Remaining need'] for r in rows(b,'RemainingNeeds')}; categories=[]
        for a in rows(b,'Allocations'):
            c=a['Category']; budget=num(a['Approved budget']); spent=sum((num(r['total_cost']) for r in exp if r['category']==c and r['status']=='Paid'),Decimal(0)); committed=sum((num(r['total_cost']) for r in orders if r['category']==c and r['status']=='Open'),Decimal(0)); need=needs.get(c); forecast=None if need is None else spent+committed+num(need)
            categories.append(dict(category=c,budget=budget,spent=spent,committed=committed,cash_remaining=budget-spent,forecast=forecast,headroom=None if forecast is None else budget-forecast,status='Over budget' if spent>budget else 'Insufficient data' if forecast is None else 'Forecast overrun' if forecast>budget else 'Within budget',source=f'Allocations row {a["_row"]}; Expenses, Commitments, RemainingNeeds'))
        tasks=[]
        for r in rows(b,'Tasks'):
            if str(r['Status']).lower() in {'completed','cancelled','canceled','done'}: continue
            raw=r['Due date']; due=None if not raw else date.fromisoformat(str(raw)[:10]); state='No due date' if due is None else 'Overdue' if due<today else 'Due soon' if due<=today+timedelta(days=6) else 'Upcoming'
            tasks.append(dict(r,risk=state))
        return {'as_of':str(today),'categories':categories,'tasks':tasks}
    finally: b.close()
