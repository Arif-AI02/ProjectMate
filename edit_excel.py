import json
from ask_pdf import complete
FIELDS=('status','date','category','description','quantity','unit_cost','total_cost','approval_ref','supplier','po_ref','tx_id','planned')
PROMPT='Extract the 12 purchase fields as JSON. Use null for missing fields. Do not calculate totals.'
def extract_purchase(message,previous=None):
    text=message if not previous else 'Existing draft: '+json.dumps(previous)+'\nLatest correction or detail: '+message
    data=json.loads(complete(PROMPT,text,True))
    if not isinstance(data,dict): raise ValueError('Invalid purchase extraction')
    return {k:data.get(k) if data.get(k) is not None else (previous or {}).get(k) for k in FIELDS if k!='total_cost'}
