# Measures the speed of ProjectMate responses.
# Saves timing and routing details for evaluation.

"""Local latency metrics; never store question text, passwords or answers."""
import csv
from contextvars import ContextVar
route_trace = ContextVar('route_trace', default=())


def mark_route(label):
    # Remember which processing route handled the question.
    route_trace.set(route_trace.get() + (label,))
import threading
from datetime import datetime, timezone
from pathlib import Path
_lock = threading.Lock()
FIELDS = ['utc', 'project', 'outcome', 'elapsed_ms', 'first_token_ms', 'streamed_tokens_events', 'route']


def record(path, project, outcome, elapsed_ms, first_token_ms, events, route='unknown'):
    # Save timing information for later evaluation.
    path = Path(path)
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size:
            with path.open(newline='', encoding='utf-8') as old:
                if next(csv.reader(old), []) != FIELDS:
                    raise ValueError('Latency schema mismatch; use application_latency_v2.csv')
        header = not path.exists() or path.stat().st_size == 0
        with path.open('a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if header:
                writer.writerow(FIELDS)
            writer.writerow([datetime.now(timezone.utc).isoformat(), project, outcome, round(elapsed_ms, 2), '' if first_token_ms is None else round(first_token_ms, 2), events, route])
