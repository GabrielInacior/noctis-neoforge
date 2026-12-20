"""The Ashen Warren (ashen_warren): Dagan the Lean's seat of the Ashen Pack (docs/LORE.md section 5).

The notices and books are the table `ashen_warren` of tools/lore_phase5.py. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lore_phase5 import T, parse  # noqa: E402
from story_lore import build  # noqa: E402

SID = 'ashen_warren'
_notes, _books, _story = T[SID]
LORE, STORY = build(SID, parse(_notes), _books, **_story)
