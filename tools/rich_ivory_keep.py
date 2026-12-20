"""The Ivory Keep (ivory_keep): a keep of the Pale Dynasty, a house of the living kept safe and unseen (Baba Rada's rent, docs/LORE.md section 5).

The notices and books are the table `ivory_keep` of tools/lore_phase5.py. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lore_phase5 import T, parse  # noqa: E402
from story_lore import build  # noqa: E402

SID = 'ivory_keep'
_notes, _books, _story = T[SID]
LORE, STORY = build(SID, parse(_notes), _books, **_story)
