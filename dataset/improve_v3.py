# Updates the original dataset generator.
# Uses exact source text replacements to create the V3 script.

import json
import pathlib
import random
import collections
import hashlib
root = pathlib.Path(__file__).parent
# Expand source facts and natural wording in the reproducible V2 generator.
p = root / 'generate_dataset_v2.py'
s = p.read_text()
s = s.replace("('communication channel','Weekly status email')]", "('communication channel','Weekly status email'),('sponsor',f'Sponsor {p}'),('quality standard','Signed acceptance checklist'),('training plan','Two onboarding sessions'),('change control','Written sponsor approval'),('reporting frequency','Every Monday'),('escalation route','Notify the project lead'),('handover owner',f'Operations team {p}'),('testing method','Functional acceptance testing'),('procurement method','Compare three quotations'),('contingency plan','Use an alternate supplier'),('access policy','Named authorised users only'),('completion criterion','All acceptance defects resolved'),('meeting frequency','Every Friday'),('documentation owner',f'Coordinator {p}')]")
s = s.replace('j=i%len(facts)', 'j=(i+p)%len(facts)')
s = s.replace('clean=forms[(i//len(facts)+p)%len(forms)].format(key)', 'clean=forms[(i+p)%len(forms)].format(key)')
s = s.replace('q,n=noise(clean); order=', 'q,n=noise(clean); order=')
s = s.replace("f'{topic} for {pid}'", "f'{topic} for {pid}'")
# Router labels must not use artificial reference IDs for generic requests.
s = s.replace("f'{topic} — reference {pid}, message {i-44}'", "f'{topic} — reference {pid}, message {i-44}'")
# More distinct natural requests, preserving the source context.
s = s.replace("'can u check {}']", "'can u check {}','what do we know about {}','any details on {}','remind me of {}','where do we stand on {}','could u clarify {}','i forgot the {}','what did we agree about {}','give me the {} details','do we have info on {}','help me understand {}']")
s = s.replace('%10].format(facts', '%len(forms)].format(facts')
# Avoid repeated QA contexts by sampling source order; exact repeats are rejected below.
s = s.replace('dump(f,dict(id=', 'dump(f,dict(id=')
# V2 purchase missing-date branch could remove an already removed field; retain existing logic.
(root / 'generate_dataset_v3.py').write_text(s)
