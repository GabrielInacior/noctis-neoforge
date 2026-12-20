"""The Bloodmaw Camp (bloodmaw_camp): a war camp of the Ashen Pack's Bloodmaw line.

The notices and books are the table `bloodmaw_camp` of tools/lore_phase5.py. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lore_phase5 import T, parse  # noqa: E402
from story_lore import build  # noqa: E402

SID = 'bloodmaw_camp'
_notes, _books, _story = T[SID]
LORE, STORY = build(SID, parse(_notes), _books, **_story)
