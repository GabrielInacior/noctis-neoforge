"""The Frostfang Longhouse (frost_longhouse): Hrodulf's public hall (docs/LORE.md section 5); the den below keeps the pack's private record.

The notices and books are the table `frost_longhouse` of tools/lore_phase5.py. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lore_phase5 import T, parse  # noqa: E402
from story_lore import build  # noqa: E402

SID = 'frost_longhouse'
_notes, _books, _story = T[SID]
LORE, STORY = build(SID, parse(_notes), _books, **_story)
