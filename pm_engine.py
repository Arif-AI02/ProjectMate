# Controls the main ProjectMate conversation.
# Chooses the correct function and manages purchase drafts.

"""ProjectMate single-box local prototype for Dataset V3 workbooks."""
import os
import json
import hmac
import shutil
import re
import uuid
from datetime import date, timedelta
from pathlib import Path
from ask_pdf import route, answer, advice, complete, SUMMARY_PROMPT, Cancelled, check_cancel
from check_risks import report
from performance_log import mark_route
from edit_excel import extract_purchase
from record_purchase import preview, save


def projects(root):
    # Find the available project folders.
    return {p.parent.name: p.parent for p in Path(root).rglob('project.json')}


def match_category(query, categories):

    # Find one matching budget category from the user wording.
    def tokens(value):
        # Handle tokens.
        return [w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith(('ss', 'us', 'is'))) else w for w in re.findall('[a-z0-9]+', str(value).casefold())]
    words = tokens(query)
    if not words:
        return None
    exact = [c for c in categories if tokens(c) == words]
    if len(exact) == 1:
        return exact[0]
    matches = [c for c in categories if set(words) <= set(tokens(c))]
    return matches[0] if len(matches) == 1 else None


def fast_route(message, context=None, categories=()):
    # Match common questions before calling the AI model.
    q = ' '.join(message.lower().strip().rstrip('?.!').split())
    q = re.sub('\\b(wht|totl|budgt|aproved|apprved|overdu|exced)\\b', lambda m: {'wht': 'what', 'totl': 'total', 'budgt': 'budget', 'aproved': 'approved', 'apprved': 'approved', 'overdu': 'overdue', 'exced': 'exceed'}[m.group()], q)
    # Strip polite request wrappers without changing the requested subject.
    q = re.sub('^(?:(?:could|can|would|will) you (?:please )?)?(?:please )?(?:tell me(?: about)?|show me|give me|let me know)\\s+', '', q)
    q = re.sub('^the ', '', q)
    q = re.sub(' please$', '', q)

    def decision(intent, **kwargs):
        # Handle decision.
        return dict(intent=intent, question=message, **kwargs)

    # Recognize course catalogue questions without model routing.
    if re.search(r'\b(?:courses?|scratch|python|electronics|robotics)\b', q) and re.search(r'\b(?:offer|age|ages|catalogue|list)\b', q):
        if not re.search(r'\b(?:purchase|buy|record|spent|budget|cost|price|deadline|task)\b', q):
            return decision('doc_question')

    # Route clear financial and task questions before asking the model.
    q = re.sub(r'\bspnd\b', 'spent', q)
    q = re.sub(r'\bmarkting\b', 'marketing', q)
    if re.search(r'\b(?:spent|spend|expenditure|costs)\b', q) and re.search(r'\b(?:how much|what|show|total)\b', q):
        matches = [c for c in categories if any(
            re.search(r'\b' + re.escape(word) + r'\b', q)
            for word in re.findall(r'[a-z]+', c.lower()) if len(word) > 3)]
        if len(matches) == 1:
            return decision('budget_status', category=matches[0])
        if re.search(r'\b(?:total|overall)\b', q):
            return decision('budget_status')
    if re.search(r'\b(?:categories|category)\b', q) and re.search(r'\b(?:exceed|overrun|overspend)\b', q):
        return decision('budget_overrun')
    if re.search(r'\btasks?\b', q) and 'overdue' in q and 'policy' not in q:
        period = 'overdue_and_due_soon' if 'due soon' in q else 'overdue'
        return decision('task_deadlines', period=period)
    if re.search(r'\b(?:actions|steps|recommendations)\b', q) and 'risk' in q:
        return decision('risk_advice')
    if 'mission' in q and 'vision' in q:
        return decision('doc_question')
    # Metadata is authoritative for the selected project, not the model.
    if re.fullmatch("(?:(?:what is|what's) )?(?:(?:my|our|the|this|current|selected) )?project (?:name|title)|(?:what is|what's) (?:(?:my|our|the|this) )?project called|name of (?:(?:my|our|the|this) )?project", q):
        return decision('project_metadata', field='name')
    if re.fullmatch("(?:(?:what is|what's) )?(?:(?:my|our|the|this|current|selected) )?project (?:id|identifier|currency)|(?:who are )?(?:(?:my|our|the|this) )?project owners", q):
        return decision('project_metadata', field='owners' if q.endswith('owners') else 'currency' if q.endswith('currency') else 'project_id')
    if re.fullmatch("(?:what is|what's) (?:my|our|the|this) (?:project )?(?:mission|vision|tagline|scope|objective|goal|deadline|office address)|(?:who is|who are) (?:my|our|the|this) (?:project manager|project managers|founders|cofounders)", q):
        return decision('doc_question')
    if re.fullmatch('(?:what is |show )?(?:the |our )?total (?:(?:approved|project|overall) )*budget', q):
        return decision('budget_total')
    if re.fullmatch('(?:are we going to|will we|do we expect to|are we expected to) exceed (?:our |the )?(?:overall |total |project )?budget|(?:overall|total|project) budget overrun|are we over (?:our |the )?(?:overall |total |project )budget', q):
        return decision('budget_overrun', category=None)
    if re.fullmatch('(?:will|can|is) (?:the |our )?(?:overall |total )?project (?:exceed|overspend|expected to exceed|going to exceed) (?:its |the |our )?(?:approved |total )?budget', q):
        return decision('budget_overrun', category=None)
    if re.fullmatch('(?:show |check )?(?:the |our )?budget (?:status|overview|summary|risks)', q):
        return decision('budget_status')
    if re.fullmatch('(?:when is |what is |show )?(?:the |our )?(?:project |planned |project planned )?(?:completion date|completion|finish date|end date)', q):
        return decision('doc_question')
    if re.search('\\broof access\\b', q) or (re.search('\\bbattery\\b', q) and re.search('\\b(?:model|serial|specification)\\b', q)):
        return decision('doc_question')
    # Explicit category forecast requests must use workbook facts, not PDF search.
    m = re.fullmatch('(?:are we going to|will we|do we expect to|are we expected to) exceed (?:our |the )?(.+?) budget', q)
    if m:
        return decision('budget_status', category=m.group(1))
    m = re.fullmatch('(?:what is|show|check) (?:our |the )?(.+?) budget(?: status| forecast)?', q)
    if m and m.group(1) not in {'approved', 'overall', 'total', 'project', 'current'}:
        return decision('budget_status', category=m.group(1))
    if q.startswith('what about '):
        category = match_category(q[11:], categories)
        if category:
            return decision('budget_status', category=category)
    if re.search('\\b(?:over budget|budget overrun|overspend)\\b', q) and re.search('\\b(?:how much|expected|forecast|are we)\\b', q):
        return decision('budget_overrun', category=(context or {}).get('category'))
    if re.fullmatch('(?:(?:show|list|identify) )?(?:overdue tasks?|(?:which|what) tasks are overdue)(?:(?: and (?:their )?)? owners| and (?:their )?owners)?', q):
        return decision('task_deadlines', period='overdue')
    if re.fullmatch('(?:(?:show|list|identify) (?:the )?)?tasks? (?:without (?:a )?(?:due dates?|deadlines?)|with no (?:due dates?|deadlines?))|(?:which|what) tasks? (?:have no|lack (?:a )?) (?:due dates?|deadlines?)', q):
        return decision('task_deadlines', period='no_due_date')
    if re.fullmatch('(?:which tasks are |what tasks are |show )?due this (?:calendar )?week|tasks due this (?:calendar )?week', q):
        return decision('task_deadlines', period='this_week')
    if re.fullmatch('(?:show )?tasks due soon|due soon tasks|(?:which|what) tasks are due soon', q):
        return decision('task_deadlines', period='due_soon')
    if (context or {}).get('intent') in {'budget_total', 'budget_status', 'budget_overrun'}:
        category = match_category(re.sub('^what about ', '', q), categories)
        if category:
            return decision('budget_status', category=category)
    if re.fullmatch('(?:next task(?:s)?(?: what i need to do)?|what (?:is my next task|(?:do|should) i (?:need to )?do next)|upcoming tasks|my next task)', q):
        return {'intent': 'next_tasks', 'question': message, 'category': None}
    # Only unambiguous standalone requests bypass the model.
    patterns = {'budget_status': '(?:show (?:me )?(?:the )?)?(?:budget status|budget risks|budget overview|budget summary|current budget status|check budget|check budget risks)', 'task_deadlines': '(?:show (?:me )?(?:the )?)?(?:task deadlines|deadline risks|overdue tasks|check deadlines|check deadline risks)', 'weekly_report': '(?:show (?:me )?(?:the )?)?(?:weekly report|weekly summary)'}
    for intent, pattern in patterns.items():
        if re.fullmatch(pattern, q):
            return {'intent': intent, 'question': message, 'category': None}
    if re.fullmatch('(?:what is|what are|who is|when is|where is|how many) (?:the )?(?:project (?:goal|objective|scope|mission|vision|name)|mission|vision|tagline|cofounders|founders|acceptance criteria)', q):
        return {'intent': 'doc_question', 'question': message}
    if re.fullmatch('(?:explain|describe|summarize|summarise) (?:the )?[a-z0-9 -]+(?: in detail)?', q) and re.search('\\bproject\\b', q):
        return decision('doc_question')
    if re.fullmatch('(?:what (?:courses|services|courses and services) do we offer|what we offer|what is our office address|project name)', q):
        return decision('doc_question')
    if re.fullmatch('(?:what is|what are|who is|where is|when is|how many) (?:our |the )?(?:project name|office address|mission|vision|tagline|project objectives|project scope)', q):
        return decision('doc_question')
    if re.fullmatch('what purchases require approval from both co-founders', q):
        return decision('doc_question')
    if re.fullmatch('(?:what approval is required for purchases above [a-z0-9,. ]+|what is the maximum class size)', q):
        return decision('doc_question')
    if re.fullmatch('check (?:the )?approved budget(?: of [a-z0-9,. ]+)?', q):
        return decision('budget_status')
    return None


def new_purchase(message):
    # Check whether the message starts a new purchase.
    return bool(re.match('\\s*(?:i|we)\\s+(?:bought|purchased)\\s+\\d+\\s+', message, re.I))


def purchase_step(message, previous, categories):
    # Collect purchase details and apply the latest correction.
    draft = {} if new_purchase(message) else dict(previous or {})
    q = message.strip().lower().rstrip('.!')
    updates = {}
    initial = re.search(r'\b(?:purchase|buy)\s+(?:of\s+)?(\d+)\s+(.+?)\s+at\s+(?:BDT|RM|EUR)?\s*([\d,.]+)\s+each\b', message, re.I)
    if initial:
        draft = {}
        updates.update(quantity=int(initial[1]), description=initial[2], unit_cost=initial[3])
    if re.search(r'\b(?:has been|was|is) paid\b', q):
        updates['status'] = 'Paid'
    correction = re.search(r'\b(?:quantity|qty)\s+from\s+\d+\s+to\s+(\d+)\b', q)
    if correction:
        updates['quantity'] = int(correction[1])
    for category in categories:
        if re.search(r'\b(?:under|category(?: is)?\s*:?)\s+' + re.escape(category) + r'\b', message, re.I):
            updates['category'] = category
    if q in {'paid', 'open'}:
        updates['status'] = q.title()
    status_match = re.search('\\b(?:payment )?status(?: is)?\\s*[:=]?\\s*(paid|open)\\b', q)
    if status_match:
        updates['status'] = status_match[1].title()
    if q in {'true', 'false', 'yes', 'no', 'planned', 'not planned'}:
        updates['planned'] = q in {'true', 'yes', 'planned'}
    if re.search('\\b(?:not planned|unplanned)\\b', q):
        updates['planned'] = False
    elif re.search('\\bplanned purchase\\b', q):
        updates['planned'] = True
    # Explicit planned answers take priority over general wording.
    planned = re.search(r'\bplanned(?: purchase)?\s*[:=]\s*(yes|no|true|false)\b', q)
    if planned:
        updates['planned'] = planned[1] in ('yes', 'true')
    # Read the item name from a labelled field or correction.
    description = re.search(r'(?:^|[;\n]|\.\s+)(?:set\s+)?(?:item\s+)?description\s*(?::|=|\bis\b|\bto\b)\s*([^;\n]+?)(?=\.\s|$|[;\n])', message, re.I)
    if description:
        updates['description'] = description[1].strip().rstrip('.')
    m = re.match('(?:actually[, ]+|correction[: ,]+)?(?:i|we) (?:bought|purchased) (\\d+) ([^.!;\\n,]+)', message.strip(), re.I)
    if m:
        updates.update(quantity=int(m[1]), description=m[2].rstrip('.!'))
    m = re.search('\\b(?:quantity|qty)(?: is| should be| to)?\\s*[:=]?\\s*(\\d+)\\b', message, re.I)
    if m:
        updates['quantity'] = int(m[1])
    patterns = {'date': '\\b(\\d{4}-\\d{2}-\\d{2})\\b', 'unit_cost': '(?:each(?:\\s+[\\w-]+){0,5}\\s+costs?|unit (?:price|cost)(?: is| should be| to)?)\\s*[:=]?\\s*(?:BDT|RM)?\\s*([\\d,]+(?:\\.\\d+)?)', 'supplier': '(?:the )?supplier(?: name)?(?: is)?\\s*[:=]?\\s+(.+?)(?=\\.\\s|[;\\n]|$)', 'category': '(?:the )?category(?: is)?\\s*[:=]?\\s+(.+?)(?=\\.\\s|[;\\n]|$)', 'approval_ref': 'approval reference(?: is)?\\s*[:=]?\\s+([\\w-]+)', 'po_ref': '(?:purchase order reference|po_ref)(?: is)?\\s*[:=]?\\s+([\\w-]+)', 'tx_id': 'transaction (?:ID|reference)(?: is)?\\s*[:=]?\\s+([\\w-]+)'}
    for field, pattern in patterns.items():
        m = re.search(pattern, message, re.I)
        if m:
            updates[field] = m[1].strip().rstrip('.')
    # Stop supplier text at the next field in a combined message.
    if 'supplier' in updates:
        updates['supplier'] = re.split(r',\s*(?:and\s+)?(?:yes|no|approval|category|planned)\b', updates['supplier'], maxsplit=1, flags=re.I)[0]
    if 'unit_cost' in updates:
        updates['unit_cost'] = updates['unit_cost'].replace(',', '')
    if not updates:
        # Model fallback can fill blanks, never overwrite existing values.
        extracted = extract_purchase(message, None)
        updates = {k: v for k, v in extracted.items() if v is not None and v != '' and (draft.get(k) in (None, ''))}
    if not updates:
        raise ValueError('No purchase details recognized. Please specify the field and new value.')
    draft.update(updates)
    # Never infer payment from words such as bought or completed.
    if draft.get('status') not in ('Paid', 'Open'):
        draft.pop('status', None)
    if isinstance(draft.get('planned'), str):
        v = draft['planned'].strip().lower()
        if v in {'true', 'false', 'yes', 'no'}:
            draft['planned'] = v in {'true', 'yes'}
    if draft.get('category'):
        category = match_category(draft['category'], categories)
        if category:
            draft['category'] = category
    return draft


def money(value, currency):
    # Format a number as a currency amount.
    return 'Unknown' if value is None else f'{currency} {value:,.2f}'


def cell(value):
    # Prepare a value for display in a table.
    return str(value).replace('|', '\\|').replace('\n', ' ')


def budget_reply(cats, currency, as_of, total_only=False):
    # Turn budget calculations into a readable answer.
    m = lambda v: money(v, currency)
    if total_only:
        lines = [f"The total approved budget is **{m(sum((r['budget'] for r in cats)))}**.", '', 'Here is the allocation by category:', '', '| Category | Approved budget |', '|---|---:|']
        lines += [f"| {cell(r['category'])} | {m(r['budget'])} |" for r in cats]
    else:
        lines = []
        if len(cats) == 1:
            r = cats[0]
            lines.append(f"Here is the financial position for **{cell(r['category'])}**.")
            if r['forecast'] is not None and r['forecast'] > r['budget']:
                excess = r['forecast'] - r['budget']
                pct = f" ({excess / r['budget']:.1%})" if r['budget'] else ''
                lines.append(f'\nThis category is expected to exceed its budget by **{m(excess)}{pct}**.')
            elif r['forecast'] is None:
                lines.append('\nThe forecast cannot be confirmed because remaining cost estimates are missing.')
            lines += ['', '| Financial breakdown | Amount |', '|---|---:|']
            for label, k in [('Approved budget', 'budget'), ('Already spent', 'spent'), ('Open commitments', 'committed'), ('Forecast expenditure', 'forecast')]:
                lines.append(f'| {label} | {m(r[k])} |')
            lines.append(f"\n**Status:** {r['status']}.")
        else:
            lines = [f"The selected categories have spent **{m(sum((r['spent'] for r in cats)))}** of their approved {m(sum((r['budget'] for r in cats)))}.", '', '| Category | Approved | Spent | Committed | Forecast | Status |', '|---|---:|---:|---:|---:|---|']
            lines += [f"| {cell(r['category'])} | {m(r['budget'])} | {m(r['spent'])} | {m(r['committed'])} | {m(r['forecast'])} | {cell(r['status'])} |" for r in cats]
        if any((r['forecast'] is None for r in cats)):
            lines.append('\nSome forecasts are unknown; missing estimates are not treated as zero.')
        if any((r['forecast'] is not None and r['forecast'] > r['budget'] for r in cats)):
            lines.append('\n**Suggested next step:** Review remaining costs in categories with forecast overruns.')
    lines += ['', '**Workbook sources**'] + [f"- {cell(r['category'])}: {r['source']}" for r in cats]
    return '\n'.join(lines)


def task_reply(tasks, period):
    # Turn matching tasks into a readable answer.
    if not tasks:
        return 'There are no matching open tasks.'
    label = {'overdue_and_due_soon': 'overdue or due soon', 'overdue': 'overdue', 'due_soon': 'due soon', 'this_week': 'due this calendar week', 'no_due_date': 'without a due date'}.get(period, 'requiring attention')
    lines = [f'There are **{len(tasks)} open tasks {label}**.', '', '| Task | Owner | Due | Status | Source |', '|---|---|---|---|---|']
    for t in tasks:
        lines.append('| ' + ' | '.join((cell(x) for x in [t['Task ID'] + ' ' + t['Task'], t['Owner'], str(t['Due date'] or 'Not set')[:10], t['risk'], f"Tasks row {t['_row']}"])) + ' |')
    return '\n'.join(lines)


def overall_forecast(cats, currency):
    # Calculate the overall forecast only when all estimates are available.
    m = lambda v: money(v, currency)
    missing = [r['category'] for r in cats if r['forecast'] is None]
    known = sum((max(0, r['forecast'] - r['budget']) for r in cats if r['forecast'] is not None))
    if not cats:
        return 'No budget allocations found.'
    if missing:
        head = 'Overall project forecast cannot be confirmed because forecast data is missing for ' + ', '.join(missing) + '.'
    else:
        total = sum((r['forecast'] for r in cats))
        budget = sum((r['budget'] for r in cats))
        head = f'Overall forecast: {m(total)} against approved budget {m(budget)}. ' + (f'Expected project overrun: {m(total - budget)}.' if total > budget else f'No overall forecast overrun; headroom: {m(budget - total)}.')
    return head + '\n\nTotal known category-level overruns: **' + m(known) + '**. Category overruns are not necessarily an overall project overrun.'


def respond(message, thread, folder, path, project, actor, authorized):
    # Choose the requested action and update the conversation.
    mark_route('command')
    # Read the workbook only once per message, never reuse old financial data.
    snapshot = None

    def facts_once():
        nonlocal snapshot
        if snapshot is None:
            snapshot = report(path)
        return snapshot

    history = thread['history']
    history.append({'role': 'user', 'content': message})
    try:
        command = message.strip().lower().rstrip('.!')
        if command in {'cancel', 'cancel purchase', 'cancel this purchase', 'cancel the purchase', 'discard', 'discard purchase'}:
            thread.update(draft=None, pending=None)
            reply = 'Purchase cancelled.'
        elif command in {'confirm', 'confirm and save', 'save it'}:
            reply = 'Use the Confirm and save button on the preview.' if thread['pending'] else 'No purchase preview is ready. Please provide the remaining purchase details.'
        elif command in {'hi', 'hello', 'hey', 'good morning', 'good afternoon', 'good evening'}:
            reply = 'Hello! How can I help with your project today?'
        elif command in {'thanks', 'thank you', 'thank you so much'}:
            reply = 'You are welcome!'
        else:
            name = str(project.get('name', '')).strip().casefold()
            q = message.strip().casefold().rstrip('?.!')
            if name and q in {'what is ' + name, 'tell me about ' + name, 'summarise the entire ' + name + ' project', 'summarize the entire ' + name + ' project'}:
                decision = {'intent': 'doc_question', 'question': message}
            else:
                decision = fast_route(message, thread.get('context'))
                # Category questions need the current workbook; document questions do not.
                if decision is None or decision['intent'] == 'budget_status':
                    decision = fast_route(message, thread.get('context'), [r['category'] for r in facts_once()['categories']])
            if new_purchase(message) or re.search(r'\b(?:want to|need to|record a|record the|record) (?:purchase|buy)\s+(?:of\s+)?\d+', message, re.I):
                decision = {'intent': 'record_purchase'}
            elif not thread['draft'] and re.match('\\s*(?:how (?:to|should we|can we)|suggest|recommend|propose)\\b', message, re.I) and (not re.search('\\b(?:purchase|payment|budget|cost|deadline|approval|save|record|delete)\\b', message, re.I)):
                decision = {'intent': 'project_advice', 'question': message}
            elif decision is None and thread['draft'] and (not re.match('\\s*(?:what|why|how|when|where|who|show|check|tell me)\\b', message, re.I)):
                decision = {'intent': 'record_purchase'}
            elif decision is None:
                mark_route('model_router')
                decision = route(message, history[:-1])
            intent = decision['intent']
            mark_route(intent)
            question = decision.get('question') or message
            if intent in {'budget_total', 'budget_status', 'budget_overrun'}:
                raw = decision.get('category')
                if raw:
                    canonical = match_category(raw, [r['category'] for r in facts_once()['categories']])
                    if not canonical:
                        raise ValueError('Unknown or ambiguous budget category in ' + project['name'] + ': ' + str(raw) + '. Available categories: ' + ', '.join((r['category'] for r in facts_once()['categories'])) + '. Please choose one of these categories.')
                    decision['category'] = canonical
            thread['context'] = {'intent': intent, 'category': decision.get('category')}
            if intent == 'record_purchase' or (thread['draft'] and intent == 'unclear'):
                if not authorized:
                    reply = 'Manager authentication is required to prepare a purchase.'
                else:
                    thread['pending'] = None
                    thread['draft'] = purchase_step(message, thread['draft'], [r['category'] for r in facts_once()['categories']])
                    try:
                        thread['pending'] = preview(path, thread['draft'], project, actor)
                        reply = 'Review the purchase preview and confirm only if correct.'
                    except (ValueError, PermissionError) as e:
                        reply = str(e)
                        if 'duplicate' in reply.lower():
                            thread.update(draft=None, pending=None)
                        if reply.startswith('Please provide:'):
                            labels = {'date': 'purchase date (YYYY-MM-DD)', 'category': 'budget category', 'description': 'item description', 'quantity': 'quantity', 'unit_cost': 'unit price', 'approval_ref': 'approval reference', 'supplier': 'supplier name', 'planned': 'was the purchase planned (yes or no)?', 'po_ref': 'purchase order reference', 'tx_id': 'transaction ID'}
                            reply = 'Please provide: ' + ', '.join((labels.get(k, k) for k in reply.split(': ', 1)[1].split(', ')))
                        elif reply == 'Specify whether planned: true or false':
                            reply = 'Was the purchase planned? Please answer yes or no.'
            elif intent == 'project_metadata':
                field = decision.get('field')
                if field not in {'name', 'project_id', 'currency', 'owners'}:
                    reply = 'Please specify which project detail you need.'
                else:
                    value = project.get(field)
                    if isinstance(value, list):
                        value = ', '.join((str(x) for x in value))
                    labels = {'name': 'Project name', 'project_id': 'Project ID', 'currency': 'Project currency', 'owners': 'Project owners'}
                    reply = labels[field] + ': ' + str(value) + '. Source: project.json (selected project metadata).' if value else 'That detail is not available in the selected project metadata.'
            elif intent == 'risk_advice':
                facts = facts_once()
                lines = ['Suggested actions (not approved policy):']
                for item in facts['categories']:
                    if item['forecast'] is None:
                        lines.append(f"- Obtain remaining cost estimates for {item['category']}. Source: {item['source']}.")
                    elif item['forecast'] > item['budget']:
                        excess = money(item['forecast'] - item['budget'], project['currency'])
                        lines.append(f"- Review {item['category']} commitments and remaining costs to address the forecast overrun of {excess}. Source: {item['source']}.")
                for task in facts['tasks']:
                    if task['risk'] == 'Overdue':
                        lines.append(f"- Ask {task['Owner']} to review overdue task {task['Task ID']} {task['Task']}. Source: Tasks row {task['_row']}.")
                reply = '\n'.join(lines)
            elif intent == 'project_advice':
                reply = advice(folder / 'docs', question)
            elif intent == 'doc_question':
                reply = answer(folder / 'docs', question)
                if re.search(r'\\b(?:summary|summari[sz]e|overview)\\b', question, re.I) and re.search(r'\\bproject\\b', question, re.I):
                    if re.search(r'\\b(?:entire|executive|short|brief|bullet)\\b', question, re.I):
                        facts = facts_once()
                        total = sum(r['budget'] for r in facts['categories'])
                        reply += "\\n\\nApproved project budget: " + money(total, project['currency']) + ". Source: Allocations worksheet."

            elif intent == 'next_tasks':
                facts = facts_once()
                active = sorted(facts['tasks'], key=lambda t: (not bool(t['Due date']), str(t['Due date'] or '')))
                mine = [t for t in active if str(t['Owner']).strip().casefold() == actor.strip().casefold()]
                selected = mine or active
                heading = 'Your assigned open tasks' if mine else 'No open tasks assigned to ' + actor + '. Project-wide open tasks'
                lines = [f"{t['Task ID']} {t['Task']}: {t['risk']}; due {t['Due date'] or 'not specified'}; owner {t['Owner']}. Source: Tasks row {t['_row']}." for t in selected[:5]]
                reply = heading + ' (as of ' + facts['as_of'] + '):\n\n' + '\n\n'.join(lines or ['No open tasks.'])
            elif intent in {'budget_total', 'budget_overrun'}:
                facts = facts_once()
                currency = project['currency']
                cats = facts['categories']
                category = decision.get('category')
                if intent == 'budget_total':
                    reply = budget_reply(cats, currency, facts['as_of'], total_only=True)
                else:
                    selected = [r for r in cats if not category or r['category'].casefold() == str(category).casefold()]
                    lines = []
                    for r in selected:
                        if r['forecast'] is None:
                            lines.append(f"{r['category']}: insufficient forecast data.")
                        else:
                            excess = max(0, r['forecast'] - r['budget'])
                            pct = f" ({excess / r['budget']:.1%})" if r['budget'] else ''
                            lines.append(f"{r['category']}: forecast overrun {currency} {excess:,.2f}{pct}. Source: {r['source']}.")
                    if not selected:
                        lines.append('Unknown category; please specify a workbook category.')
                    lines.append(overall_forecast(cats, currency))
                    reply = '\n\n'.join([lines[-1]] + lines[:-1] if not category else lines)
            elif intent in {'budget_status', 'task_deadlines', 'weekly_report'}:
                facts = facts_once()
                currency = project['currency']
                lines = []
                if intent != 'task_deadlines':
                    category = decision.get('category')
                    selected = [r for r in facts['categories'] if not category or str(category).casefold() == r['category'].casefold()]
                    if not selected:
                        lines.append('Unknown category; please specify a workbook category.')
                    if selected:
                        lines.append(budget_reply(selected, currency, facts['as_of']))
                if intent != 'budget_status':
                    matching = []
                    for t in facts['tasks']:
                        period = decision.get('period')
                        today = date.fromisoformat(facts['as_of'])
                        due = date.fromisoformat(str(t['Due date'])[:10]) if t['Due date'] else None
                        monday = today - timedelta(days=today.weekday())
                        include = t['risk'] == 'Overdue' if period == 'overdue' else t['risk'] == 'No due date' if period == 'no_due_date' else t['risk'] == 'Due soon' if period == 'due_soon' else bool(due and monday <= due <= monday + timedelta(days=6)) if period == 'this_week' else t['risk'] != 'Upcoming'
                        if period == 'overdue_and_due_soon':
                            include = t['risk'] in {'Overdue', 'Due soon'}
                        if include:
                            matching.append(t)
                    lines.append(task_reply(matching, period))
                reply = '\n\n'.join(lines or ['No matching open tasks.']) + '\n\n*As of ' + facts['as_of'] + '*'
            elif intent == 'smalltalk':
                reply = complete('Reply briefly and naturally. Do not claim project facts or actions.', message)
            elif intent == 'cancel':
                thread.update(draft=None, pending=None)
                reply = 'Purchase cancelled.'
            elif intent == 'confirm':
                reply = 'Use the confirmation button on the purchase preview.' if thread['pending'] else 'No purchase preview is ready yet.'
            else:
                reply = 'Could you clarify what you need about this project?'
    except Cancelled:
        raise
    except Exception as e:
        reply = 'Unable to complete the request: ' + str(e)
    check_cancel()
    history.append({'role': 'assistant', 'content': reply})
    return reply
