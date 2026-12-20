"""i18n table parser: the English of the enriched dungeons (tools/dungeon_lore.py and the tools/rich_*.py profiles) for tools/i18n.py."""
import importlib.util
import sys


def extract(root):
    sys.path.insert(0, str(root / 'tools'))
    spec = importlib.util.spec_from_file_location('dungeon_lore', root / 'tools/dungeon_lore.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return {k: en for k, (en, pt) in m.all_keys().items()}
