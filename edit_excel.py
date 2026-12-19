# Extracts purchase details from user messages.
# Uses Qwen to fill the fields needed for Excel records.

import json
from ask_pdf import complete
FIELDS = ('status', 'date', 'category', 'description', 'quantity', 'unit_cost', 'total_cost', 'approval_ref', 'supplier', 'po_ref', 'tx_id', 'planned')
PROMPT = 'Extract the 12 purchase fields as JSON. Use null for missing fields. Do not calculate totals.'


def extract_purchase(message, previous=None):
    # Ask Qwen for purchase fields and keep existing details.
    text = message
    if previous:
        text = 'Existing draft: ' + json.dumps(previous) + '\nLatest correction or detail: ' + message
    data = json.loads(complete(PROMPT, text, True))
    if not isinstance(data, dict):
        raise ValueError('Invalid purchase extraction')
    result = {}
    for field in FIELDS:
        if field == 'total_cost':
            continue  # Python calculates the total later.
        value = data.get(field)
        if value is None:
            value = (previous or {}).get(field)
        result[field] = value
    return result
