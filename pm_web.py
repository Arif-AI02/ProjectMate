# Connects the website to the Python application.
# Receives API requests and controls access to project data.

import os
import json
import hmac
import secrets
import shutil
import threading
import logging
from time import perf_counter
from performance_log import record, route_trace
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pm_engine import projects, respond, save
from check_risks import report
import pm_history
from openpyxl import load_workbook
from check_risks import rows
from fastapi.encoders import jsonable_encoder
ROOT = Path(__file__).parent
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount('/web', StaticFiles(directory=ROOT / 'web'), name='web')
sessions = {}
lock = threading.RLock()


class Input(BaseModel):
    project: str
    actor: str = ''
    chat: str = ''
    message: str = ''
    password: str = ''
    action: str = ''
    preview_id: str = ''


def bind_preview(thread):
    # Bind a purchase preview to the current conversation.
    pending = thread.get('pending')
    if pending is not None and 'preview_id' not in pending:
        pending['preview_id'] = secrets.token_urlsafe(32)


@app.get('/')
def home(request: Request):
    # Return the main web page.
    response = FileResponse(ROOT / 'web/index.html')
    response.set_cookie('pm_session', request.cookies.get('pm_session') or secrets.token_urlsafe(32), httponly=True, samesite='strict', max_age=31536000)
    return response


@app.middleware('http')
async def local_only(request, call_next):
    # Check that the request comes from an allowed local origin.
    from starlette.responses import JSONResponse
    if request.headers.get('host') not in ('127.0.0.1:8512', 'localhost:8512') or (request.method == 'POST' and request.headers.get('origin') not in ('http://127.0.0.1:8512', 'http://localhost:8512')):
        return JSONResponse({'detail': 'Local access only'}, status_code=403)
    return await call_next(request)


def found():
    # Find project folders using the configured data path.
    return projects(os.getenv('PROJECTMATE_DATA', str(ROOT / 'projects')))


@app.get('/api/projects')
def list_projects():
    # Return basic information for available projects.
    return {k: json.loads((v / 'project.json').read_text(encoding='utf-8-sig')) for k, v in found().items()}


@app.post('/api/chat')
def chat(data: Input, request: Request):
    # Handle a chat request and return the result.
    token = request.cookies.get('pm_session')
    folders = found()
    if not token or data.project not in folders:
        raise HTTPException(400, 'Invalid session or project')
    folder = folders[data.project]
    project = json.loads((folder / 'project.json').read_text(encoding='utf-8-sig'))
    path = folder / 'budget_test_copy.xlsx'
    if data.actor not in project['owners']:
        raise HTTPException(400, 'Unknown manager')
    with lock:
        if not path.exists():
            shutil.copy2(folder / 'budget.xlsx', path)
        session = sessions.setdefault(token, {'auth': set(), 'threads': {}})
        identity = (data.project, data.actor)
        expected = os.getenv('PROJECTMATE_MANAGER_PASSWORD', '')
        key = (token, *identity, data.chat)
        thread = session['threads'].setdefault((*identity, data.chat), pm_history.load(key))
        if data.action in {'rename', 'delete'}:
            pm_history.manage(key, data.action, data.message)
            if data.action == 'delete':
                session['threads'].pop((*identity, data.chat), None)
                thread = {'history': [], 'draft': None, 'pending': None}
        elif data.action == 'login':
            if not expected or not hmac.compare_digest(expected.encode(), data.password.encode()):
                raise HTTPException(403, 'Invalid password')
            session['auth'].add(identity)
        elif data.action == 'logout':
            session['auth'].discard(identity)
            for k, t in session['threads'].items():
                if k[:2] == identity:
                    t.update(draft=None, pending=None)
        elif data.action == 'confirm':
            if identity not in session['auth'] or not thread['pending'] or (not data.preview_id) or (not hmac.compare_digest(data.preview_id.encode(), thread['pending'].get('preview_id', '').encode())):
                raise HTTPException(403, 'Authentication and preview required')
            try:
                reply = save(path, {k: v for k, v in thread['pending'].items() if k != 'preview_id'}, project, data.actor, True)
            except Exception as e:
                reply = 'Save could not be confirmed; inspect audit before retrying. ' + str(e)
            thread.update(draft=None, pending=None)
            thread['history'].append({'role': 'assistant', 'content': reply})
        elif data.action == 'cancel':
            thread.update(draft=None, pending=None)
            thread['history'].append({'role': 'assistant', 'content': 'Purchase cancelled. Nothing was saved.'})
        elif data.action == 'message':
            if not data.message.strip() or len(data.message) > 8000:
                raise HTTPException(400, 'Invalid message length')
            respond(data.message, thread, folder, path, project, data.actor, identity in session['auth'])
        bind_preview(thread)
        if data.action not in {'delete', 'rename'}:
            pm_history.store(key, thread)
        return {'titles': pm_history.listing((token, *identity)), 'history': thread['history'], 'pending': thread['pending'], 'authorized': identity in session['auth']}


@app.get('/api/dashboard/{project_id}')
def dashboard(project_id: str, request: Request, actor: str=''):
    # Read project information for the dashboard.
    folders = found()
    if project_id not in folders:
        raise HTTPException(404, 'Unknown project')
    folder = folders[project_id]
    path = folder / 'budget_test_copy.xlsx'
    if not path.exists():
        path = folder / 'budget.xlsx'
    with lock:
        session = sessions.get(request.cookies.get('pm_session'), {})
        if (project_id, actor) not in session.get('auth', set()):
            raise HTTPException(403, 'Manager authentication required')
        facts = report(path)
        book = load_workbook(path, read_only=True)
        try:
            facts['purchases'] = rows(book, 'Expenses')
            facts['commitments'] = rows(book, 'Commitments')
        finally:
            book.close()
        facts['audit'] = [json.loads(line) for line in (folder / 'audit.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()] if (folder / 'audit.jsonl').exists() else []
        facts['currency'] = json.loads((folder / 'project.json').read_text(encoding='utf-8-sig'))['currency']
        facts['workbook'] = path.name
    return jsonable_encoder(facts)
# Stream only message requests. Explicit purchase confirmation remains a separate endpoint action.
from fastapi.responses import StreamingResponse
from queue import Queue, Empty
from copy import deepcopy
from ask_pdf import stream_context, Cancelled, check_cancel
active = {}
active_lock = threading.Lock()


@app.post('/api/stop')
def stop(data: Input, request: Request):
    # Cancel an active response.
    key = (request.cookies.get('pm_session'), data.project, data.actor, data.chat)
    with active_lock:
        event = active.get(key)
        if event:
            event.set()
    return {'stopping': bool(event)}


@app.post('/api/stream')
def stream(data: Input, request: Request):
    # Send chat response events to the browser.
    token = request.cookies.get('pm_session')
    folders = found()
    if not token or data.project not in folders or data.action != 'message' or (not data.message.strip()) or (len(data.message) > 8000):
        raise HTTPException(400, 'Invalid request')
    folder = folders[data.project]
    project = json.loads((folder / 'project.json').read_text(encoding='utf-8-sig'))
    if data.actor not in project['owners']:
        raise HTTPException(400, 'Unknown manager')
    key = (token, data.project, data.actor, data.chat)
    identity = (data.project, data.actor)
    path = folder / 'budget_test_copy.xlsx'
    event = threading.Event()
    queue = Queue()
    started = perf_counter()
    first = None
    count = 0
    outcome = 'error'
    with active_lock:
        if key in active:
            raise HTTPException(409, 'Request already active')
        active[key] = event

    def emit(kind, value):
        # Handle emit.
        nonlocal first, count, outcome
        if kind == 'token':
            count += 1
            if first is None:
                first = (perf_counter() - started) * 1000
        elif kind in {'final', 'stopped', 'error'}:
            outcome = kind
            if kind == 'final' and value['history'] and ('[Incomplete response:' in value['history'][-1]['content']):
                outcome = 'incomplete'
        queue.put({'type': kind, 'value': value})

    def worker():
        # Handle worker.
        trace = route_trace.set(())
        ctx = stream_context.set((event, lambda text: emit('token', text)))
        try:
            with lock:
                check_cancel()
                if not path.exists():
                    shutil.copy2(folder / 'budget.xlsx', path)
                session = sessions.setdefault(token, {'auth': set(), 'threads': {}})
                thread = deepcopy(session['threads'].get((*identity, data.chat)) or pm_history.load(key))
                respond(data.message, thread, folder, path, project, data.actor, identity in session['auth'])
                check_cancel()
                bind_preview(thread)
                pm_history.store(key, thread)
                session['threads'][*identity, data.chat] = thread
                emit('final', {'titles': pm_history.listing((token, *identity)), 'history': thread['history'], 'pending': thread['pending'], 'authorized': identity in session['auth']})
        except Cancelled:
            emit('stopped', 'Generation stopped. No purchase was saved.')
        except Exception as exc:
            emit('error', str(exc))
        finally:
            stream_context.reset(ctx)
            try:
                record(ROOT / 'research' / 'application_latency_v2.csv', data.project, outcome, (perf_counter() - started) * 1000, first, count, ' > '.join(route_trace.get()) or 'unknown')
            except (OSError, ValueError):
                logging.exception('Performance log unavailable')
            route_trace.reset(trace)
            with active_lock:
                active.pop(key, None)
            queue.put(None)
    threading.Thread(target=worker, daemon=True).start()

    def events():
        # Handle events.
        try:
            while True:
                try:
                    item = queue.get(timeout=1)
                except Empty:
                    yield ': waiting\n\n'
                    continue
                if item is None:
                    break
                yield ('data: ' + json.dumps(jsonable_encoder(item)) + '\n\n')
        finally:
            event.set()
    return StreamingResponse(events(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@app.get('/api/inference-status')
def inference_status():
    # Return information about the configured AI connection.
    from inference_config import endpoints, remote_open
    from urllib.request import Request, urlopen
    try:
        choices = endpoints()
    except ValueError:
        return {'mode': 'Configuration error'}
    for base, remote in choices:
        try:
            req = Request(base + '/models')
            with remote_open(req, timeout=2) if remote else urlopen(req, timeout=2) as r:
                mid = json.load(r)['data'][0]['id']
            if mid.replace('\\', '/').split('/')[-1] != 'projectmate-v2-q4_k_m.gguf':
                continue
            return {'mode': 'Remote model reachable' if remote else 'Local model reachable'}
        except Exception:
            pass
    return {'mode': 'AI unavailable'}
