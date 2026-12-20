"""The Lilin Spire (lilin_spire): a tower of the Court of Thorns, where callers wait to be read.

The notices and books are the table `lilin_spire` of tools/lore_phase5.py. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lore_phase5 import T, parse  # noqa: E402
from story_lore import build  # noqa: E402

SID = 'lilin_spire'
_notes, _books, _story = T[SID]
LORE, STORY = build(SID, parse(_notes), _books, **_story)
