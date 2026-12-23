"""Materials of the home lanes. Every entry is also written to a table, so Unreal gets the same colours."""

import bpy
import paths
from mats import NT, lin, simple as simple0

O = {}
IM = {}


def img(n, cs="Non-Color"):
    if n not in IM:
        IM[n] = bpy.data.images.load(paths.TEXTURES + n + ".png")
        IM[n].colorspace_settings.name = cs
        IM[n].alpha_mode = "CHANNEL_PACKED"
    return IM[n]


def rec(name, c, slot, stain=0.35, streak=0.0, **k):
    O[name] = dict(c=list(lin(c)[:3]), slot=slot, stain=stain, streak=streak, **k)


def paint(name, c, c2=None, stain=0.35, streak=0.0, rough=0.85, bump=0.3, slot="paint", world=True):
    """weathered wall paint: blotches, grain, black monsoon streaks and a damp, muddy foot of the wall"""
    rec(name, c, slot, stain, streak)
    t = NT(name)
    v = t.pos()
    a = lin(c)
    b = lin(c2 or tuple(x * 0.62 for x in c))
    col = t.mix(t.rng(t.noise(v, 1.3, 6, 0.62), 0.42, 0.72, 0, min(1, stain * 1.6), True), a, b)
    g = t.noise(v, 22, 3)
    col = t.mix(t.rng(g, 0.35, 0.7, 0, 0.25), col, b)
    z = t.sep(v)[2]
    nz = t.sep(t.n("ShaderNodeNewGeometry").outputs["Normal"])[2]
    if streak:
        s = t.noise(t.scale(v, (4.2, 4.2, 0.34)), 1.5, 6, 0.68)
        col = t.mix(
            t.math("MULTIPLY", t.rng(s, 0.47, 0.68, 0, min(1.0, streak * 1.9), True), t.rng(nz, 0.5, 0.9, 1, 0.35)),
            col,
            lin((44, 41, 36)),
        )
    damp = t.math("ADD", z, t.math("MULTIPLY", t.noise(v, 2.1, 5, 0.6), -1.1))
    col = t.mix(t.rng(damp, 0.45, -0.55, 0, min(0.62, 0.25 + stain * 0.5), True), col, lin((84, 70, 54)))
    h = t.math("ADD", t.math("MULTIPLY", g, 0.5), t.noise(v, 90, 2))
    t.pbr(col, rough, nor=t.bump(h, bump, 0.006))
    t.m.diffuse_color = a


def simple(name, c, rough=0.5, metal=0.0, slot=None, **k):
    simple0(name, c, rough, metal, **k)
    rec(name, c, slot or ("metal" if metal > 0.4 else "gloss" if rough < 0.62 else "paint"), 0.10, 0.0)


def shingle(name, c, c2, rough=0.8, var=0.45, slot="paint", streak=0.0):
    """painted per piece with the 'rnd' value: roof tiles, loose bricks, bamboo"""
    t = NT(name)
    v = t.pos()
    r = t.attr("rnd")
    col = t.mix(r, lin(tuple(x * (1 - var) for x in c)), lin(tuple(min(255, x * (1 + var * 0.45)) for x in c)))
    col = t.mix(t.rng(t.noise(v, 1.1, 6, 0.62), 0.44, 0.72, 0, 0.75, True), col, lin(c2))
    g = t.noise(v, 26, 3)
    col = t.mix(t.rng(g, 0.4, 0.7, 0, 0.25), col, lin(c2))
    t.pbr(col, rough, nor=t.bump(g, 0.3, 0.006))
    t.m.diffuse_color = lin(c)
    rec(name, c, slot, 0.55, streak, var=var)


def pattern(name, pat, c, c2, gap, size=1.0, rough=0.9, wear=None, bump=0.9, var=0.12):
    t = NT(name)
    uv = t.scale(t.n("ShaderNodeUVMap", uv_map="UVMap").outputs[0], (1 / size,) * 3)
    T = t.n("ShaderNodeTexImage", image=img("T_Pat" + pat))
    t.l(uv, T.inputs[0])
    s = t.n("ShaderNodeSeparateColor")
    t.l(T.outputs[0], s.inputs[0])
    tone, gp, wr = s.outputs[:3]
    col = t.mix(tone, lin(c2), lin(c))
    big = t.noise(t.pos(), 0.7, 5, 0.6)
    col = t.mix(t.rng(big, 0.42, 0.72, 0, 0.5, True), col, lin(tuple(x * 0.62 for x in c2)))
    if wear:
        col = t.mix(t.rng(t.noise(t.pos(), 1.6, 6, 0.65), 0.46, 0.70, 0, 0.75, True), col, lin(wear))
    col = t.mix(gp, col, lin(gap))
    N = t.n("ShaderNodeTexImage", image=img("T_Pat" + pat + "N"))
    t.l(uv, N.inputs[0])
    nm = t.n("ShaderNodeNormalMap")
    nm.inputs[0].default_value = bump
    t.l(N.outputs[0], nm.inputs[1])
    t.pbr(col, rough, nor=nm.outputs[0])
    t.m.diffuse_color = lin(c)
    rec(
        name,
        c,
        "pat_" + pat,
        0.35,
        0.0,
        c2=list(lin(c2)[:3]),
        gap=list(lin(gap)[:3]),
        wear=list(lin(wear)[:3]) if wear else None,
        size=size,
    )


def water(name, c, rough=0.06, alg=0.0):
    t = NT(name)
    v = t.pos()
    n = t.noise(t.scale(v, (1, 1.6, 1)), 3.2, 4, 0.6)
    col = lin(c)
    if alg:
        col = t.mix(t.rng(t.noise(v, 0.35, 6, 0.65), 0.40, 0.50, 0, alg, True), lin(c), lin((128, 146, 58)))
    t.pbr(
        col,
        rough if not alg else t.rng(t.noise(v, 0.35, 6, 0.65), 0.40, 0.50, 0.06, 0.8, True),
        nor=t.bump(n, 0.10, 0.05),
        spec=0.5,
    )
    t.m.diffuse_color = lin(c)
    rec(name, c, "water", alg, 0.0)


def ground():
    t = NT("ground")
    v = t.pos()
    A = t.attr
    n1 = t.noise(v, 0.55, 6, 0.6)
    n2 = t.noise(v, 7, 5, 0.62)
    n3 = t.noise(v, 60, 3)
    m = t.rng(n1, 0.36, 0.66, 0, 1, True)
    dirt = t.mix(m, lin((150, 122, 90)), lin((114, 90, 66)))
    grey = t.mix(m, lin((152, 136, 112)), lin((120, 104, 84)))
    c = t.mix(A("tone"), dirt, grey)
    c = t.mix(t.math("MULTIPLY", A("redsoil"), 0.8), c, lin((146, 100, 70)))
    c = t.mix(t.rng(n2, 0.35, 0.7, 0, 0.35), c, lin((104, 88, 68)))
    c = t.mix(t.rng(n3, 0.42, 0.7, 0, 0.35), c, lin((172, 152, 122)))
    gr = t.mix(m, lin((112, 112, 62)), lin((82, 86, 46)))
    gr = t.mix(t.rng(n2, 0.44, 0.66, 0, 0.6), gr, lin((142, 128, 84)))
    f = t.math(
        "MULTIPLY",
        A("grass"),
        t.rng(t.math("ADD", t.math("MULTIPLY", n1, 0.35), t.math("MULTIPLY", n2, 0.65)), 0.26, 0.46, 0.35, 1.0, True),
    )
    c = t.mix(f, c, gr)
    t.pbr(c, 0.95, nor=t.bump(t.math("ADD", n2, t.math("MULTIPLY", n3, 0.4)), 0.55, 0.03), spec=0.15)
    t.m.diffuse_color = lin((150, 140, 100))


def build():
    ground()
    P, S = paint, simple
    # plain building stuff
    P("plaster_grey", (164, 158, 146), (118, 112, 102), 0.5, 0.42)
    P("plaster_dark", (126, 122, 114), (82, 80, 74), 0.6, 0.6)
    P("cement", (158, 152, 140), (112, 106, 96), 0.55, 0.25)
    P("roof_top", (142, 136, 124), (70, 68, 62), 0.9, 0.0)
    P("pole_conc", (176, 170, 158), (128, 122, 112), 0.4, 0.15)
    P("mud_wall", (178, 140, 102), (136, 102, 72), 0.5, 0.12)
    P("mud_base", (132, 104, 80), (96, 76, 60), 0.6, 0.1)
    # houses
    P("dalan_yellow", (232, 204, 142), (196, 164, 104), 0.4, 0.22)
    P("dalan_white", (232, 226, 212), (192, 182, 164), 0.42, 0.28)
    P("plinth_blue", (132, 148, 158), (96, 108, 116), 0.45, 0.2)
    P("club_yellow", (232, 206, 104), (196, 166, 78), 0.35, 0.12)
    P("pink_house", (218, 124, 122), (176, 92, 92), 0.4, 0.2)
    P("pink_deep", (206, 112, 120), (166, 88, 96), 0.35, 0.1)
    P("stripe_yellow", (238, 214, 120), (204, 176, 92), 0.3, 0.08)
    P("white_house", (222, 220, 212), (172, 168, 156), 0.5, 0.4)
    P("cream_house", (226, 206, 160), (182, 158, 116), 0.45, 0.34)
    P("peak_cream", (234, 214, 176), (198, 172, 132), 0.35, 0.2)
    P("brown_house", (142, 102, 80), (108, 76, 60), 0.4, 0.2)
    P("blue_band", (72, 116, 170), (54, 88, 132), 0.3, 0.08)
    P("mustard", (196, 146, 56), (140, 100, 44), 0.6, 0.5)
    P("maroon_base", (112, 48, 46), (82, 36, 36), 0.35, 0.08)
    P("turq", (44, 180, 146), (28, 138, 114), 0.36, 0.12)
    P("turq_light", (124, 206, 184), (86, 166, 148), 0.36, 0.16)
    P("turq_deep", (22, 148, 130), (14, 108, 98), 0.3, 0.06)
    P("lilac", (168, 154, 152), (124, 112, 112), 0.5, 0.42)
    P("orange_house", (210, 116, 74), (158, 84, 56), 0.55, 0.45)
    P("red_wall", (152, 44, 40), (110, 34, 32), 0.5, 0.18)
    P("yellow_house", (224, 192, 98), (172, 142, 70), 0.42, 0.32)
    P("blue_trim", (52, 104, 182), (40, 80, 140), 0.3, 0.05)
    P("green_house", (150, 190, 140), (112, 150, 104), 0.38, 0.2)
    P("tower_grey", (150, 150, 148), (110, 110, 108), 0.5, 0.35)
    P("white_trim", (242, 240, 232), (212, 208, 196), 0.25, 0.08)
    P("par_grey", (148, 144, 134), (100, 98, 90), 0.6, 0.45)
    # joinery and small parts
    S("wood_old", (98, 78, 60), 0.9)
    S("wood_brown", (104, 62, 40), 0.6)
    S("door_yellow", (216, 168, 56), 0.55)
    S("door_blue", (46, 102, 170), 0.5)
    S("door_turq", (26, 136, 140), 0.5)
    S("door_purple", (118, 70, 140), 0.55)
    S("door_black", (34, 30, 32), 0.45)
    S("door_red", (146, 40, 38), 0.5)
    S("door_grey", (136, 140, 142), 0.5)
    S("green_paint", (30, 112, 74), 0.5)
    S("green_light", (96, 160, 112), 0.55)
    S("blue_win", (48, 100, 176), 0.5)
    S("win_grey", (150, 154, 156), 0.5)
    S("win_white", (226, 226, 220), 0.5)
    S("shutter_maroon", (116, 38, 40), 0.5)
    S("glass_dark", (34, 42, 48), 0.12)
    S("pvc", (206, 206, 200), 0.5)
    S("tank_black", (30, 30, 32), 0.4)
    S("tank_blue", (60, 110, 170), 0.45)
    S("gold", (212, 164, 60), 0.4)
    S("steel", (168, 172, 176), 0.4, 0.7)
    S("iron", (74, 58, 48), 0.7)
    S("blk", (24, 24, 26), 0.6)
    S("white_pl", (228, 226, 218), 0.4)
    S("poster", (214, 204, 176), 0.85)
    S("poster2", (170, 44, 48), 0.85)
    S("sack_red", (176, 48, 44), 0.8)
    S("cloth_white", (224, 220, 208), 0.9)
    S("cloth_blue", (80, 110, 170), 0.9)
    S("cloth_red", (184, 52, 60), 0.9)
    S("sign_blue", (40, 84, 150), 0.5)
    S("terracotta_pot", (168, 92, 60), 0.8)
    shingle("tile_red", (128, 76, 60), (64, 52, 46), 0.85, 0.42)
    shingle("tile_new", (158, 78, 56), (104, 58, 46), 0.75, 0.28)
    shingle("brick_new", (172, 86, 60), (126, 62, 46), 0.9, 0.30)
    shingle("bamboo", (178, 150, 98), (124, 100, 66), 0.75, 0.35)
    shingle("tin_rust", (132, 98, 80), (98, 62, 46), 0.6, 0.30, "gloss")
    shingle("tin_grey", (168, 172, 172), (128, 118, 106), 0.5, 0.18, "gloss")
    # masonry patterns
    pattern("brick_wall", "Brick", (154, 86, 66), (112, 62, 50), (148, 134, 116))
    pattern("brick_old", "Brick", (134, 84, 66), (94, 60, 50), (116, 104, 90), wear=(92, 84, 74))
    pattern("brick_white", "Brick", (198, 184, 166), (152, 132, 114), (170, 158, 142), wear=(134, 84, 66))
    pattern("brick_pink", "Brick", (222, 140, 134), (196, 114, 110), (206, 150, 142))
    pattern("brick_paved", "Paver", (150, 96, 76), (116, 74, 60), (100, 84, 68), wear=(128, 108, 88))
    pattern("lane_paver", "Paver", (146, 130, 116), (114, 100, 90), (84, 74, 64), wear=(140, 122, 98))
    pattern("lane_slab", "Slab", (158, 142, 120), (128, 113, 94), (78, 68, 56), 3.0, wear=(150, 126, 96), bump=0.6)
    pattern("mat_weave", "Weave", (186, 158, 108), (140, 112, 72), (74, 58, 40))
    pattern("thatch", "Thatch", (168, 146, 102), (112, 94, 64), (70, 58, 42))
    pattern("jute", "Thatch", (148, 122, 86), (96, 76, 54), (52, 42, 32))
    pattern("hay", "Thatch", (206, 178, 112), (156, 130, 78), (96, 78, 46))
    water("pond_water", (46, 62, 50))
    water("pond_green", (58, 80, 40), alg=1.0)
    water("beel_water", (82, 98, 100))
