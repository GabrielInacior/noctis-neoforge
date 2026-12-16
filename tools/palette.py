"""Canonical bloodline colours. Every generator that paints for a bloodline imports this.

dominant: the colour that names the bloodline (glass, banners, lights, trims, fog accents)
second:   the material colour that carries it (stone, cloth, metal)
accent:   small highlights (gold, bone, silver...)
light:    colour of the light it casts (lanterns, glass glow, emissive maps)
"""
LINES = {
    # vampires
    'vesper':     dict(name='House Vesper',      dominant='#c0182f', second='#1a0d12', accent='#e3b04b', light='#ff3048'),
    'strigoi':    dict(name='Strigoi Brood',     dominant='#6f9a3a', second='#2a2b26', accent='#d8cfb0', light='#9cff5a'),
    'lilin':      dict(name='Lilin Coven',       dominant='#8a3ff0', second='#1e1430', accent='#c9d2e6', light='#b76bff'),
    'draugr':     dict(name='Draugr Host',       dominant='#a8321e', second='#1f1d22', accent='#8a8f99', light='#ff6a2a'),
    # werewolves
    'frost':      dict(name='Frostfang',         dominant='#5fc6ff', second='#2c3d55', accent='#eef6ff', light='#7fe0ff'),
    'moonhowl':   dict(name='Moonhowl Pack',     dominant='#b9c8ff', second='#3a3f5c', accent='#f2f0ff', light='#dfe6ff'),
    'bloodmaw':   dict(name='Bloodmaw Ravagers', dominant='#d0561c', second='#3b2418', accent='#e6d6b4', light='#ff8a2a'),
    'thornhide':  dict(name='Thornhide Circle',  dominant='#4f9a2e', second='#3a2a1a', accent='#c3a35a', light='#7dff4a'),
    # hunters
    'dawn':       dict(name='Dawn Order',        dominant='#f5c542', second='#f2ead8', accent='#b07a2a', light='#ffe07a'),
    'gunwarden':  dict(name='Gunwardens',        dominant='#c98a3a', second='#2e2118', accent='#d9d2c0', light='#ffb35a'),
    'arcanum':    dict(name='Arcanum',           dominant='#22c3b5', second='#e8dcbc', accent='#b68a3a', light='#4affe8'),
    'nightblade': dict(name='Nightblades',       dominant='#3d3a7a', second='#16161c', accent='#b0182a', light='#6a5cff'),
    'bjorn':      dict(name='Bjornheim Hold',    dominant='#2f6bb8', second='#4a3524', accent='#d9b36a', light='#ffa94a'),  # fifth werewolf line (pact 2); keep LAST: its index is 12 in Java
}
# Gehena houses and the colour their territories glow with.
HOUSES = {
    'court_of_thorns': dict(dominant='#b0143c', light='#ff2a5a'),
    'pale_dynasty':    dict(dominant='#9fb7ff', light='#cfe0ff'),
    'cinder_pact':     dict(dominant='#ff6a1e', light='#ff8a2a'),
    'ashen_pack':      dict(dominant='#8a8f99', light='#bfe6ff'),
    'penitent_order':  dict(dominant='#e0b040', light='#ffe07a'),
}
