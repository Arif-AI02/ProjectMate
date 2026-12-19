# Creates the improved synthetic training dataset.
# Writes project questions, purchase examples and conversations.

import json,random,pathlib
from collections import Counter
ROOT=pathlib.Path(__file__).parent
r=random.Random(3407)
domains=['office move','clinic','warehouse','solar installation','library','network upgrade','retail','research lab','website','school','laptop rollout','water system','food delivery','training centre']
forms=['What is the {}?','Tell me about the {}','Could you identify the {}?','I need to know the {}','Where is the information about the {}?','Can you explain the {}?','pls tell me {}','what we have for {}','need info on {}','can u check {}','what do we know about {}','any details on {}','remind me of {}','where do we stand on {}','could u clarify {}','i forgot the {}','what did we agree about {}','give me the {} details','do we have info on {}','help me understand {}']
intents=[('doc_question','approval threshold'),('budget_status','budget position'),('task_deadlines','tasks due this week'),('record_purchase','record a purchase'),('weekly_report','weekly report'),('confirm','confirm the pending preview'),('cancel','cancel the pending request'),('smalltalk','hello'),('unclear','when'),('out_of_scope','tell me a space joke')]
# Create a message with a role and content.
def msg(role,content):return dict(role=role,content=content)
# Add variations to example questions.
def noise(q):
 level=r.choice(['clean','clean','light','medium','heavy']); orig=q
 if level!='clean':
  for a,b in [('What is','wat is'),('Could you','can u'),('Please','pls'),('budget','budgt'),('purchase','purchse'),('approval','aproval'),('project','projct'),('information','info'),('about','abt'),('which','wich'),('quantity','qty')]:
   if r.random()<.65:q=q.replace(a,b)
  if level in ['medium','heavy']:q=q.rstrip('?.')
  if level=='heavy':q=q.replace('the ','').replace('Can you','can u')
 return q,level if q!=orig else 'clean'
# Write one example as a JSON line.
def dump(f,rec):f.write(json.dumps(rec,ensure_ascii=False)+'\n')
for split,start,end in [('train',0,800),('validation',800,900),('test',900,1000)]:
 for folder in ['data','conversations']:(ROOT/folder).mkdir(exist_ok=True)
 with (ROOT/'data'/f'{split}.jsonl').open('w') as f,(ROOT/'conversations'/f'{split}.jsonl').open('w') as c:
  for p in range(start,end):
   pid=f'V2-{p:04}'; domain=domains[p%14]; cur=['BDT','RM','USD','SGD'][p%4]; cap=r.randrange(50,500)*1000; threshold=r.randrange(5,40)*1000; target=r.randrange(20,400); spent=cap*60//100; committed=cap*20//100; remaining=cap*r.choice([10,20,30])//100; forecast=spent+committed+remaining
   facts=[('approved budget',f'{cur} {cap}'),('approval threshold',f'{cur} {threshold}'),('acceptance target',f'{target} units'),('project lead',f'Manager {p}'),('retention period',f'{r.randrange(15,120)} days'),('objective',f'Deliver the {domain} within approved scope'),('scope',f'{domain} implementation and acceptance testing'),('stakeholder',f'Operations team {p}'),('milestone',f'Acceptance review on 2027-03-{p%28+1:02}'),('risk','Supplier delay'),('dependency','Approval before ordering'),('deliverable',f'{domain} acceptance report'),('meeting decision','Review open commitments weekly'),('responsibility','Finance checks purchase approvals'),('policy','Keep an audit trail for all changes'),('vision',f'Reliable and accessible {domain} services'),('mission',f'Provide dependable {domain} delivery'),('communication channel','Weekly status email'),('sponsor',f'Sponsor {p}'),('quality standard','Signed acceptance checklist'),('training plan','Two onboarding sessions'),('change control','Written sponsor approval'),('reporting frequency','Every Monday'),('escalation route','Notify the project lead'),('handover owner',f'Operations team {p}'),('testing method','Functional acceptance testing'),('procurement method','Compare three quotations'),('contingency plan','Use an alternate supplier'),('access policy','Named authorised users only'),('completion criterion','All acceptance defects resolved'),('meeting frequency','Every Friday'),('documentation owner',f'Coordinator {p}')]
   sources='\n'.join(f'[S{j+1}] {k}: {v}.' for j,(k,v) in enumerate(facts))
   for i in range(100):
    if i<45:
     task='doc_qa'; j=(i+p)%len(facts); key,val=facts[j]; missing=i%5==4
     if missing:key=['office address','personal phone number','confirmed profit','bank account','insurance provider','tax number','supplier contact','future revenue','owner birthday'][i//5]
     clean=forms[(i+p)%len(forms)].format(key); q,n=noise(clean); order=list(range(len(facts)));r.shuffle(order); chosen=order[:5];
     if not missing and j not in chosen:chosen[-1]=j
     context='\n'.join(f'[S{k+1}] {pid} {facts[x][0]}: {facts[x][1]}.' for k,x in enumerate(chosen)); user=f'Sources:\n{context}\nQuestion: {q}'; a="I can't find that in the project documents." if missing else f'{val} [S{chosen.index(j)+1}]'; system='Answer only from numbered sources. Cite each fact using [S1] style marks. If unavailable, say: I can\'t find that in the project documents.'
    elif i<70:
     task='router'; intent,topic=intents[(i-45)%10]; cat=None; period='this_week' if intent in ['task_deadlines','weekly_report'] else None
     if intent=='budget_status':cat=['Equipment','Marketing','Operations'][p%3];topic=f'{cat} budget position'
     clean=(f'{topic} for {pid}' if intent not in ['smalltalk','unclear','out_of_scope','confirm','cancel'] else f'{topic} — reference {pid}, message {i-44}'); q,n=noise(clean);user=q;system='Return JSON with intent, category, period and question. Rewrite the message as a clean standalone question.';a=json.dumps(dict(intent=intent,category=cat,period=period,question=clean))
    elif i<90:
     task='purchase'; qty=r.randrange(1,12); unit=r.randrange(1,100)*100; status=r.choice(['Paid','Open']); desc=r.choice(['cables','chairs','tool kits','software licences']); date=f'2026-{r.randrange(1,13):02}-{r.randrange(1,29):02}'; tx=f'{pid}-TX{i}'; po=f'{pid}-PO{i}'; approval=f'APR{i}'; planned=r.choice([True,False]); d=dict(status=status,date=date,category='Equipment',description=desc,quantity=qty,unit_cost=unit,total_cost=None,approval_ref=approval,supplier=f'Supplier {p}',po_ref=po,tx_id=tx,planned=planned); parts=[f'{status} purchase {tx}',f'on {date}',f'Equipment: {qty} {desc} at {cur} {unit} each',f'approval {approval}',f'supplier Supplier {p}',f'order {po}',f'planned {str(planned).lower()}'];
     if i%4==0:parts.pop(3);d['approval_ref']=None
     if i%5==0:parts.remove(f'on {date}');d['date']=None
     clean=', '.join(parts);user,n=noise(clean);system='Extract the 12 purchase fields as JSON. Use null for missing fields. Do not calculate totals.';a=json.dumps(d)
    else:
     task='summary'; n='clean'; s=spent+i*10; fc=s+committed+remaining; clean=user=json.dumps(dict(project_id=pid,currency=cur,budget=cap,spent=s,committed=committed,remaining=remaining,forecast=fc,variance=cap-fc));system='Summarise supplied facts without calculating or inventing numbers.';a=f'Forecast: {cur} {fc}; approved budget: {cur} {cap}; remaining headroom: {cur} {cap-fc}.'
    dump(f,dict(id=f'{pid}-{i}',project_id=pid,task=task,noise=n,clean_request=clean,messages=[msg('system',system),msg('user',user),msg('assistant',a)]))
   for i in range(10):
    turns=[]; context=f'Project {pid}.\n{sources}\nPython facts: spent {cur} {spent}; commitments {cur} {committed}; remaining {cur} {remaining}; forecast {cur} {forecast}; variance {cur} {cap-forecast}. '
    if i in [3,4,5]:
     turns=[('i bought cables','How many cables did you buy?'),('2','What was the unit price?'),('500 each','Was this paid or is it an open order?'),('paid','What was the purchase date?'),('actually 3 cables','Updated the draft quantity to 3. What was the purchase date?'),('2026-12-10','Please provide supplier and approval reference.'),('cancel it','Draft cancelled. No workbook changes were made.')]
     if i==4:turns=turns[:4]+[('cancel','Draft cancelled. No workbook changes were made.')]
     if i==5:turns=turns[:2]+[('not sure','Please check the unit price before continuing.')]
    elif i in [1,2,6]:
     turns=[('wat is budgt',f'{cur} {cap} [S1]'),('how much spent',f'{cur} {spent}.'),('and forecast?',f'{cur} {forecast}.'),('is it enough?',f'Forecast headroom is {cur} {cap-forecast}.'),('who checks purchases?', 'Finance checks purchase approvals [S14].'),('what about office address?',"I can't find that in the project documents.")][:i+2]
    else:
     j=(p+i)%len(facts); turns=[(forms[(p+i)%len(forms)].format(facts[j][0]),f'{facts[j][1]} [S{j+1}]'),('can u repeat that',f'{facts[j][1]} [S{j+1}]')];
     for k in range(min(i,8)):
      x=(j+k+1)%len(facts);turns.append((forms[(p+k)%len(forms)].format(facts[x][0]),f'{facts[x][1]} [S{x+1}]'))
    messages=[msg('system','Use conversation history and supplied sources or Python facts. Never write purchases yourself. Ask for missing information; distinguish facts from suggestions.')]
    for k,(q,a) in enumerate(turns):messages.extend([msg('user',(context+f'Conversation scenario {i+1}.\n' if k==0 else '')+noise(q)[0]),msg('assistant',a)])
    dump(c,dict(id=f'{pid}-C{i}',project_id=pid,task='conversation',messages=messages))
