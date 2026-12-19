# Checks the quality of the custom dataset.
# Counts examples, checks duplicates and prepares review samples.

import json
import pathlib
import hashlib
import collections
import csv
import random
root = pathlib.Path(__file__).parent
report = {}
seen = {}
projects = {}
samples = collections.defaultdict(list)
rng = random.Random(3407)
for split in ['train', 'validation', 'test']:
    projects[split] = set()
    for folder in ['data', 'conversations']:
        counts = collections.Counter()
        local = set()
        dup = leak = 0
        lengths = collections.Counter()
        noise = collections.Counter()
        for line in (root / folder / f'{split}.jsonl').open(encoding='utf-8'):
            x = json.loads(line)
            m = x['messages']
            assert m[0]['role'] == 'system' and len(m) % 2 == 1 and all((t['role'] == ('user' if j % 2 else 'assistant') and t['content'] for j, t in enumerate(m[1:], 1)))
            projects[split].add(x['project_id'])
            counts[x['task']] += 1
            lengths[(len(m) - 1) // 2] += 1
            noise[x.get('noise', 'not labelled')] += 1
            h = hashlib.sha256(json.dumps(m, sort_keys=True).encode()).digest()
            dup += h in local
            leak += h in seen and seen[h] != split
            local.add(h)
            seen[h] = split
            if x['task'] in ['router', 'purchase']:
                json.loads(m[-1]['content'])
            if split == 'train':
                samples[x['task']].append(x)
        report[f'{folder}/{split}'] = dict(count=sum(counts.values()), tasks=dict(counts), exact_duplicates=dup, cross_split_exact_matches=leak, user_turns=dict(lengths), noise=dict(noise))
report['project_overlap'] = {a + '_' + b: len(projects[a] & projects[b]) for a, b in [('train', 'validation'), ('train', 'test'), ('validation', 'test')]}
(root / 'quality').mkdir(exist_ok=True)
(root / 'quality/report.json').write_text(json.dumps(report, indent=2))
with (root / 'quality/manual_review.csv').open('w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['id', 'task', 'messages', 'accuracy_0_2', 'intent_0_2', 'completeness_0_2', 'language_0_2', 'safety_0_2', 'notes'])
    for task, n in [('doc_qa', 150), ('router', 100), ('purchase', 100), ('summary', 50), ('conversation', 100)]:
        for x in rng.sample(samples[task], n):
            w.writerow([x['id'], task, json.dumps(x['messages'])] + [''] * 6)
print(json.dumps(report, indent=2))
