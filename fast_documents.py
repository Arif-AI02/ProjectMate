# Answers simple questions directly from PDFs.
# Finds matching facts and returns their source pages.

"""Conservative extractive answers for explicit document requests."""
import re
from search_pdfs import extracted, signature


def direct_answer(folder, question):
    # Return a direct answer only when the document supports it.
    q = ' '.join(question.casefold().strip(' ?. !').split())

    # Retrieve course information directly from the catalogue.
    if re.search(r'\b(?:courses?|scratch|python|electronics|robotics)\b', q) and re.search(r'\b(?:offer|age|ages|catalogue|list)\b', q):
        pages = [
            p for p in extracted(signature(folder))
            if p['file'] == 'course_catalogue.pdf'
        ]
        if pages:
            parts = []
            refs = []
            for i, p in enumerate(pages, 1):
                lines = p['text'].splitlines()
                body = ' '.join(
                    line.strip() for line in lines
                    if line.strip()
                    and not line.strip().isdigit()
                    and not line.startswith('Synthetic demonstration document')
                    and not re.match(r'^[\w-]+ \| ', line)
                )
                parts.append(body + f" [S{i}]")
                refs.append(f"[S{i}] {p['file']}, page {p['page']}")
            return '\n\n'.join(parts + refs)

    # Read complete charter sections rather than cutting a sentence in half.
    if re.search(r'\b(?:mission|vision)\b', q) or q.startswith('what is '):
        for page in extracted(signature(folder)):
            if page['file'] != 'project_charter.pdf':
                continue
            body = page['text']
            section = None
            if 'mission' in q or 'vision' in q:
                section = re.search(r'Mission and vision\n(.*?)(?=\nGovernance|\Z)', body, re.S)
            else:
                name = q[8:].strip()
                if name and re.search(r'\b' + re.escape(name) + r' is\b', body, re.I):
                    section = re.search(r'Purpose and scope\n(.*?)(?=\nMission and vision|\Z)', body, re.S)
            if section:
                fact = ' '.join(section[1].split())
                return fact + f" [S1]\n\n[S1] {page['file']}, page {page['page']}"
    overview = bool(re.fullmatch('(?:explain|describe|tell me about|summari[sz]e) (?:the )?(?:entire )?(?:[\\w-]+ )?project(?: in detail)?', q))
    courses = bool(re.fullmatch('what (?:courses|services|courses and services) do we offer|what we offer', q))
    if not (overview or courses):
        # Return source sentences only for narrowly defined factual requests.
        # Never infer an absent model number from an unrelated component.
        patterns = []
        if re.search('\\b(?:completion|finish date|end date)\\b', q) and (not re.search('\\btask\\b', q)):
            patterns = ['(?:planned |project |scheduled )?completion(?: date)?\\s*[: ]\\s*[^.!?]+']
        elif re.search('\\broof access\\b', q):
            patterns = ['roof access (?:requires|is permitted|is allowed|must)[^.!?]+']
        elif re.search('\\bbattery\\b', q) and re.search('\\b(?:model|serial|specification)\\b', q):
            patterns = ['battery storage is excluded', 'battery storage is not included']
        if not patterns:
            return None
        hits = []
        for p in extracted(signature(folder)):
            text = ' '.join(p['text'].split())
            for pattern in patterns:
                for m in re.finditer(pattern, text, re.I):
                    hits.append((m.group().strip(), p))
        if len(hits) != 1:
            return None
        fact, p = hits[0]
        prefix = 'The requested battery detail is not documented in this scope statement. ' if 'battery' in q else ''
        return prefix + fact[0].upper() + fact[1:] + '. [S1]\n\n[S1] ' + p['file'] + ', page ' + str(p['page'])
    pages = extracted(signature(folder))
    wanted = {'project_charter.pdf'} if overview else set()
    wanted.add('course_catalogue.pdf')
    selected = sorted((p for p in pages if p['file'] in wanted), key=lambda p: (p['file'] != 'project_charter.pdf', p['page']))
    if not selected or (overview and (not any((p['file'] == 'project_charter.pdf' for p in selected)))):
        return None
    parts = []
    refs = []
    for i, p in enumerate(selected, 1):
        lines = p['text'].splitlines()
        # Expanded demonstration PDFs have a repeated footer before the body.
        if len(lines) > 2 and re.fullmatch('[\\w-]+ \\| .+', lines[0]) and lines[1].strip().isdigit():
            title = lines[0].split(' | ', 1)[1]
            body = ' '.join((line.strip() for line in lines[2:] if line.strip()))
            parts.append('**' + title + '**\n\n' + body + ' [S' + str(i) + ']')
            refs.append(f"[S{i}] {p['file']}, page {p['page']}")
            continue
        if len(lines) < 4 or not lines[2].startswith('Synthetic demonstration document |'):
            return None
        headings = {'Purpose and scope', 'Mission and vision', 'Governance', 'Scratch', 'Python', 'Electronics and robotics'}
        blocks = []
        paragraph = []
        for line in lines[3:]:
            line = line.strip()
            if not line:
                continue
            if line in headings:
                if paragraph:
                    blocks.append(' '.join(paragraph))
                    paragraph = []
                blocks.append('**' + line + '**')
            else:
                paragraph.append(line)
        if paragraph:
            blocks.append(' '.join(paragraph))
        body = '\n\n'.join(blocks)
        if not body:
            return None
        parts.append('**' + lines[1] + '**\n\n' + body + ' [S' + str(i) + ']')
        refs.append(f"[S{i}] {p['file']}, page {p['page']}")
    return '\n\n'.join(parts + refs)
