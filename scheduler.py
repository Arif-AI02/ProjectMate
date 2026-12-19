# Runs automatic project monitoring and reporting.
# Checks risks and sends daily or weekly emails when needed.

"""One scheduled monitoring run; local reports by default, optional SMTP."""
import argparse
import json
import logging
import os
import tempfile
from pathlib import Path
from datetime import date
from contextlib import contextmanager
from notifications import run
from weekly_report import build
from daily_report import build as build_daily
from email_service import send
ROOT = Path(__file__).resolve().parent


@contextmanager
def lock(path):
    # Prevent two scheduled runs from changing the same state.
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as f:
        f.seek(0, 2)
        if not f.tell():
            f.write(b'0')
            f.flush()
        f.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def atomic(path, text):
    # Write a temporary file before replacing the saved file.
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def execute(workbook, state, today, project, currency, email=False, weekly=False):
    # Run monitoring and send reports that are due.
    workbook, state = (Path(workbook), Path(state))
    if workbook.resolve() == state.resolve():
        raise ValueError('Separate workbook and state required')
    with lock(state.with_suffix('.scheduler.lock')):
        delivery = state.with_suffix('.delivery.json')
        before = json.loads(state.read_text(encoding='utf-8')) if state.exists() else {'events': []}
        meta = json.loads(delivery.read_text(encoding='utf-8')) if delivery.exists() else {'cursor': len(before['events']), 'week': None}
        # Persist baseline before risk detection, so failures can be retried.
        atomic(delivery, json.dumps(meta))
        events = run(workbook, state, today)
        history = json.loads(state.read_text(encoding='utf-8'))['events']
        if meta['cursor'] > len(history):
            raise ValueError('History truncated; review delivery state')
        pending = history[meta['cursor']:]
        day = today.isoformat()
        daily_output = state.parent / f'daily_{state.stem}_{day}.txt'
        if meta.get('day') != day or not daily_output.exists():
            daily_body = build_daily(workbook, today, project, currency, pending)
            atomic(daily_output, daily_body)
            if email and meta.get('day') != day:
                send(f'{project}: daily project report {day}', daily_body)
                meta['day'] = day
                atomic(delivery, json.dumps(meta))
                logging.info('Daily email accepted by SMTP: %s %s', project, day)
        if email and pending:
            send(f'{project}: risk updates', '\n'.join((e.get('message', str(e)) for e in pending)))
            meta['cursor'] = len(history)
            atomic(delivery, json.dumps(meta))
            logging.info('Risk email accepted by SMTP: %s', project)
        year, week, _ = today.isocalendar()
        key = f'{year}-W{week:02}'
        if weekly or meta['week'] != key:
            body = build(workbook, today, project, currency)
            output = state.parent / f'weekly_{state.stem}_{key}.txt'
            atomic(output, body)
            if email and meta['week'] != key:
                send(f'{project}: weekly report {key}', body)
                meta['week'] = key
                atomic(delivery, json.dumps(meta))
                logging.info('Weekly email accepted by SMTP: %s %s', project, key)
            print(f'Weekly report: {output}')
        print(f"Risk check completed: {len(events)} notifications; {len(history) - meta['cursor']} pending email events.")
        return events


def main():
    # Run this file when it is started from the command line.
    p = argparse.ArgumentParser()
    p.add_argument('--workbook', type=Path, required=True)
    p.add_argument('--state', type=Path, required=True)
    p.add_argument('--project', default='SL-001')
    p.add_argument('--currency', default='BDT')
    p.add_argument('--email', action='store_true')
    p.add_argument('--weekly', action='store_true')
    p.add_argument('--as-of', type=date.fromisoformat)
    p.add_argument('--log', type=Path, default=ROOT / 'scheduler.log')
    a = p.parse_args()
    logging.basicConfig(filename=a.log, level=logging.INFO, encoding='utf-8', format='%(asctime)s %(levelname)s %(message)s')
    try:
        if a.email and a.as_of:
            raise ValueError('Simulated dates cannot send email')
        events = execute(a.workbook, a.state, a.as_of or date.today(), a.project, a.currency, a.email, a.weekly)
        logging.info('Completed %s: %s new events', a.project, len(events))
        return 0
    except Exception:
        logging.exception('Monitoring failed')
        print('Monitoring failed; see scheduler.log')
        return 1
if __name__ == '__main__':
    raise SystemExit(main())
