# Checks project budgets and task deadlines.
# Reads Excel and calculates risks using Python.

from datetime import date, timedelta
from decimal import Decimal
from openpyxl import load_workbook


def rows(book, sheet):
    # Use the first Excel row as the column names.
    values = book[sheet].values
    headers = next(values)
    records = []
    for row_number, values_row in enumerate(values, 2):
        if any(value is not None for value in values_row):
            record = dict(zip(headers, values_row))
            record['_row'] = row_number
            records.append(record)
    return records


def num(value):
    # Decimal keeps money calculations precise.
    if value is None:
        raise ValueError('Missing numeric value')
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError('Invalid number')
    return number


def category_total(records, category, status):
    # Add only records belonging to the selected category and status.
    total = Decimal(0)
    for record in records:
        if record['category'] == category and record['status'] == status:
            total += num(record['total_cost'])
    return total


def budget_status(budget, spent, forecast):
    # Missing future costs must not be treated as zero.
    if spent > budget:
        return 'Over budget'
    if forecast is None:
        return 'Insufficient data'
    if forecast > budget:
        return 'Forecast overrun'
    return 'Within budget'


def task_status(raw_date, today):
    # A task is due soon from today through the next six days.
    if not raw_date:
        return 'No due date'
    due = date.fromisoformat(str(raw_date)[:10])
    if due < today:
        return 'Overdue'
    if due <= today + timedelta(days=6):
        return 'Due soon'
    return 'Upcoming'


def report(path, today=None):
    # Read the workbook without changing it.
    if today is None:
        today = date.today()
    book = load_workbook(path, read_only=True)
    try:
        expenses = rows(book, 'Expenses')
        orders = rows(book, 'Commitments')
        needs = {}
        for record in rows(book, 'RemainingNeeds'):
            needs[record['Category']] = record['Remaining need']

        categories = []
        for allocation in rows(book, 'Allocations'):
            category = allocation['Category']
            budget = num(allocation['Approved budget'])
            spent = category_total(expenses, category, 'Paid')
            committed = category_total(orders, category, 'Open')
            need = needs.get(category)
            forecast = None
            headroom = None
            if need is not None:
                forecast = spent + committed + num(need)
                headroom = budget - forecast
            categories.append({
                'category': category,
                'budget': budget,
                'spent': spent,
                'committed': committed,
                'cash_remaining': budget - spent,
                'forecast': forecast,
                'headroom': headroom,
                'status': budget_status(budget, spent, forecast),
                'source': f'Allocations row {allocation["_row"]}; Expenses, Commitments, RemainingNeeds',
            })

        tasks = []
        for task in rows(book, 'Tasks'):
            if str(task['Status']).lower() in {'completed', 'cancelled', 'canceled', 'done'}:
                continue
            task['risk'] = task_status(task['Due date'], today)
            tasks.append(task)
        return {'as_of': str(today), 'categories': categories, 'tasks': tasks}
    finally:
        book.close()
