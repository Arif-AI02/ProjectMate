# Keeps previous conversations available.
# Reads and writes chat records in a SQLite database.

import sqlite3
import json
from contextlib import closing
from pathlib import Path
DB = Path(__file__).parent / 'pm_history.sqlite3'


def connect():
    # Open the chat database and create its table if needed.
    c = sqlite3.connect(DB, timeout=15)
    c.execute('CREATE TABLE IF NOT EXISTS chats (session TEXT, project TEXT, actor TEXT, chat TEXT, title TEXT, history TEXT, context TEXT, PRIMARY KEY(session,project,actor,chat))')
    return c


def load(key):
    # Load a saved conversation.
    with closing(connect()) as c, c:
        r = c.execute('SELECT history,context FROM chats WHERE session=? AND project=? AND actor=? AND chat=?', key).fetchone()
    history = []
    context = None
    if r:
        history = json.loads(r[0])
        context = json.loads(r[1])
    return dict(history=history, context=context, draft=None, pending=None)


def store(key, thread):
    # Save conversation messages and context.
    if not thread['history']:
        return
    title = next((m['content'][:80] for m in thread['history'] if m['role'] == 'user'), 'Conversation')
    with closing(connect()) as c, c:
        c.execute('INSERT INTO chats VALUES (?,?,?,?,?,?,?) ON CONFLICT(session,project,actor,chat) DO UPDATE SET history=excluded.history,context=excluded.context', (*key, title, json.dumps(thread['history']), json.dumps(thread.get('context'))))


def listing(scope):
    # List conversations for the current user and project.
    with closing(connect()) as c, c:
        return dict(c.execute('SELECT chat,title FROM chats WHERE session=? AND project=? AND actor=? ORDER BY rowid DESC', scope))


def manage(key, action, title):
    # Rename or delete a saved conversation.
    with closing(connect()) as c, c:
        if action == 'delete':
            c.execute('DELETE FROM chats WHERE session=? AND project=? AND actor=? AND chat=?', key)
        else:
            c.execute('UPDATE chats SET title=? WHERE session=? AND project=? AND actor=? AND chat=?', (title[:80], *key))
