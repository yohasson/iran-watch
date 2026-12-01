"""Assemble data.json from small part files (parts/*.json).
The watch writes small parts so every GitHub write stays small; this job builds the full file.
Never fails the job on bad input: it skips with a notice and leaves data.json as is."""
import json, sys, os
src = sys.argv[1]; out = sys.argv[2]
def note(m): print('::warning::' + m); sys.exit(0)
try:
    core = json.load(open(os.path.join(src, 'core.json'), encoding='utf-8'))
    for k in ('predictions', 'events', 'history'):
        f = os.path.join(src, k + '.json')
        if os.path.exists(f):
            core[k] = json.load(open(f, encoding='utf-8'))
except Exception as e:
    note('part files unreadable – data.json left as is: %s' % e)
if not core.get('updated_utc') or 'major' not in core:
    note('core part incomplete – data.json left as is')
open(out, 'w', encoding='utf-8').write(json.dumps(core, ensure_ascii=False, separators=(',', ':')))
print('data.json assembled, %d bytes, updated %s' % (os.path.getsize(out), core['updated_utc']))
