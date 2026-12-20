"""The written book as an item stack, with a title and a byline that follow the language of the reader (phase 7b).

`written_book_content.title` and `.author` are plain strings in the game: they cannot be translated, so a lifted book used to show an English name in a Portuguese client. This module
writes the item the other way round:

  * `minecraft:custom_name` is a translatable component (`<prefix>vol.<id>.title`): the item name, which wins over the title of the content (ItemStack.getCustomName);
  * `minecraft:lore` holds one translatable line, the byline (`<prefix>vol.<id>.by`, "By Captain Rurik" / "Por Capitao Rurik");
  * `written_book_content.author` is empty, so the game adds no English "by ..." line; `title.raw` keeps the English title as a fallback that is never shown while the name is set;
  * the pages are `{"translate": key}` components, as before.

Keys: a page `<prefix>vol.<id>.<n>` (a volume) or `<prefix>book.<id>.<n>` (a book of the profile) has its name keys at `<prefix>vol.<id>.title` / `.by` (or `book`).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nbtlib import Byte, Compound, Int, List, String  # noqa: E402

PAGE_KEY = re.compile(r'^(?P<head>.+\.(?:vol|book)\.(?P<id>[^.]+))\.(?P<n>\d+)$')


def name_keys(page_key):
    """(title key, byline key) of the book a page key belongs to."""
    m = PAGE_KEY.match(page_key)
    assert m, page_key
    return m.group('head') + '.title', m.group('head') + '.by'


def stack(title_en, page_keys, generation=0, count=1):
    """The item compound of a written book: {id, count, components}."""
    tk, bk = name_keys(page_keys[0])
    pages = List[Compound]([Compound(raw=Compound(translate=String(k))) for k in page_keys])
    comp = {
        'minecraft:written_book_content': Compound(title=Compound(raw=String(title_en)), author=String(''), generation=Int(generation), pages=pages),
        'minecraft:custom_name': Compound(translate=String(tk), italic=Byte(0)),
        'minecraft:lore': List[Compound]([Compound(translate=String(bk), italic=Byte(0), color=String('gray'))]),
    }
    return Compound(id=String('minecraft:written_book'), count=Int(count), components=Compound(**comp))
