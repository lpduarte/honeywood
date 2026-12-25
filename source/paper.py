"""Which paper each letter is written on: the one place that decides it, for every renderer.

The book gives two of these. Creswell's note to L091-0 mentions "the carbon file copy" of a
letter of Spinlove's: the file is Spinlove's own office file, so what his office SENT is
there as thin copies, never folded into an envelope, and what it RECEIVED is there as
originals, creased. The book also marks its telegrams. The rest is our reading of the characters.

This module holds the decision only (who, colour, size, folds). How a paper is drawn belongs
to the renderers, which can do different things: build_site.py (CSS) and render_email.py
(plain images), each with its own set of textures from gen_paper.py.
"""

# colour: (light, dark theme; the email has only the light) · width: (archive, email) in px, None = the full column
# texture: a tile from gen_paper.py · strength: how strongly it shows in the archive, 0-1
PAPERS = {
    'copy':     {'colour': ('#f8f7f1', '#282724'), 'texture': 'wavy',  'strength': 1.0,  'width': None},
    'brash':    {'colour': ('#f9eed6', '#30291c'), 'texture': 'laid',  'strength': 0.96, 'width': None},
    'note':     {'colour': ('#f8ebe4', '#302623'), 'texture': 'laid',  'strength': 0.67, 'width': (540, 480)},
    'grigblay': {'colour': ('#f2eee2', '#2b2923'), 'texture': 'wove',  'strength': 0.83, 'width': None},
    'trade':    {'colour': ('#f6f3eb', '#292724'), 'texture': 'wove',  'strength': 0.67, 'width': None},
    'official': {'colour': ('#eaeeea', '#252928'), 'texture': 'laid',  'strength': 0.75, 'width': None},
    'rough':    {'colour': ('#f0e4c9', '#322a1c'), 'texture': 'rough', 'strength': 1.0,  'width': (600, 520)},
    'telegram': {'colour': ('#f2dcb3', '#392d1c'), 'texture': 'rough', 'strength': 0.83, 'width': (540, 480)},
}

# Keyed by from_key, the stable identity: the visible names vary ("Sir Leslie Brash", "Brash").
SENDERS = {
    'SPINLOVE': 'copy', 'PINTLE': 'copy',                       # Spinlove's office
    'BRASH': 'brash',
    'LADY BRASH': 'note', 'PHYLLIS BRASH': 'note',              # the ladies of the house
    'GRIGBLAY': 'grigblay',
    'POTCH': 'official', 'CLERK': 'official', 'DISTRICT SURVEYOR': 'official',
    'BLOGGS': 'rough', 'GEORGE BRANBLE, COWKEEPER,': 'rough',   # sic: the key as extracted
    # suppliers, surveyors, lawyers, and Spinlove's friends
    'HOOCHKOFT': 'trade', 'REAKER & SMITH': 'trade', 'NIBNOSE & RASPER': 'trade',
    'WREEK & CO': 'trade', 'DOMO IDEALO LTD': 'trade', 'TINGE': 'trade', 'BEDDY & TINGE': 'trade',
    'RUSS & CO': 'trade', 'SPOONBILL & WELLSTAFT': 'trade', 'CHAWLEGGER': 'trade',
    'DALBET': 'trade', 'WYCHETE': 'trade', 'BULLJOHN': 'trade',
}

SHORT = 300   # characters: below this a letter is folded once, not twice


def of(rec):
    """The name of the paper a letter is on. An unknown sender raises (test_data.py guards it)."""
    return 'telegram' if rec.get('kind') == 'telegram' else SENDERS[rec['from_key']]


def folds(rec):
    """'' (never folded) · 'half' · 'thirds' · 'quarters' (once each way)."""
    p = of(rec)
    if p in ('copy', 'telegram'): return ''
    if p == 'rough': return 'quarters'
    return 'half' if p == 'note' or len(rec['body']) < SHORT else 'thirds'
