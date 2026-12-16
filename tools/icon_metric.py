"""Craft metrics for 16x16 item icons with a transparent background (Epic 3, see docs/ICON_TEXTURES.md).

Same idea as tools/clean_metric.py (clean like vanilla), adapted to sprites: transparent pixels are ignored, nothing wraps.

    iso     share of opaque pixels that have an opaque neighbour and differ by more than 6 luminance from ALL of them
            (lone speckles)
    coh     share of opaque pixels that sit in a 4-connected same-tone cluster (within 6 luminance) of 3 pixels or more
    chk     share of fully opaque 2x2 windows that are a checkerboard
    tones   distinct colours that cover at least 3 pixels
    area    opaque pixel count
    w, h    bounding box
    light   correlation of luminance with "up and to the left" over the opaque pixels (vanilla lights from the top left;
            positive means the lit side is the top left). Symmetric icons (helmets) sit near zero
    rim     mean luminance of the outer-edge pixels minus the mean of the interior (vanilla: usually negative, a dark outline)

    python tools/icon_metric.py [--src now|DIR] [--family NAME] [names...]

Vanilla = the item textures of the dev jar (build/moddev/artifacts/minecraft-patched-*-merged.jar), 16x16 sprites, grouped by
family. Ours = textures/item (or DIR). Families are the same name patterns on both sides.
"""
import argparse
import io
import re
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
T = 6.0
KEYS = ("iso", "coh", "chk", "tones", "area", "light", "rim")

# family -> (regex for ours, regex for vanilla)
FAMILIES = {
    "sword": (r"^(initiate_|ascendant_|exalted_|eternal_)?[a-z]+_blade$", r"^(wooden|stone|iron|golden|diamond|netherite|copper)_sword$"),
    "helmet": (r"^(initiate_|ascendant_|exalted_|eternal_)?[a-z]+_helmet$", r"^(leather|chainmail|iron|golden|diamond|netherite|copper)_helmet$"),
    "chestplate": (r"^(initiate_|ascendant_|exalted_|eternal_)?[a-z]+_chestplate$", r"^(leather|chainmail|iron|golden|diamond|netherite|copper)_chestplate$"),
    "leggings": (r"^(initiate_|ascendant_|exalted_|eternal_)?[a-z]+_leggings$", r"^(leather|chainmail|iron|golden|diamond|netherite|copper)_leggings$"),
    "boots": (r"^(initiate_|ascendant_|exalted_|eternal_)?[a-z]+_boots$", r"^(leather|chainmail|iron|golden|diamond|netherite|copper)_boots$"),
    "weapon": (r"^(crimson_scythe|reaper_scythe|carrion_sickle|sanguine_scythe|gehenite_reaper|twin_kukris|skullsplitter|ripper_cleaver|grave_greatsword|moonhowl_glaive|sunlance|silver_brand|hemomancer_staff|thornroot_staff|yew_longbow|bone_recurve|starfall_bow|gehenite_warbow|repeating_crossbow|flintlock_pistol|silver_flintlock|ember_pistol|pepperbox_revolver|blunderbuss|double_barrel|eclipse_handcannon|dragonmouth)$",
               r"^(iron|diamond|golden|netherite|stone|wooden)_(axe|hoe|pickaxe|shovel|spear)$|^(bow|crossbow_standby|trident|mace|fishing_rod)$"),
    "book": (r"^(grimorio|sigil_tome|codex_.*|oath_[a-z]+|rose_oath|last_night|ember_pact)$", r"^(book|enchanted_book|writable_book|written_book|knowledge_book|paper|map)$"),
    "gem": (r"^(bloodstone|cinnabar|iolite|hemolite|royal_garnet|sunstone|umbral_quartz|spiritstone|eclipse_shard|nyx_tear|cinder_opal|silver_ingot|silver_nugget|moonsteel|moonsteel_nugget|gehenite_ingot|vermilion_ingot|raw_silver|raw_moonsteel|raw_gehenite|saltpetre|grave_dust|moon_dust|rootstone)$",
            r"^(diamond|emerald|amethyst_shard|lapis_lazuli|echo_shard|quartz|iron_ingot|gold_ingot|netherite_ingot|copper_ingot|netherite_scrap|coal|raw_iron|raw_gold|raw_copper|redstone|glowstone_dust|prismarine_shard|prismarine_crystals|iron_nugget|gold_nugget)$"),
    "charm": (r"^(blood_moon_pendant|bloodrose_clasp|cinder_charm|fang_pendant|garlic_charm|garnet_signet|ghostlight_locket|grave_charm|howlers_band|inquisitor_rosary|iolite_ring|kings_signet|moon_tooth_brooch|packmate_charm|rimeheart_amulet|sanguine_signet|silver_seal_ring|sunburst_pin|thorn_diadem|veil_charm|vein_charm|wither_rose_pin|wolfking_torc|zealots_seal|pelt_totem|fetish_.*)$",
              r"^(totem_of_undying|heart_of_the_sea|nautilus_shell|ender_eye|bell|spyglass|name_tag|lead|shears|echo_shard|goat_horn|brush)$"),
    "potion": (r"^(blood_vial|antivenom_vial|beast_draught|elder_draught|eternal_decoction|garlic_decoction|mender_decoction|moon_draught|owlsight_decoction|stormheart_decoction|rosewater_vial|wolfsbane_flask|garlic_flask|feverfew_tincture|barkskin_salve|wildheart_salve|beast_oil|vampire_oil|necrophage_oil|void_oil|elixir)$",
               r"^(potion|splash_potion|lingering_potion|experience_bottle|glass_bottle|honey_bottle|ominous_bottle|dragon_breath)$"),
    "plant": (r"^(bloodrose_petal|bloodrose_seeds|garlic|mandrake|mandrake_seeds|moonpetal|moonpetal_seeds|nightshade|nightshade_seeds|wolfsbane|wolfsbane_seeds|garlic_braid)$",
              r"^(carrot|beetroot|wheat|wheat_seeds|pink_petals|feather|sweet_berries|glow_berries|melon_seeds|pumpkin_seeds|beetroot_seeds|torchflower_seeds|pitcher_pod|nether_wart|sugar|apple)$"),
    "egg": (r"_spawn_egg$", r"_spawn_egg$"),
}


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def measure(a):
    """a: 16x16x4 uint8."""
    op = a[..., 3] > 127
    rgb = a[..., :3].astype(float)
    L = lum(rgb)
    H, W = L.shape
    ys, xs = np.nonzero(op)
    if len(ys) == 0:
        return None
    nbrs = ((1, 0), (-1, 0), (0, 1), (0, -1))

    def nb(y, x):
        for dy, dx in nbrs:
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and op[ny, nx]:
                yield ny, nx

    iso = has = 0
    for y, x in zip(ys, xs):
        ns = list(nb(y, x))
        if ns:
            has += 1
            if all(abs(L[y, x] - L[n]) > T for n in ns):
                iso += 1
    seen = np.zeros(op.shape, bool)
    inside = 0
    for y, x in zip(ys, xs):
        if seen[y, x]:
            continue
        seen[y, x] = True
        st, size = [(y, x)], 0
        while st:
            cy, cx = st.pop()
            size += 1
            for n in nb(cy, cx):
                if not seen[n] and abs(L[n] - L[cy, cx]) <= T:
                    seen[n] = True
                    st.append(n)
        if size >= 3:
            inside += size
    win = chk = 0
    for y in range(H - 1):
        for x in range(W - 1):
            if op[y:y + 2, x:x + 2].all():
                win += 1
                p, q, r, s = L[y, x], L[y, x + 1], L[y + 1, x], L[y + 1, x + 1]
                if abs(p - s) <= T and abs(q - r) <= T and abs((p + s) / 2 - (q + r) / 2) > T:
                    chk += 1
    cols, cnt = np.unique(a[op][:, :3], axis=0, return_counts=True)
    light = 0.0
    if L[op].std() > 1e-6 and (xs + ys).std() > 1e-6:
        light = float(-np.corrcoef(L[op], xs + ys)[0, 1])
    edge = np.zeros(op.shape, bool)
    for y, x in zip(ys, xs):
        if any(not (0 <= y + dy < H and 0 <= x + dx < W) or not op[y + dy, x + dx] for dy, dx in nbrs):
            edge[y, x] = True
    inner = op & ~edge
    rim = float(L[edge].mean() - L[inner].mean()) if inner.any() else 0.0
    return dict(iso=iso / max(has, 1), coh=inside / len(ys), chk=chk / max(win, 1), tones=int((cnt >= 3).sum()),
                area=int(len(ys)), light=light, rim=rim, w=int(xs.max() - xs.min() + 1), h=int(ys.max() - ys.min() + 1))


def vanilla_icons():
    cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    out = {}
    with zipfile.ZipFile(cands[-1]) as z:
        for n in z.namelist():
            if n.startswith("assets/minecraft/textures/item/") and n.endswith(".png") and "/" not in n[31:]:
                im = Image.open(io.BytesIO(z.read(n))).convert("RGBA")
                if im.size[0] == 16 and im.size[1] >= 16:
                    out[Path(n).stem] = np.array(im.crop((0, 0, 16, 16)))
    return out


def ours_icons(src):
    d = ITEM if src == "now" else Path(src)
    out = {}
    for p in sorted(d.glob("*.png")):
        im = Image.open(p).convert("RGBA")
        if im.size == (16, 16):
            out[p.stem] = np.array(im)
    return out


def family_table(icons, rx):
    r = re.compile(rx)
    res = {}
    for n, a in icons.items():
        if r.search(n) and not n.startswith("socket_"):
            m = measure(a)
            if m:
                res[n] = m
    return res


def pct(res, k):
    v = np.array([m[k] for m in res.values()])
    return np.percentile(v, [25, 50, 75]) if len(v) else np.zeros(3)


def report(src="now", families=None, names=None):
    V, O = vanilla_icons(), ours_icons(src)
    lines = []
    for fam, (ro, rv) in FAMILIES.items():
        if families and fam not in families:
            continue
        v, o = family_table(V, rv), family_table(O, ro)
        if names:
            o = {k: m for k, m in o.items() if k in names}
        for lab, t in (("vanilla", v), (src, o)):
            lines.append(f"{fam:10s}{lab:8s}n={len(t):4d} " + " ".join(
                (f"{k} %.3f/%.3f/%.3f" % tuple(pct(t, k))) if k in ("iso", "coh", "chk", "light") else (f"{k} %d/%d/%d" % tuple(pct(t, k)) if k in ("tones", "area") else f"{k} %.0f/%.0f/%.0f" % tuple(pct(t, k)))
                for k in KEYS))
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="now")
    ap.add_argument("--family", action="append")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    print("p25 / median / p75")
    print(report(a.src, a.family, set(a.names) or None))
