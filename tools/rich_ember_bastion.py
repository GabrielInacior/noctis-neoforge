"""The Ember Bastion (ember_bastion): a keep of the Cinder Pact, where Steinar's Host keeps accounts it never closes.

The notices and books are the table `ember_bastion` of tools/lore_phase5.py. Hung by tools/story_pass.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lore_phase5 import T, parse  # noqa: E402
from story_lore import build  # noqa: E402

SID = 'ember_bastion'
_notes, _books, _story = T[SID]
LORE, STORY = build(SID, parse(_notes), _books, **_story)
