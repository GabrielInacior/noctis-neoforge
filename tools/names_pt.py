"""Brazilian Portuguese names of the Noctis bosses and bloodline weapons. One place, so the guide, the items and the dialogue agree.

    import names_pt; text_pt = names_pt.apply(text_pt)      # only ever call it on Portuguese text
"""
import re

NAMES = [  # longest first where one name contains another
    ('Nyx, Shepherd of the Void', 'Nyx, Pastora do Vazio'),
    ('Jarl Bjarnulf, Elder of Bjornheim', 'Jarl Bjarnulf, Ancião de Bjornheim'),
    ('Vharn, the Cinder Tyrant', 'Vharn, o Tirano das Cinzas'),
    ('Hrodulf, Alpha of Frostfang', 'Hrodulf, Alfa de Frostfang'),
    ('Hrodulf the Alpha', 'Hrodulf, o Alfa'),
    ('Fenrath the Feral', 'Fenrath, o Feroz'),
    ('Countess Maren, Elder of Vesper', 'Condessa Maren, Anciã de Vesper'),
    ('Countess Maren', 'Condessa Maren'),
    ('Grandmaster Aldric', 'Grão-Mestre Aldric'),
    ('Witchfinder Kael', 'Kael, o Caça-Bruxas'),
    ('The Gorged One', 'O Saciado'),
    ("Hunter's Last Stand", 'Último Bastião do Caçador'),
    ('Skullsplitter Greataxe', 'Machado Racha-Crânios'),
    ('Warden Sabre', 'Sabre do Guardião'),
    ('Hexblood Athame', 'Atame de Sangue Maldito'),
    ('Crescent Fang', 'Presa Crescente'),
    ('Sanguine Edge', 'Gume Sanguíneo'),
    ('Glyphblade', 'Lâmina Glífica'),
    ('Gorecleaver', 'Cutelo Sangrento'),
    ('Solstice', 'Solstício'),
    ('Barrowbrand', 'Lâmina Tumular'),
    ('Rimebrand', 'Lâmina de Geada'),
    ('Nightkiss', 'Beijo Noturno'),
    ('Gravehook', 'Gancho Sepulcral'),
    ('Briarheart', 'Coração de Sarça'),
    ('Sigil Tome', 'Tomo de Sigilos'),
    ('Ripper Cleaver', 'Cutelo Estripador'),
    ('Grave Greatsword', 'Montante Sepulcral'),
    ('Silver Flintlock', 'Pederneira de Prata'),
    ('Hemomancer Staff', 'Cajado do Hemomante'),
    ('Moonhowl Glaive', 'Alabarda do Uivo Lunar'),
    ('Twin Kukris', 'Kukris Gêmeas'),
    ('Carrion Sickle', 'Foice de Carniça'),
    ('Thornroot Staff', 'Cajado de Raiz-Espinho'),
    ('Crimson Scythe', 'Foice Carmesim'),
]
FEMININE = ('Lâmina Glífica', 'Lâmina Tumular', 'Lâmina de Geada', 'Presa Crescente', 'Alabarda do Uivo Lunar', 'Foice de Carniça', 'Foice Carmesim')
_PATTERNS = [(re.compile(r'(?<![\w|/_:.])' + re.escape(en) + r'(?![\w|])'), pt) for en, pt in NAMES]


def apply(text):
    for rx, pt in _PATTERNS:
        text = rx.sub(pt, text)
    for name in FEMININE:  # tier suffixes agree with the noun
        for masc, fem in (('(Iniciado)', '(Iniciada)'), ('(Exaltado)', '(Exaltada)'), ('(Eterno)', '(Eterna)')):
            text = text.replace(f'{name} {masc}', f'{name} {fem}')
    return text
