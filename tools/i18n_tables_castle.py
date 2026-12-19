"""i18n table parser: the English of Countess Maren's castle (tools/castle_lore.py) for tools/i18n.py."""
import importlib.util


def extract(root):
    spec = importlib.util.spec_from_file_location('castle_lore', root / 'tools/castle_lore.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return {k: en for k, (en, pt) in m.keys().items()}
