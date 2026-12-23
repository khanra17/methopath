import bpy

M = {}
SAT = 0.80


def lin(c):
    g = 0.3 * c[0] + 0.55 * c[1] + 0.15 * c[2]
    c = [g + (v - g) * SAT for v in c]
    return tuple(((v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in c) + (1,)


class NT:
    def __init__(s, name):
        old = bpy.data.materials.get(name)
        if old:
            bpy.data.materials.remove(old)
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.x = 0
        s.out = s.n("ShaderNodeOutputMaterial")
        M[name] = s.m

    def n(s, typ, **k):
        o = s.t.nodes.new(typ)
        s.x += 170
        o.location = (s.x % 2400, -(s.x // 2400) * 350)
        for a, b in k.items():
            setattr(o, a, b)
        return o

    def l(s, a, b):
        s.t.links.new(a, b)

    def setin(s, sock, v):
        if hasattr(v, "links"):
            s.l(v, sock)
        else:
            sock.default_value = v

    def coord(s, kind="Object"):
        return s.n("ShaderNodeTexCoord").outputs[kind]

    def pos(s):
        return s.n("ShaderNodeNewGeometry").outputs["Position"]

    def scale(s, v, sc):
        o = s.n("ShaderNodeMapping")
        s.l(v, o.inputs[0])
        o.inputs["Scale"].default_value = sc if isinstance(sc, tuple) else (sc,) * 3
        return o.outputs[0]

    def noise(s, v, sc, det=4, rough=0.55, dist=0):
        o = s.n("ShaderNodeTexNoise")
        s.l(v, o.inputs["Vector"])
        o.inputs["Scale"].default_value = sc
        o.inputs["Detail"].default_value = det
        o.inputs["Roughness"].default_value = rough
        o.inputs["Distortion"].default_value = dist
        return o.outputs[0]

    def voro(s, v, sc, out=0, feature="F1"):
        o = s.n("ShaderNodeTexVoronoi", feature=feature)
        s.l(v, o.inputs["Vector"])
        o.inputs["Scale"].default_value = sc
        return o.outputs[out]

    def rng(s, v, a, b, c=0.0, d=1.0, smooth=False):
        o = s.n("ShaderNodeMapRange")
        s.setin(o.inputs[0], v)
        for i, q in enumerate((a, b, c, d)):
            o.inputs[i + 1].default_value = q
        if smooth:
            o.interpolation_type = "SMOOTHSTEP"
        return o.outputs[0]

    def mix(s, f, a, b, mode="MIX"):
        o = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        s.setin(o.inputs[0], f)
        s.setin(o.inputs[6], a)
        s.setin(o.inputs[7], b)
        return o.outputs[2]

    def math(s, op, a, b=0.0):
        o = s.n("ShaderNodeMath", operation=op)
        s.setin(o.inputs[0], a)
        s.setin(o.inputs[1], b)
        return o.outputs[0]

    def attr(s, name):
        return s.n("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]

    def sep(s, v):
        o = s.n("ShaderNodeSeparateXYZ")
        s.l(v, o.inputs[0])
        return o.outputs

    def bump(s, h, st=0.3, d=0.01):
        o = s.n("ShaderNodeBump")
        s.l(h, o.inputs["Height"])
        o.inputs["Strength"].default_value = st
        o.inputs["Distance"].default_value = d
        return o.outputs[0]

    def pbr(s, col, rough=0.8, metal=0.0, nor=None, spec=0.3, coat=0.0):
        p = s.n("ShaderNodeBsdfPrincipled")
        s.setin(p.inputs["Base Color"], col)
        s.setin(p.inputs["Roughness"], rough)
        s.setin(p.inputs["Metallic"], metal)
        p.inputs["Specular IOR Level"].default_value = spec
        if coat:
            p.inputs["Coat Weight"].default_value = coat
            p.inputs["Coat Roughness"].default_value = 0.15
        if nor is not None:
            s.l(nor, p.inputs["Normal"])
        s.l(p.outputs[0], s.out.inputs[0])
        return p


def paint(name, c, c2=None, stain=0.35, dust=None, rough=0.8, bump=0.25, streak=0.0, scale=1.0, world=True):
    """weathered plaster: large blotches + fine grain + optional vertical streaks + dust on upward faces"""
    t = NT(name)
    v = t.pos() if world else t.coord()
    a = lin(c)
    b = lin(c2 or tuple(x * 0.62 for x in c))
    n = t.noise(v, 1.3 * scale, 6, 0.62)
    f = t.rng(n, 0.42, 0.72, 0, stain * 1.6, True)
    col = t.mix(f, a, b)
    g = t.noise(v, 22 * scale, 3)
    col = t.mix(t.rng(g, 0.35, 0.7, 0, 0.22), col, b)
    if streak:
        s = t.noise(t.scale(v, (5, 5, 0.45)), 1.6, 5, 0.65)
        col = t.mix(t.rng(s, 0.48, 0.7, 0, streak, True), col, lin((46, 42, 36)))
    if dust:
        nz = t.sep(t.n("ShaderNodeNewGeometry").outputs["Normal"])[2]
        col = t.mix(t.math("MULTIPLY", t.rng(nz, 0.35, 0.95, 0, 1.0, True), 0.75), col, lin(dust))
    h = t.math("ADD", t.math("MULTIPLY", g, 0.5), t.noise(v, 90 * scale, 2))
    t.pbr(col, rough, nor=t.bump(h, bump, 0.006))
    t.m.diffuse_color = lin(c)
    return t.m


def simple(name, c, rough=0.5, metal=0.0, coat=0.0, spec=0.5, var=0.12):
    t = NT(name)
    if var:
        n = t.noise(t.coord(), 9, 3)
        col = t.mix(t.rng(n, 0.4, 0.75, 0, var * 2), lin(c), lin(tuple(min(255, x * 0.55 + 30) for x in c)))
    else:
        col = lin(c)
    t.pbr(col, rough, metal, spec=spec, coat=coat)
    t.m.diffuse_color = lin(c)
    return t.m


def glow(name, c, power):
    t = NT(name)
    e = t.n("ShaderNodeEmission")
    e.inputs[0].default_value = lin(c)
    e.inputs[1].default_value = power
    t.l(e.outputs[0], t.out.inputs[0])
    t.m.diffuse_color = lin(c)
    return t.m


def haze(t, shader, amount=1.0):
    """aerial perspective for far foliage (no volume cost)"""
    d = t.n("ShaderNodeCameraData").outputs["View Distance"]
    f = t.rng(d, 24, 110, 0, 0.5 * amount, False)
    e = t.n("ShaderNodeEmission")
    e.inputs[0].default_value = lin((196, 205, 208))
    e.inputs[1].default_value = 0.8
    lp = t.n("ShaderNodeLightPath").outputs["Is Camera Ray"]
    f = t.math("MULTIPLY", f, lp)
    m = t.n("ShaderNodeMixShader")
    t.l(f, m.inputs[0])
    t.l(shader, m.inputs[1])
    t.l(e.outputs[0], m.inputs[2])
    return m.outputs[0]


def leafmat(name, cols, trans=0.45, rough=0.45, hz=True):
    t = NT(name)
    r = t.attr("rnd")
    cr = t.n("ShaderNodeValToRGB")
    t.l(r, cr.inputs[0])
    e = cr.color_ramp.elements
    for i, (p, c) in enumerate(cols):
        el = e[i] if i < 2 else e.new(p)
        el.position = p
        el.color = lin(c)
    oi = t.n("ShaderNodeObjectInfo").outputs["Random"]
    c = t.mix(t.rng(oi, 0.25, 1, 0, 0.75), cr.outputs[0], t.mix(0.6, cr.outputs[0], lin((116, 100, 58))))
    c = t.mix(t.rng(oi, 0.0, 0.3, 0.45, 0), c, lin((26, 40, 28)))
    p = t.n("ShaderNodeBsdfPrincipled")
    t.l(c, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = 0.35
    tr = t.n("ShaderNodeBsdfTranslucent")
    t.l(t.mix(0.55, c, lin((150, 185, 40)), "MIX"), tr.inputs[0])
    m = t.n("ShaderNodeMixShader")
    m.inputs[0].default_value = trans
    t.l(p.outputs[0], m.inputs[1])
    t.l(tr.outputs[0], m.inputs[2])
    o = m.outputs[0]
    t.l(haze(t, o) if hz else o, t.out.inputs[0])
    t.m.diffuse_color = lin(cols[-1][1])
    return t.m


def bark(name, c, c2, sc=1.0, hz=False, moss=None):
    t = NT(name)
    v = t.coord("Object")
    s = t.scale(v, (1, 1, 0.28))
    n = t.noise(s, 9 * sc, 8, 0.68, 0.6)
    w = t.voro(s, 16 * sc, 0)
    col = t.mix(t.rng(n, 0.36, 0.66, 0, 1, True), lin(c2), lin(c))
    col = t.mix(t.rng(t.noise(v, 1.7, 3), 0.45, 0.7, 0, 0.5), col, lin(tuple(min(255, x * 1.25 + 18) for x in c)))
    if moss:
        col = t.mix(t.rng(t.noise(v, 3.3, 4), 0.52, 0.7, 0, 0.55), col, lin(moss))
    h = t.math("ADD", n, t.math("MULTIPLY", w, 0.35))
    p = t.pbr(col, 0.92, nor=t.bump(h, 0.9, 0.03), spec=0.15)
    if hz:
        t.l(haze(t, p.outputs[0]), t.out.inputs[0])
    t.m.diffuse_color = lin(c)
    return t.m


def smoke():
    """incense smoke, a soft puff of volume"""
    t = NT("smoke")
    v = t.coord("Generated")
    vol = t.n("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.62, 0.72, 0.9, 1)
    r = t.math(
        "SUBTRACT", 1.0, t.math("MULTIPLY", 2.0, t.n("ShaderNodeVectorMath", operation="LENGTH").outputs["Value"])
    )
    vm = [x for x in t.t.nodes if x.type == "VECT_MATH"][-1]
    sb = t.n("ShaderNodeVectorMath", operation="SUBTRACT")
    t.l(v, sb.inputs[0])
    sb.inputs[1].default_value = (0.5, 0.5, 0.42)
    t.l(sb.outputs[0], vm.inputs[0])
    d = t.math(
        "MULTIPLY",
        t.rng(r, 0, 0.7, 0, 1, True),
        t.rng(t.noise(t.scale(v, (2.2, 2.2, 1.4)), 1.6, 4, 0.6, 0.8), 0.42, 0.72, 0, 1, True),
    )
    t.l(t.math("MULTIPLY", d, 0.55), vol.inputs["Density"])
    t.l(vol.outputs[0], t.out.inputs[1])
    M["smoke"].diffuse_color = (0.7, 0.8, 1, 0.1)


def build():
    # --- red terracotta temple
    paint(
        "red_plaster", (142, 60, 50), (116, 46, 40), 0.30, dust=(168, 82, 66), rough=0.8, bump=0.3
    )  # repainted 2025-26
    paint("red_roof", (178, 100, 86), (150, 78, 66), 0.35, rough=0.85, bump=0.28, streak=0.08)
    paint("red_paint", (148, 58, 48), (118, 44, 38), 0.3, rough=0.65, bump=0.2, streak=0.06)
    paint("plat_top", (178, 92, 80), (156, 74, 64), 0.45, rough=0.7)
    paint("cement", (150, 138, 120), (98, 88, 74), 0.6, rough=0.92, streak=0.35, bump=0.5)
    paint("step_top", (174, 88, 78), (148, 68, 60), 0.4, rough=0.65)
    simple("door_green", (16, 66, 44), 0.55)
    simple("void", (10, 9, 9), 0.95, var=0)
    simple("marble", (196, 190, 178), 0.4)
    # --- peach temple / pavilion / hut
    paint("peach", (232, 184, 146), (196, 142, 106), 0.35, dust=(214, 176, 140), rough=0.8, streak=0.16)
    paint("peach_dark", (216, 166, 128), (178, 126, 94), 0.4, rough=0.8, streak=0.2)
    paint("terracotta", (150, 82, 62), (116, 58, 46), 0.4, rough=0.75)
    paint("white_wash", (240, 232, 220), (206, 190, 172), 0.3, rough=0.8, streak=0.06)
    paint("ceil", (206, 196, 176), (170, 158, 136), 0.4)
    paint("yellow_wall", (222, 182, 84), (190, 146, 60), 0.3)
    paint("maroon", (70, 40, 38), (46, 28, 28), 0.3)
    paint("hut_yellow", (236, 224, 196), (206, 186, 146), 0.35, rough=0.85, streak=0.12)
    paint("grey_plinth", (172, 170, 162), (96, 100, 98), 0.8, rough=0.85, streak=0.5)
    paint("step_red", (172, 92, 80), (144, 70, 60), 0.4, rough=0.6)
    paint("step_brick", (142, 118, 100), (100, 82, 70), 0.7, rough=0.9, streak=0.2)
    simple("lattice_red", (128, 34, 36), 0.6)
    # --- new look of the big temple and its open hall (2025-26 photos)
    paint("cream", (240, 230, 208), (214, 196, 160), 0.3, rough=0.8, streak=0.08)
    paint("trim_red", (150, 40, 36), (118, 30, 30), 0.3, rough=0.6)
    paint("panel_orange", (214, 108, 56), (170, 72, 38), 0.4, rough=0.75, bump=0.5)
    paint("hall_red", (158, 48, 42), (128, 38, 34), 0.3, rough=0.5)
    paint("hall_floor", (186, 120, 106), (160, 96, 84), 0.35, rough=0.42)
    simple("hall_black", (26, 26, 28), 0.4)
    paint("wood_dark", (92, 54, 36), (58, 34, 24), 0.5, rough=0.6)
    paint("tin_sheet", (172, 180, 186), (136, 140, 144), 0.5, rough=0.42, streak=0.12)
    simple("brass", (206, 158, 70), 0.3, 0.9)
    simple("grille", (44, 34, 32), 0.5, 0.4)
    paint("granite", (92, 56, 52), (52, 32, 32), 0.9, rough=0.3)
    paint("pink_wall", (224, 150, 136), (204, 124, 112), 0.3, rough=0.7)
    paint("wall_mint", (226, 226, 200), (204, 204, 172), 0.25, rough=0.8)
    simple("marigold", (240, 150, 24), 0.7)
    simple("hibiscus", (196, 20, 30), 0.6)
    simple("sign_yellow", (222, 180, 60), 0.6)
    simple("bucket_red", (206, 26, 30), 0.35)
    simple("ash", (120, 112, 104), 0.95)
    glow("bulb", (255, 206, 128), 6.0)
    glow("bulb_dim", (216, 226, 214), 0.9)
    simple("steel_rail", (206, 208, 210), 0.18, 1.0, var=0)
    # --- site
    paint("wall_old", (122, 114, 96), (58, 54, 46), 0.9, rough=0.95, bump=0.6, streak=0.75)
    paint("wall_brickish", (168, 128, 100), (120, 86, 66), 0.6, streak=0.3)
    paint("wall_white", (206, 204, 196), (160, 156, 146), 0.5, streak=0.3)
    paint("kerbm", (158, 140, 112), (104, 92, 74), 0.7, rough=0.95, bump=0.6)
    paint("road", (206, 202, 190), (172, 166, 152), 0.4, rough=0.9, bump=0.3)
    paint("clay", (150, 108, 78), (110, 78, 56), 0.5, rough=0.95, bump=0.5)
    paint("stone_post", (142, 118, 98), (96, 78, 64), 0.7, rough=0.95, bump=0.7)
    simple("tank_pink", (196, 92, 134), 0.45)
    simple("orange", (222, 96, 34), 0.6)
    paint("tin", (150, 96, 84), (120, 72, 62), 0.5)
    simple("sign_white", (214, 210, 200), 0.6)
    simple("iron", (70, 56, 48), 0.7, 0.3)
    # brick pavers
    t = NT("paver")
    v = t.pos()
    r = t.attr("rnd")
    c = t.mix(r, lin((196, 172, 142)), lin((158, 132, 108)))
    n = t.noise(v, 7, 5)
    c = t.mix(t.rng(n, 0.42, 0.6, 0, 0.85, True), c, lin((204, 184, 150)))
    t.pbr(c, 0.95, nor=t.bump(t.noise(v, 60, 4), 0.4, 0.006), spec=0.15)
    # mosaic (broken-tile) columns
    t = NT("mosaic")
    v = t.coord()
    o = t.n("ShaderNodeTexVoronoi")
    t.l(v, o.inputs["Vector"])
    o.inputs["Scale"].default_value = 17
    s = t.sep(o.outputs["Color"])
    cr = t.n("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    t.l(s[0], cr.inputs[0])
    e = cr.color_ramp.elements
    e[0].position = 0
    e[0].color = lin((44, 36, 40))
    e[1].position = 0.30
    e[1].color = lin((226, 218, 208))
    for p, c in ((0.62, (150, 60, 52)), (0.74, (206, 196, 188)), (0.9, (60, 60, 74))):
        q = e.new(p)
        q.color = lin(c)
    ed = t.voro(v, 17, 0, "DISTANCE_TO_EDGE")
    t.pbr(t.mix(t.rng(ed, 0, 0.05, 1, 0), cr.outputs[0], lin((214, 200, 184))), 0.35, spec=0.5)
    # ground
    t = NT("ground")
    v = t.pos()
    g = t.attr("grass")
    tone = t.attr("tone")
    cem = t.attr("cement")
    red = t.attr("redsoil")
    n1 = t.noise(v, 0.55, 6, 0.6)
    n2 = t.noise(v, 4.5, 6, 0.65)
    n3 = t.noise(v, 38, 4, 0.6)
    sand = t.mix(t.rng(n1, 0.35, 0.68, 0, 1, True), lin((232, 200, 146)), lin((210, 174, 122)))
    grey = t.mix(t.rng(n1, 0.35, 0.68, 0, 1, True), lin((190, 178, 158)), lin((158, 146, 128)))
    c = t.mix(tone, sand, grey)
    c = t.mix(t.rng(n2, 0.45, 0.75, 0, 0.5, True), c, lin((146, 126, 100)))
    c = t.mix(t.rng(n3, 0.52, 0.75, 0, 0.35), c, lin((112, 96, 76)))
    c = t.mix(cem, c, t.mix(t.rng(n2, 0.4, 0.7, 0, 1), lin((188, 178, 162)), lin((172, 158, 136))))
    gn = t.math("MULTIPLY", g, t.rng(n2, 0.30, 0.58, 0.15, 1.0))
    c = t.mix(gn, c, t.mix(t.rng(n3, 0.3, 0.7, 0, 1), lin((120, 122, 62)), lin((92, 100, 50))))
    c = t.mix(red, c, lin((150, 92, 64)))
    peb = t.voro(v, 26, 0)
    h = t.math(
        "ADD",
        t.math("MULTIPLY", n2, 1.2),
        t.math("ADD", t.math("MULTIPLY", n3, 0.55), t.math("MULTIPLY", t.rng(peb, 0.0, 0.25, 1, 0), 0.35)),
    )
    c = t.mix(t.rng(t.noise(v, 1.6, 5, 0.7), 0.5, 0.74, 0, 0.42, True), c, lin((150, 126, 98)))
    t.pbr(c, 0.97, nor=t.bump(h, 0.8, 0.03), spec=0.12)
    # vegetation
    leafmat("leaf_near", [(0, (38, 60, 26)), (1, (92, 116, 42)), (0.55, (56, 82, 30))], 0.40, 0.4, False)
    leafmat("leaf_right", [(0, (32, 40, 24)), (1, (116, 100, 50)), (0.68, (54, 60, 30))], 0.32, 0.45, False)
    leafmat("leaf_banyan", [(0, (50, 64, 34)), (1, (160, 136, 78)), (0.6, (96, 98, 50))], 0.4, 0.5, False)
    leafmat("leaf_dark", [(0, (30, 44, 28)), (1, (98, 100, 54)), (0.62, (52, 66, 36))], 0.32)
    leafmat("leaf_mid", [(0, (48, 62, 34)), (1, (142, 128, 70)), (0.62, (80, 88, 46))], 0.36)
    leafmat("leaf_teak", [(0, (92, 98, 48)), (1, (186, 150, 92)), (0.5, (136, 122, 64))], 0.42)
    leafmat("leaf_round", [(0, (30, 66, 34)), (1, (82, 122, 50)), (0.6, (48, 90, 40))], 0.35)
    leafmat("leaf_palm", [(0, (52, 68, 42)), (1, (124, 122, 74)), (0.6, (78, 92, 54))], 0.3)
    leafmat(
        "leaf_dry",
        [(0, (132, 104, 72)), (1, (206, 182, 134)), (0.4, (164, 134, 92)), (0.85, (188, 172, 112))],
        0.25,
        0.7,
        False,
    )
    leafmat("grassm", [(0, (104, 116, 48)), (1, (192, 170, 102)), (0.5, (136, 140, 62))], 0.4, 0.6, False)
    bark("bark_near", (146, 118, 80), (92, 70, 46), 1.0, moss=(110, 112, 70))
    bark("bark_right", (78, 64, 50), (32, 25, 19), 1.2)
    bark("bark_banyan", (136, 114, 90), (50, 38, 28), 0.8)
    bark("bark_bg", (110, 92, 72), (62, 48, 36), 1.0, True)
    bark("bark_palm", (146, 128, 106), (96, 80, 62), 1.0, True)
    bark("bark_shrub", (188, 152, 104), (128, 96, 60), 2.0)
    # vehicles
    simple("rubber", (38, 36, 34), 0.85, spec=0.2)
    simple("rubber_dusty", (112, 102, 88), 0.9, spec=0.2)
    simple("chrome", (196, 196, 196), 0.28, 1.0)
    simple("steel", (150, 146, 138), 0.45, 1.0)
    simple("blk", (24, 24, 26), 0.5)
    simple("wire", (58, 50, 44), 0.55, 0.6)
    simple("bike_blue", (24, 52, 132), 0.35, coat=0.5)
    simple("bike_blue2", (30, 110, 190), 0.3, coat=0.6)
    simple("bike_purple", (122, 88, 152), 0.4, coat=0.3)
    simple("bike_red", (140, 30, 38), 0.4, coat=0.4)
    simple("grip_blue", (28, 72, 180), 0.5)
    simple("white_pl", (226, 222, 214), 0.5)
    simple("refl_orange", (240, 120, 30), 0.3)
    simple("moto_red", (186, 18, 24), 0.22, coat=0.9)
    simple("moto_gold", (212, 150, 50), 0.3, coat=0.6)
    simple("alloy", (130, 130, 132), 0.4, 0.9)
    simple("glass_l", (210, 214, 216), 0.12, 0.2)
    simple("tail_red", (200, 10, 14), 0.2)
    smoke()
    for i, c in enumerate([(150, 40, 60), (60, 40, 34), (210, 120, 150), (40, 44, 60), (120, 84, 140), (150, 110, 70)]):
        simple(f"shoe{i}", c, 0.6)
    M["ground"].diffuse_color = lin((214, 190, 150))
    M["paver"].diffuse_color = lin((184, 160, 132))
    return M
