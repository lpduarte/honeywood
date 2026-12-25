#!/usr/bin/env python3
"""Lightweight data guard — run in CI on every push so a future edit can't
silently break the corpus. No deps; exits non-zero on any failure.

  python3 source/test_data.py
"""
from __future__ import annotations
import sys, json, re
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from build import load_merged, group_by_send_date
from render_email import email_day, subject_line, LAST_ID, SITE_URL
import money, paper

START = '2026-06-14'
errors = []
def check(cond, msg):
    if not cond: errors.append(msg)

recs = load_merged()
check(len(recs) > 300, f"suspiciously few records: {len(recs)}")

# Every record has the fields the email needs.
for r in recs:
    rid = r.get('id', '?')
    check((r.get('from') or '').strip(), f"{rid}: empty 'from'")
    check((r.get('to') or '').strip(), f"{rid}: empty 'to'")
    check((r.get('body') or '').strip(), f"{rid}: empty 'body'")

# "The End" hangs on the id of the book's final letter: it must be the last one sent,
# alone on its day, and it must be the only email that carries the words.
last = max(recs, key=lambda r: r['seq'])
check(last['id'] == LAST_ID, f"LAST_ID is {LAST_ID} but the final letter is {last['id']}")
check(last['send_date'] == max(r['send_date'] for r in recs), f"{LAST_ID} is not on the last send-day")
for d, letters in group_by_send_date(recs, future_only=False).items():
    has = '>The End</div>' in email_day(letters)
    check(has == (letters[-1]['id'] == LAST_ID), f"{d}: 'The End' {'present' if has else 'missing'}")

# Every send-day renders without raising, and nothing uncleaned is ever emailed.
images = set()   # everything the emails load from the archive's address
days = group_by_send_date(recs, future_only=False)
for d, letters in days.items():
    try:
        mail = email_day(letters, unsub_url='https://x.example/u?t=T'); subject_line(letters)
        # Gmail cuts a message at about 102 KB, which would hide the unsubscribe link.
        check(len(mail.encode()) < 90_000, f"{d}: email is {len(mail.encode()) // 1000} KB, too near Gmail's cut")
        images |= set(re.findall(re.escape(SITE_URL) + r'([\w.-]+\.png)', mail))
        for l in letters:
            if l.get('book_date'):
                money.rows(l['body'], int(l['book_date'][:4]))
    except Exception as e:
        errors.append(f"{d}: render/money failed: {e!r}")
    if d >= START:
        raw = [l['id'] for l in letters if not l.get('cleaned')]
        check(not raw, f"{d}: uncleaned letters would be emailed: {raw}")

# Every letter has a paper, every paper has its texture, and no sender is listed for nothing.
for r in recs:
    try: paper.folds(r)
    except KeyError: errors.append(f"{r['id']}: sender {r.get('from_key')!r} has no paper in paper.SENDERS")
for name in set(paper.SENDERS.values()) - set(paper.PAPERS): errors.append(f"paper.SENDERS: unknown paper {name!r}")
for key in set(paper.SENDERS) - {r.get('from_key') for r in recs}: errors.append(f"paper.SENDERS: no letter from {key!r}")
for name, p in paper.PAPERS.items():
    check((HERE.parent / 'assets' / f"paper_{p['texture']}.png").exists(), f"paper {name}: texture {p['texture']} missing from assets/")

for name in images: check((HERE.parent / 'assets' / name).exists(), f"emails load {name}, which is not in assets/")

# Title convention guard: the book never titles Grigblay 'Mr. Grigblay' in headers.
for r in recs:
    for f in ('from', 'to'):
        check((r.get(f) or '') != 'Mr. Grigblay', f"{r['id']}.{f}: forbidden honorific 'Mr. Grigblay'")

# Locked-in editorial fixes (regression guards).
cleaned = json.load(open(HERE.parent / 'data' / 'cleaned.json'))
def body(i): return cleaned.get(i, {}).get('body', '')
check('Marlford' in body('L029-0') and 'Marlord' not in body('L029-0'), "L029-0: Marlford regression")
check('infinitum (sic)' in body('L162-1') and 'ad infinitum' not in body('L162-1'), "L162-1: (sic) malapropism regression")
check('½ in. joints' in body('L077-2'), "L077-2: '½ in.' regression")
check('½ in.' in body('L079-0'), "L079-0: '½ in.' regression")

# 'In today's money' must also scan the editor's commentary (L026-2 cites £25 in its note).
def comm(i): return cleaned.get(i, {}).get('commentary', '')
check(any(lbl == '£25' for lbl, _ in money.rows(body('L026-2') + '\n' + comm('L026-2'), 1924)),
      "L026-2: editor-note £25 missing from money rows (commentary not scanned)")

if errors:
    print(f"FAIL ({len(errors)}):")
    for e in errors: print('  -', e)
    sys.exit(1)
print(f"OK: {len(recs)} records, {len(days)} send-days validated.")
