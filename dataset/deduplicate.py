# Removes repeated training examples.
# Checks message content and saves unique records.

import json
import pathlib
import collections
import hashlib
root = pathlib.Path(__file__).parent
removed = {}
for split in ('train', 'validation', 'test'):
    p = root / 'data' / f'{split}.jsonl'
    seen = set()
    out = []
    counts = collections.Counter()
    for line in p.open():
        x = json.loads(line)
        key = json.dumps(x['messages'], sort_keys=True)
        if key in seen:
            counts[x['task']] += 1
            continue
        seen.add(key)
        out.append(line)
    p.write_text(''.join(out))
    removed[split] = dict(counts)
(root / 'quality' / 'removed_duplicates.json').write_text(json.dumps(removed, indent=2))
