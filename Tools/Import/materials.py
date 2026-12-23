"""Textures, master materials and instances."""

import glob, json, math, struct
from common import *

P = json.load(open(paths.MATERIALS))
E = unreal
HM = json.load(open(paths.HOME_MATERIALS))


def home_slot(s):
    return (
        s in ("h_paint", "h_gloss", "h_metal", "ground_home")
        or s in HM
        and (HM[s]["slot"].startswith("pat_") or HM[s]["slot"] == "water")
    )


def srgb(c):
    return tuple((v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in c)


# ------------------------------------------------------------------ textures
def textures():
    TC = E.TextureCompressionSettings
    TG = E.TextureGroup
    L = [
        ("T_SurfMasks", 0, TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 0),
        ("T_SurfN", 0, TC.TC_NORMALMAP, TG.TEXTUREGROUP_WORLD_NORMAL_MAP, 0),
        ("T_SandC", 1, TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 0),
        ("T_SandN", 0, TC.TC_NORMALMAP, TG.TEXTUREGROUP_WORLD_NORMAL_MAP, 0),
        ("T_BarkM", 0, TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 0),
        ("T_BarkN", 0, TC.TC_NORMALMAP, TG.TEXTUREGROUP_WORLD_NORMAL_MAP, 0),
        ("T_Noise", 0, TC.TC_DEFAULT, TG.TEXTUREGROUP_EFFECTS, 0),
        ("T_Clouds", 0, TC.TC_GRAYSCALE, TG.TEXTUREGROUP_WORLD, 0),
        ("T_GroundMask", 0, TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 1),
    ]
    L += [(f"T_Sprig_{k}", 0, TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 1) for k in ("obovate", "lance", "broad")] + [
        (f"T_Sprig_{k}_N", 0, TC.TC_NORMALMAP, TG.TEXTUREGROUP_WORLD_NORMAL_MAP, 1)
        for k in ("obovate", "lance", "broad")
    ]
    L += [
        (f"T_Bake_{k}", 0, TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 1)
        for k in ("Ground", "RedTemple", "NewTemple", "Yard", "Hall")
    ]
    ts = []
    for n, *_ in L:
        t = E.AssetImportTask()
        t.filename = TEX + n + ".png"
        t.destination_path = G + "Textures"
        t.destination_name = n
        t.replace_existing = True
        t.automated = True
        t.save = False
        t.factory = E.TextureFactory()
        ts.append(t)
    AT.import_asset_tasks(ts)
    for n, s, c, g, clamp in L:
        t = EAL.load_asset(G + "Textures/" + n)
        t.set_editor_property("srgb", bool(s))
        t.set_editor_property("compression_settings", c)
        t.set_editor_property("lod_group", g)
        if clamp:
            t.set_editor_property("address_x", E.TextureAddress.TA_CLAMP)
            t.set_editor_property("address_y", E.TextureAddress.TA_CLAMP)
        if n.startswith("T_Sprig") and not n.endswith("_N"):
            t.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            t.set_editor_property("alpha_coverage_thresholds", E.Vector4(0, 0, 0, 0.4))
        if n.endswith("N"):
            t.set_editor_property("flip_green_channel", False)
        if n.startswith("T_Bake"):
            t.set_editor_property("never_stream", True)  # keep the painted shade sharp on every texture setting
            if n != "T_Bake_Ground":
                t.set_editor_property(
                    "mip_gen_settings", E.TextureMipGenSettings.TMGS_NO_MIPMAPS
                )  # no bleeding between charts
        EAL.save_loaded_asset(t)
    log("textures", len(L))


def tex(n):
    return EAL.load_asset(G + "Textures/" + n)


# ------------------------------------------------------------------ graph helper
class MG:
    def __init__(s, name, **props):
        s.m, _ = asset(name, "Materials", E.Material, E.MaterialFactoryNew())
        MEL.delete_all_material_expressions(s.m)
        s.x = -300
        s.y = 0
        s.n = 0
        for k, v in props.items():
            s.m.set_editor_property(k, v)
        if name not in ("M_Sky", "M_Smoke"):
            s.m.set_editor_property("used_with_instanced_static_meshes", True)
            s.m.set_editor_property("used_with_nanite", True)

    def e(s, cls, **k):
        n = MEL.create_material_expression(
            s.m, getattr(E, "MaterialExpression" + cls), -300 - (s.n % 6) * 230, (s.n // 6) * 190
        )
        s.n += 1
        for a, b in k.items():
            n.set_editor_property(a, b)
        return n

    def c(s, a, b, pin="", out=""):
        assert MEL.connect_material_expressions(a, out, b, pin), ("connect", a, out, b, pin)

    def out(s, a, prop, o=""):
        assert MEL.connect_material_property(a, o, getattr(E.MaterialProperty, "MP_" + prop)), prop

    def scalar(s, n, v):
        return s.e("ScalarParameter", parameter_name=n, default_value=v)

    def vec(s, n, v):
        return s.e(
            "VectorParameter",
            parameter_name=n,
            default_value=E.LinearColor(*v, 1) if len(v) == 3 else E.LinearColor(*v),
        )

    def uv(s, i=0, scale=None):
        n = s.e("TextureCoordinate", coordinate_index=i)
        if scale is not None:
            n.set_editor_property("u_tiling", float(scale[0]))
            n.set_editor_property("v_tiling", float(scale[1]))
        return n

    def tex(s, t, uv, param=None, kind="Color", clamp=False):
        ST = E.MaterialSamplerType
        st = dict(
            Color=ST.SAMPLERTYPE_LINEAR_COLOR,
            SRGB=ST.SAMPLERTYPE_COLOR,
            Normal=ST.SAMPLERTYPE_NORMAL,
            Gray=ST.SAMPLERTYPE_LINEAR_GRAYSCALE,
        )[kind]
        n = s.e(
            "TextureSampleParameter2D" if param else "TextureSample",
            texture=tex(t),
            sampler_type=st,
            sampler_source=(
                E.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS
                if clamp
                else E.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS
            ),
        )
        if param:
            n.set_editor_property("parameter_name", param)
        s.c(uv, n, "UVs")
        return n

    def hlsl(s, code, ins, size=3, desc="", extra=()):
        OT = E.CustomMaterialOutputType
        tt = {1: OT.CMOT_FLOAT1, 2: OT.CMOT_FLOAT2, 3: OT.CMOT_FLOAT3, 4: OT.CMOT_FLOAT4}
        n = s.e("Custom", code=code, output_type=tt[size], description=desc or "Temple")
        A = []
        for k in ins:
            q = E.CustomInput()
            q.set_editor_property("input_name", k)
            A.append(q)
        n.set_editor_property("inputs", A)
        if extra:
            X = []
            for k, z in extra:
                q = E.CustomOutput()
                q.set_editor_property("output_name", k)
                q.set_editor_property("output_type", tt[z])
                X.append(q)
            n.set_editor_property("additional_outputs", X)
        for k, v in ins.items():
            if isinstance(v, tuple):
                s.c(v[0], n, k, v[1])
            else:
                s.c(v, n, k)
        return n

    def mpc(s, p):
        return s.e("CollectionParameter", collection=EAL.load_asset(G + "Materials/MPC_Temple"), parameter_name=p)

    def quality(s, default, low):
        q = s.e("QualitySwitch")
        s.c(default, q, "Default")
        s.c(low, q, "Low")
        return q

    def flat(s):
        return s.e("Constant3Vector", constant=E.LinearColor(0, 0, 1, 1))

    def done(s):
        MEL.layout_material_expressions(s.m)
        MEL.recompile_material(s.m)
        EAL.save_loaded_asset(s.m)
        log("material", s.m.get_name())
        return s.m


def collection():
    m, _ = asset("MPC_Temple", "Materials", E.MaterialParameterCollection, E.MaterialParameterCollectionFactoryNew())
    L = []
    for n, v in (("BakedSunStart", 1e6), ("BakedAO", 0.25), ("Wind", 1.0)):
        q = E.CollectionScalarParameter()
        q.set_editor_property("parameter_name", n)
        q.set_editor_property("default_value", v)
        L.append(q)
    m.set_editor_property("scalar_parameters", L)
    EAL.save_loaded_asset(m)


SUN = """float k = saturate((Dist - Start) / 450.0);
// painted-in shade removes only the sun's share of the light, so faces turned away from the sun stay as they are
float ndl = saturate(dot(NW, float3(-0.1018, 0.7242, 0.6820))); float3 amb = float3(0.30, 0.33, 0.40);
float3 sun = lerp(float3(1,1,1), (amb + saturate(Mask) * ndl) / (amb + ndl), k);
"""


def sun_ins(g, mask, leaf=False):
    return dict(
        Mask=mask,
        Dist=g.e("PixelDepth"),
        Start=g.mpc("BakedSunStart"),
        NW=g.e("Constant3Vector", constant=E.LinearColor(-0.06, 0.40, 0.38, 1)) if leaf else g.e("VertexNormalWS"),
    )


def ao_node(g, ao):
    return g.hlsl("return lerp(1.0, saturate(AO), Amount);", dict(AO=ao, Amount=g.mpc("BakedAO")), 1, "Baked occlusion")


def surface():
    g = MG("M_Surface", two_sided=True)
    A, B, D = g.vec("ColorA", (0.5, 0.4, 0.3)), g.vec("ColorB", (0.3, 0.25, 0.2)), g.vec("DustColor", (0.5, 0.45, 0.4))
    m1 = g.tex("T_SurfMasks", g.uv(0, (0.23, 0.23)))
    m2 = g.tex("T_SurfMasks", g.uv(0, (1, 1)))
    m3 = g.tex("T_SurfMasks", g.uv(0, (0.31, 0.155)))
    bk = g.tex("T_Bake_Yard", g.uv(1), "Bake", clamp=True)
    col = g.hlsl(
        SUN
        + """float blot = 0.5 + (Blot - 0.5) * 0.53; float2 fine = float2(0.5 + (Fine.x - 0.5) * 0.65, Fine.y); float streak = 0.5 + (Streak - 0.5) * 0.53; float f = smoothstep(0.42, 0.72, blot) * Stain * 1.6;
float3 c = lerp(A, B, saturate(f));
c = lerp(c, B, saturate((fine.x - 0.35) / 0.35) * 0.22);
c = lerp(c, float3(0.028, 0.0235, 0.018), smoothstep(0.48, 0.70, streak) * StreakAmt * (1.0 - saturate(N.z)));
c = lerp(c, Dust, smoothstep(0.35, 0.95, N.z) * 0.75 * DustAmt);
c *= lerp(0.86, 1.12, fine.y);
c *= lerp(1.0, 0.80 + 0.40 * Tint, TintAmt);
return c * sun;""",
        dict(
            A=A,
            B=B,
            Dust=D,
            Blot=(m1, "R"),
            Fine=g.hlsl("return float2(X, Y);", dict(X=(m2, "G"), Y=(m2, "A")), 2),
            Streak=(m3, "B"),
            Stain=g.scalar("Stain", 0.4),
            StreakAmt=g.scalar("Streak", 0.0),
            DustAmt=g.scalar("Dust", 0.0),
            N=g.e("VertexNormalWS"),
            Tint=(g.e("VertexColor"), "R"),
            TintAmt=g.scalar("PaverTint", 0.0),
            **sun_ins(g, (bk, "G")),
        ),
        3,
        "Weathered plaster",
    )
    g.out(col, "BASE_COLOR")
    nt = g.tex("T_SurfN", g.uv(0, (1, 1)), kind="Normal")
    nn = g.hlsl("return normalize(float3(T.xy * Amt, T.z));", dict(T=nt, Amt=g.scalar("Bump", 0.5)), 3, "Grain")
    g.out(g.quality(nn, g.flat()), "NORMAL")
    g.out(
        g.hlsl("return saturate(R + (Fine - 0.5) * 0.18);", dict(R=g.scalar("Rough", 0.85), Fine=(m2, "A")), 1),
        "ROUGHNESS",
    )
    g.out(g.scalar("Specular", 0.25), "SPECULAR")
    g.out(g.scalar("Metal", 0.0), "METALLIC")
    g.out(g.hlsl("return A * G;", dict(A=A, G=g.scalar("Glow", 0.0)), 3, "Lamp glow"), "EMISSIVE_COLOR")
    g.out(ao_node(g, (bk, "R")), "AMBIENT_OCCLUSION")
    g.done()


def ground():
    g = MG("M_Ground")
    s1 = g.tex("T_SandC", g.uv(0, (0.4, 0.4)), kind="SRGB")
    s2 = g.tex("T_SandC", g.uv(0, (0.083, 0.083)), kind="SRGB")
    mk = g.tex("T_GroundMask", g.uv(1), "Mask", clamp=True)
    bk = g.tex("T_Bake_Ground", g.uv(1), "Bake", clamp=True)
    mm = g.tex("T_SurfMasks", g.uv(0, (0.061, 0.061)))
    far = g.quality(g.hlsl("return dot(C, float3(0.33,0.5,0.17));", dict(C=(s2, "RGB")), 1), g.e("Constant", r=0.43))
    lin = lambda c: "float3(%.4f,%.4f,%.4f)" % srgb(c)
    col = g.hlsl(
        """float2 q = abs(UV - 0.5) * 2.0; float edge = smoothstep(0.90, 1.0, max(q.x, q.y));
float ao = lerp(Bake.x, 0.55, edge); float Mask = lerp(Bake.y, 0.30, edge);
"""
        + SUN
        + """OutAO = lerp(1.0, saturate(ao), AOAmt);
float3 d = Near / float3(0.52, 0.42, 0.265); float lum = dot(Near, float3(0.33,0.5,0.17)) / 0.43;
float m = smoothstep(0.35, 0.68, 0.5 + (Macro - 0.5) * 0.6);
float3 sand = lerp(SandA, SandB, m); float3 grey = lerp(GreyA, GreyB, m);
float3 c = lerp(sand * d, grey * lum, saturate(Masks.g));
c = lerp(c, BaseTone * lum, 0.42);
c *= lerp(0.76, 1.22, saturate(Far / 0.86));
c = lerp(c, lerp(%s, %s, m) * lerp(1.0, lum, 0.5), saturate(Masks.b));
float gm = saturate(Masks.r) * smoothstep(0.30, 0.62, Macro * 0.45 + Height * 0.62);
c = lerp(c, lerp(GrassA, GrassB, Height) * (0.65 + 0.5 * lum), gm);
c = lerp(c, RedSoil * lum, saturate(Masks.a) * 0.9);
return c * sun;"""
        % tuple(lin(x) for x in ((190, 180, 164), (174, 160, 138))),
        dict(
            UV=g.uv(1),
            Bake=g.hlsl("return float2(X,Y);", dict(X=(bk, "R"), Y=(bk, "G")), 2),
            Near=(s1, "RGB"),
            Height=(s1, "A"),
            Far=far,
            Macro=(mm, "R"),
            Masks=(mk, "RGBA"),
            AOAmt=g.mpc("BakedAO"),
            **{
                k: g.vec(k, srgb(c))
                for k, c in (
                    ("SandA", (233, 203, 152)),
                    ("SandB", (214, 180, 130)),
                    ("GreyA", (192, 180, 160)),
                    ("GreyB", (162, 150, 132)),
                    ("GrassA", (116, 112, 62)),
                    ("GrassB", (88, 92, 48)),
                    ("RedSoil", (150, 92, 64)),
                )
            },
            BaseTone=g.vec("BaseTone", (0.262, 0.198, 0.124)),
            NW=g.e("VertexNormalWS"),
            Dist=g.e("PixelDepth"),
            Start=g.mpc("BakedSunStart"),
        ),
        3,
        "Packed earth",
        extra=[("OutAO", 1)],
    )
    g.out(col, "BASE_COLOR")
    g.out(col, "AMBIENT_OCCLUSION", "OutAO")
    n1 = g.tex("T_SandN", g.uv(0, (0.4, 0.4)), kind="Normal")
    g.out(g.quality(n1, g.flat()), "NORMAL")
    g.out(g.e("Constant", r=0.95), "ROUGHNESS")
    g.out(g.e("Constant", r=0.15), "SPECULAR")
    g.done()


def props():
    g = MG("M_Props")
    vc = g.e("VertexColor")
    sm = g.e(
        "ScalarParameter",
        parameter_name="SunHere",
        default_value=1.0,
        use_custom_primitive_data=True,
        primitive_data_index=0,
    )
    g.out(
        g.hlsl(
            SUN
            + "float3 v = C.rgb; float3 c = lerp(v / 12.92, pow(max((v + 0.055) / 1.055, 0.0001), 2.4), step(0.04045, v)); return c * sun;",
            dict(C=vc, **sun_ins(g, sm)),
            3,
            "Painted parts",
        ),
        "BASE_COLOR",
    )
    uv = g.uv(0)
    r = g.e("ComponentMask", r=True, g=False, b=False, a=False)
    m = g.e("ComponentMask", r=False, g=True, b=False, a=False)
    g.c(uv, r)
    g.c(uv, m)
    g.out(r, "ROUGHNESS")
    g.out(m, "METALLIC")
    g.out(ao_node(g, (vc, "A")), "AMBIENT_OCCLUSION")
    g.done()


WIND = """float3 p = WP * 0.01; float t = Time;
float gust = 0.55 + 0.45 * sin(t * 0.43 + p.x * 0.10 + p.y * 0.07);
float3 sway = float3(sin(t * 0.9 + p.x * 0.35 + p.y * 0.2), cos(t * 0.77 + p.y * 0.31), 0.25 * sin(t * 1.3 + p.x * 0.6)) * Flex * Flex * 9.0 * gust;
float3 flut = float3(sin(t * 5.1 + p.x * 9.0 + p.z * 7.0), cos(t * 4.6 + p.y * 9.0), sin(t * 6.3 + (p.x + p.y) * 8.0)) * Tip * 1.5 * gust;
return (sway + flut) * Amount * Scale;"""


def wind(g, flex, tip, scale=1.0):
    g.out(
        g.hlsl(
            WIND,
            dict(
                WP=g.e(
                    "WorldPosition",
                    world_position_shader_offset=E.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS,
                ),
                Time=g.e("Time"),
                Flex=flex,
                Tip=tip,
                Amount=g.mpc("Wind"),
                Scale=g.scalar("WindScale", scale),
            ),
            3,
            "Breeze",
        ),
        "WORLD_POSITION_OFFSET",
    )


def bark():
    g = MG("M_Bark")
    vc = g.e("VertexColor")
    ts = g.scalar("Tiling", 1.0)
    uv = g.e("Multiply")
    g.c(g.uv(0), uv, "A")
    g.c(ts, uv, "B")
    m = g.tex("T_BarkM", uv)
    n = g.tex("T_BarkN", uv, kind="Normal")
    u1 = g.e("ComponentMask", r=True, g=False, b=False, a=False)
    g.c(g.uv(1), u1)
    g.out(
        g.hlsl(
            SUN
            + """float3 c = lerp(B, A, smoothstep(0.22, 0.86, M.r)); c = lerp(c, min(A * 1.45 + 0.02, 1.0), smoothstep(0.62, 0.95, M.g) * 0.35);
c = lerp(c, Moss, smoothstep(0.50, 0.70, M.b) * MossAmt); c *= lerp(0.45, 1.0, smoothstep(0.0, 0.45, M.g)); return c * sun;""",
            dict(
                A=g.vec("ColorA", (0.3, 0.2, 0.1)),
                B=g.vec("ColorB", (0.1, 0.07, 0.05)),
                Moss=g.vec("Moss", srgb((110, 112, 70))),
                MossAmt=g.scalar("MossAmount", 0.0),
                M=m,
                **sun_ins(g, u1),
            ),
            3,
            "Bark",
        ),
        "BASE_COLOR",
    )
    g.out(g.quality(n, g.flat()), "NORMAL")
    g.out(g.e("Constant", r=0.93), "ROUGHNESS")
    g.out(g.e("Constant", r=0.15), "SPECULAR")
    g.out(ao_node(g, (vc, "A")), "AMBIENT_OCCLUSION")
    wind(g, (vc, "B"), g.e("Constant", r=0.0))
    g.done()


def leaf(card):
    g = MG(
        "M_LeafCard" if card else "M_Leaf",
        two_sided=True,
        shading_model=E.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE,
        blend_mode=E.BlendMode.BLEND_MASKED if card else E.BlendMode.BLEND_OPAQUE,
        opacity_mask_clip_value=0.38,
    )
    vc = g.e("VertexColor")
    u1 = g.e("ComponentMask", r=True, g=False, b=False, a=False)
    g.c(g.uv(1), u1)
    if card:
        t = g.tex("T_Sprig_broad", g.uv(0), "Sprig", clamp=True)
        rnd = g.hlsl("return frac(T.r * 0.62 + V * 0.38);", dict(T=t, V=(vc, "R")), 1)
        shade = g.hlsl("return lerp(0.62, 1.22, T.g) * lerp(0.62, 1.0, T.b);", dict(T=t), 1)
        g.out(t, "OPACITY_MASK", "A")
        nn = g.tex("T_Sprig_broad_N", g.uv(0), "SprigNormal", kind="Normal", clamp=True)
        g.out(g.quality(nn, g.flat()), "NORMAL")
    else:
        rnd = (vc, "R")
        shade = g.hlsl(
            "float y = abs(UV.y - 0.5); float mid = exp(-y * y * 9000.0); float vein = 0.5 + 0.5 * sin((UV.x - y * 1.1) * 58.0); return lerp(1.0, 0.86 + 0.42 * mid + 0.14 * vein, Veins);",
            dict(UV=g.uv(0), Veins=g.scalar("Veins", 1.0)),
            1,
        )
    col = g.hlsl(
        SUN
        + """float r = saturate(Rnd); float3 c = r < MidAt ? lerp(C0, C1, r / MidAt) : lerp(C1, C2, (r - MidAt) / max(1.0 - MidAt, 0.01));
c = lerp(c, lerp(c, float3(0.170,0.126,0.042), 0.6), saturate((Inst - 0.25) / 0.75) * 0.75 * Vary);
c = lerp(c, float3(0.0103,0.0212,0.0116), saturate(1.0 - Inst / 0.3) * 0.45 * Vary);
c *= Shade * lerp(0.56, 1.0, saturate(AO)); OutSub = lerp(c, float3(0.300,0.480,0.022), 0.42) * Trans * sun; return c * Gain * lerp(1.0, 1.95, saturate((NoGI - 0.25) * 3.0)) * lerp(1.0, 0.64, saturate((NoGI - 0.5) / 0.15)) * sun;""",
        dict(
            Rnd=rnd,
            C0=g.vec("Color0", (0.02, 0.04, 0.01)),
            C1=g.vec("Color1", (0.05, 0.08, 0.02)),
            C2=g.vec("Color2", (0.1, 0.16, 0.04)),
            MidAt=g.scalar("MidAt", 0.55),
            Inst=g.e("PerInstanceRandom"),
            Vary=g.scalar("InstanceVariation", 0.0),
            Shade=shade,
            AO=(vc, "A"),
            NoGI=g.mpc("BakedAO"),
            Trans=g.scalar("Translucency", 0.8),
            Gain=g.scalar("Gain", 1.0),
            **sun_ins(g, u1, True),
        ),
        3,
        "Leaf colour",
        extra=[("OutSub", 3)],
    )
    g.out(col, "BASE_COLOR")
    g.out(col, "SUBSURFACE_COLOR", "OutSub")
    g.out(g.scalar("Rough", 0.5), "ROUGHNESS")
    g.out(
        g.hlsl(
            "return 0.28 * saturate(AO * 1.3 - 0.3) * lerp(1.0, 0.35, saturate((NoGI - 0.25) * 3.0));",
            dict(AO=(vc, "A"), NoGI=g.mpc("BakedAO")),
            1,
            "Leaf shine",
        ),
        "SPECULAR",
    )
    g.out(ao_node(g, (vc, "A")), "AMBIENT_OCCLUSION")
    wind(g, (vc, "B"), (vc, "G"))
    g.done()


def sky():
    g = MG("M_Sky", shading_model=E.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True)
    az, el = math.radians(188), math.radians(43)
    d = (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
    L = lambda c: "float3(%.4f,%.4f,%.4f)" % srgb(c)
    dr = g.hlsl("return normalize(P - C);", dict(P=g.e("WorldPosition"), C=g.e("CameraPositionWS")), 3)
    uv = g.hlsl(
        "float2 q = D.xy / max(D.z + 0.22, 0.05); return q * 0.105 + float2(Time * 0.0006, 0.0);",
        dict(D=dr, Time=g.e("Time")),
        2,
    )
    cl = g.tex("T_Clouds", uv, kind="Gray")
    g.out(
        g.hlsl(
            """float z = saturate(D.z); float3 a=%s, b=%s, c=%s, d=%s;
float3 s = z < 0.18 ? lerp(a,b,z/0.18) : z < 0.45 ? lerp(b,c,(z-0.18)/0.27) : lerp(c,d,(z-0.45)/0.55);
s = lerp(s, float3(0.98,0.985,1.0), Cloud * smoothstep(0.02,0.30,D.z) * CloudAmt);
float g = smoothstep(0.35, 1.0, dot(D, float3(%.4f,%.4f,%.4f)));
s = lerp(s, float3(1.5,1.42,1.30), g); s += float3(1.0,0.92,0.78) * 14.0 * smoothstep(0.99955, 0.99985, dot(D, float3(%.4f,%.4f,%.4f)));
s = lerp(s, float3(0.34,0.29,0.22), smoothstep(0.0, -0.06, D.z));
return s * Bright;""" % (*[L(c) for c in ((232, 236, 242), (222, 232, 246), (196, 210, 240), (176, 194, 232))], *d, *d),
            dict(D=dr, Cloud=(cl, "R"), CloudAmt=g.scalar("Clouds", 0.75), Bright=g.scalar("Brightness", 1.85)),
            3,
            "Hazy winter sky",
        ),
        "EMISSIVE_COLOR",
    )
    g.done()


def smoke():
    g = MG(
        "M_Smoke",
        shading_model=E.MaterialShadingModel.MSM_UNLIT,
        blend_mode=E.BlendMode.BLEND_TRANSLUCENT,
        two_sided=True,
    )
    uv = g.uv(0)
    a = g.tex(
        "T_Noise",
        g.hlsl("return UV * float2(0.55,0.42) + float2(T * 0.013, T * 0.055);", dict(UV=uv, T=g.e("Time")), 2),
    )
    b = g.tex(
        "T_Noise",
        g.hlsl("return UV * float2(0.9,0.6) + float2(-T * 0.02 + 0.37, T * 0.085);", dict(UV=uv, T=g.e("Time")), 2),
    )
    g.out(g.vec("SmokeColor", (0.66, 0.72, 0.84)), "EMISSIVE_COLOR")
    g.out(
        g.hlsl(
            """float h = saturate(1.0 - UV.y); float drift = (A - 0.45) * 0.30 * h + 0.10 * sin(h * 5.0 - T * 0.35) * h;
float w = lerp(0.035, 0.36, pow(h, 0.75)); float x = (UV.x - 0.5 + drift) / w;
float body = exp(-x * x * 1.6) * smoothstep(0.0, 0.05, h) * pow(saturate(1.0 - h), 1.15);
float wisps = lerp(0.8, smoothstep(0.12, 0.85, A * 0.55 + B * 0.55), smoothstep(0.02, 0.35, h));
float edge = smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);
return saturate(body * wisps * edge * smoothstep(0.05, 0.55, abs(dot(N, V))) * Amt);""",
            dict(
                UV=uv,
                A=(a, "R"),
                B=(b, "G"),
                T=g.e("Time"),
                N=g.e("VertexNormalWS"),
                V=g.e("CameraVectorWS"),
                Amt=g.scalar("Amount", 0.62),
            ),
            1,
            "Drifting smoke",
        ),
        "OPACITY",
    )
    g.done()


def instances(exp=None):
    exp = exp or EXP
    n = 0
    par = {
        k: EAL.load_asset(G + "Materials/" + k)
        for k in ("M_Surface", "M_Props", "M_Bark", "M_Leaf", "M_LeafCard", "M_Ground")
    }

    def mk(name, parent, sc={}, ve={}, te={}):
        nonlocal n
        m, _ = asset(name, "Materials/Instances", E.MaterialInstanceConstant, E.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(m, par[parent])
        for k, v in sc.items():
            MEL.set_material_instance_scalar_parameter_value(m, k, float(v))
        for k, v in ve.items():
            MEL.set_material_instance_vector_parameter_value(m, k, E.LinearColor(*v, 1))
        for k, v in te.items():
            MEL.set_material_instance_texture_parameter_value(m, k, tex(v))
        MEL.update_material_instance(m)
        EAL.save_loaded_asset(m)
        n += 1
        return m

    use = {}
    for f in glob.glob(exp + "SM_*.jtm"):
        b = open(f, "rb").read(200000)
        h = json.loads(b[8 : 8 + struct.unpack("<I", b[4:8])[0]])
        [use.setdefault(s, set()).add(h.get("bake")) for s in h["slots"]]
    kind = dict(
        leaf_near="obovate",
        leaf_right="lance",
        leaf_banyan="broad",
        leaf_dark="broad",
        leaf_mid="lance",
        leaf_teak="broad",
        leaf_round="lance",
    )
    for s, bakes in use.items():
        if s in ("props", "ground") or home_slot(s):
            continue
        base = s[:-5] if s.endswith("_card") else s
        p = P[base]
        if p["t"] in ("paint", "simple"):
            for b in bakes:
                b = b or "Yard"
                q = (
                    p
                    if p["t"] == "paint"
                    else dict(
                        a=p["a"],
                        b=[v * 0.5 + 0.01 for v in p["a"]],
                        stain=0.12,
                        rough=p["rough"],
                        bump=0.12,
                        streak=0,
                        dust=None,
                    )
                )
                mk(
                    f"MI_{s}_{b}",
                    "M_Surface",
                    dict(
                        Stain=q["stain"],
                        Streak=q["streak"],
                        Dust=1.0 if q["dust"] else 0.0,
                        Rough=q["rough"],
                        Bump=min(1.0, q["bump"] * 1.5),
                        PaverTint=q.get("vc", 0),
                        Metal=min(0.85, p.get("metal", 0)),
                        Glow=p.get("glow", 0) * 1.4,
                        Specular=0.5 if p["t"] == "simple" else 0.25,
                    ),
                    dict(ColorA=q["a"], ColorB=q["b"], **({"DustColor": q["dust"]} if q["dust"] else {})),
                    dict(Bake="T_Bake_" + b),
                )
        elif p["t"] == "bark":
            mk(
                "MI_" + s,
                "M_Bark",
                dict(Tiling=min(1.6, p["sc"]), MossAmount=0.5 if p["moss"] else 0.0, WindScale=1.0),
                dict(ColorA=p["a"], ColorB=p["b"], **({"Moss": p["moss"]} if p["moss"] else {})),
            )
        elif p["t"] == "leaf":
            r = p["ramp"]
            mid = r[1] if len(r) == 3 else r[len(r) // 2]
            still = base == "leaf_dry"
            mk(
                "MI_" + s,
                "M_LeafCard" if s.endswith("_card") else "M_Leaf",
                dict(
                    MidAt=mid[0],
                    Rough=p["rough"] + 0.08,
                    Translucency=p["trans"] * 2.0,
                    InstanceVariation=1.0 if p["vary"] else 0.0,
                    WindScale=0.0 if still else (0.35 if base == "grassm" else 1.0),
                    **({} if s.endswith("_card") else dict(Veins=0.0 if base in ("grassm", "leaf_palm") else 1.0)),
                ),
                dict(Color0=r[0][1:], Color1=mid[1:], Color2=r[-1][1:]),
                (
                    dict(Sprig="T_Sprig_" + kind[base], SprigNormal=f"T_Sprig_{kind[base]}_N")
                    if s.endswith("_card")
                    else {}
                ),
            )
    # Nanite draws every modelled leaf, so there the leaf cards hand over to the solid leaf material
    for s in use:
        if s.endswith("_card"):
            m = EAL.load_asset(G + "Materials/Instances/MI_" + s)
            o = E.MaterialOverrideNanite()
            leafm = EAL.load_asset(G + "Materials/Instances/MI_" + s[:-5])
            assert leafm, s
            o.set_editor_property("override_material_editor", leafm)
            m.set_editor_property("nanite_override_material", o)
            MEL.update_material_instance(m)
            EAL.save_loaded_asset(m)
    log("instances", n)


def lookup(slot, bake):
    if home_slot(slot):
        return (
            G
            + "Materials/Instances/MI_"
            + (slot if HM.get(slot, {}).get("slot") == "water" or slot == "ground_home" else f"{slot}_{bake}")
        )
    if slot == "props":
        return G + "Materials/M_Props"
    if slot == "ground":
        return G + "Materials/M_Ground"
    base = slot[:-5] if slot.endswith("_card") else slot
    return (
        G + "Materials/Instances/MI_" + slot + (("_" + (bake or "Yard")) if P[base]["t"] in ("paint", "simple") else "")
    )


def leaves():
    leaf(False)
    leaf(True)


# ================================================================== home lanes


def home_textures():
    """pattern and shade textures of the home lanes"""
    TC = E.TextureCompressionSettings
    TG = E.TextureGroup
    L = []
    for k in ("Brick", "Paver", "Weave", "Thatch", "Slab"):
        L += [
            (f"T_Pat{k}", TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 0),
            (f"T_Pat{k}N", TC.TC_NORMALMAP, TG.TEXTUREGROUP_WORLD_NORMAL_MAP, 0),
        ]
    L += [("T_GroundMask_Home", TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 1)] + [
        (os.path.basename(f)[:-4], TC.TC_DEFAULT, TG.TEXTUREGROUP_WORLD, 1)
        for f in sorted(glob.glob(TEX + "T_Bake_H_*.png"))
    ]
    ts = []
    for n, *_ in L:
        t = E.AssetImportTask()
        t.filename = TEX + n + ".png"
        t.destination_path = G + "Textures"
        t.destination_name = n
        t.replace_existing = True
        t.automated = True
        t.save = False
        t.factory = E.TextureFactory()
        ts.append(t)
    AT.import_asset_tasks(ts)
    for n, c, g, clamp in L:
        t = EAL.load_asset(G + "Textures/" + n)
        assert t, n
        t.set_editor_property("srgb", False)
        t.set_editor_property("compression_settings", c)
        t.set_editor_property("lod_group", g)
        if clamp:
            t.set_editor_property("address_x", E.TextureAddress.TA_CLAMP)
            t.set_editor_property("address_y", E.TextureAddress.TA_CLAMP)
        if n.startswith("T_Bake"):
            t.set_editor_property("never_stream", True)
            if n != "T_Bake_H_Ground":
                t.set_editor_property("mip_gen_settings", E.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        EAL.save_loaded_asset(t)
    log("home textures", len(L))


VCOL = "float3 A = lerp(C.rgb / 12.92, pow(max((C.rgb + 0.055) / 1.055, 0.0001), 2.4), step(0.04045, C.rgb));"


def home_wall():
    """painted walls, joinery and small parts: colour and weathering strength come from the vertices"""
    g = MG("M_HomeWall", two_sided=True)
    vc = g.e("VertexColor")
    m1 = g.tex("T_SurfMasks", g.uv(0, (0.23, 0.23)))
    m2 = g.tex("T_SurfMasks", g.uv(0, (1, 1)))
    m3 = g.tex("T_SurfMasks", g.uv(0, (0.17, 0.24)))
    bk = g.tex("T_Bake_Yard", g.uv(1), "Bake", clamp=True)
    va = g.e("ComponentMask", r=True, g=False, b=False, a=False)
    g.c(vc, va, "", "A")
    col = g.hlsl(
        SUN
        + VCOL
        + """float k8 = floor(Pack * 255.0 + 0.5); float stain = floor(k8 / 16.0) / 15.0; float streakAmt = (k8 - floor(k8 / 16.0) * 16.0) / 15.0;
float3 B = A * 0.56 + 0.006; float blot = 0.5 + (Blot - 0.5) * 0.53; float2 fine = float2(0.5 + (FX - 0.5) * 0.65, FY); float up = saturate(N.z);
float3 c = lerp(A, B, saturate(smoothstep(0.42, 0.72, blot) * stain * 1.6)); c = lerp(c, B, saturate((fine.x - 0.35) / 0.35) * 0.25);
float streak = 0.5 + (Streak - 0.5) * 0.46 + (blot - 0.5) * 0.42; c = lerp(c, float3(0.0252, 0.0222, 0.0176), smoothstep(0.46, 0.74, streak) * saturate(streakAmt) * lerp(1.0, 0.35, up));
float damp = WZ * 0.01 + (0.5 - blot) * 1.6 - 0.10; c = lerp(c, float3(0.089, 0.0612, 0.0368), smoothstep(0.45, -0.55, damp) * min(0.62, 0.25 + stain * 0.5) * smoothstep(0.02, 0.10, stain));
c *= lerp(0.86, 1.12, fine.y); return c * sun;""",
        dict(
            C=(vc, ""),
            Pack=va,
            Blot=(m1, "R"),
            FX=(m2, "G"),
            FY=(m2, "A"),
            Streak=(m3, "B"),
            N=g.e("VertexNormalWS"),
            WZ=g.hlsl("return P.z;", dict(P=g.e("WorldPosition")), 1),
            **sun_ins(g, (bk, "G")),
        ),
        3,
        "Weathered wall paint",
    )
    g.out(col, "BASE_COLOR")
    nt = g.tex("T_SurfN", g.uv(0, (1, 1)), kind="Normal")
    g.out(
        g.quality(
            g.hlsl("return normalize(float3(T.xy * Amt, T.z));", dict(T=nt, Amt=g.scalar("Bump", 0.45)), 3, "Grain"),
            g.flat(),
        ),
        "NORMAL",
    )
    g.out(
        g.hlsl("return saturate(R + (Fine - 0.5) * 0.18);", dict(R=g.scalar("Rough", 0.86), Fine=(m2, "A")), 1),
        "ROUGHNESS",
    )
    g.out(g.scalar("Specular", 0.22), "SPECULAR")
    g.out(g.scalar("Metal", 0.0), "METALLIC")
    g.out(ao_node(g, (bk, "R")), "AMBIENT_OCCLUSION")
    g.done()


def home_pattern():
    """brick, paving, bamboo matting, thatch and cast lane slabs"""
    g = MG("M_HomePattern", two_sided=True)
    uv = g.e("Multiply")
    g.c(g.uv(0), uv, "A")
    g.c(g.scalar("Tiling", 1.0), uv, "B")
    t = g.tex("T_PatBrick", uv, "Pattern")
    n = g.tex("T_PatBrickN", uv, "PatternNormal", kind="Normal")
    m1 = g.tex("T_SurfMasks", g.uv(0, (0.21, 0.21)))
    bk = g.tex("T_Bake_Yard", g.uv(1), "Bake", clamp=True)
    col = g.hlsl(
        SUN
        + """float big = 0.5 + (Big - 0.5) * 0.6; float3 c = lerp(B, A, T.r); c = lerp(c, B * 0.60, smoothstep(0.42, 0.72, big) * 0.5); c = lerp(c, Wear, smoothstep(0.40, 0.66, 0.5 + (Wr - 0.5) * 0.6) * WearAmt); c = lerp(c, Gap, saturate(T.g));
float damp = WZ * 0.01 + (0.5 - big) * 1.6 - 0.10; c = lerp(c, float3(0.089, 0.0612, 0.0368), smoothstep(0.45, -0.55, damp) * 0.38 * Damp); return c * sun;""",
        dict(
            T=(t, "RGBA"),
            A=g.vec("ColorA", (0.3, 0.1, 0.06)),
            B=g.vec("ColorB", (0.2, 0.06, 0.04)),
            Gap=g.vec("Gap", (0.3, 0.25, 0.2)),
            Wear=g.vec("Wear", (0.2, 0.2, 0.2)),
            WearAmt=g.scalar("WearAmount", 0.0),
            Damp=g.scalar("Damp", 1.0),
            Big=(m1, "R"),
            Wr=(m1, "G"),
            WZ=g.hlsl("return P.z;", dict(P=g.e("WorldPosition")), 1),
            **sun_ins(g, (bk, "G")),
        ),
        3,
        "Masonry",
    )
    g.out(col, "BASE_COLOR")
    g.out(
        g.quality(
            g.hlsl("return normalize(float3(T.xy * Amt, T.z));", dict(T=n, Amt=g.scalar("Bump", 1.0)), 3, "Relief"),
            g.flat(),
        ),
        "NORMAL",
    )
    g.out(g.scalar("Rough", 0.92), "ROUGHNESS")
    g.out(g.e("Constant", r=0.18), "SPECULAR")
    g.out(
        g.hlsl("return AO * lerp(1.0, 0.72, saturate(G));", dict(AO=ao_node(g, (bk, "R")), G=(t, "G")), 1),
        "AMBIENT_OCCLUSION",
    )
    g.done()


def home_water():
    """still pond water with small ripples; optional green algae"""
    g = MG("M_HomeWater")
    wp = g.e("WorldPosition")
    tm = g.e("Time")
    U = lambda s, dx, dy: g.hlsl(f"return WP.xy * {s} + float2(T * {dx}, T * {dy});", dict(WP=wp, T=tm), 2)
    a = g.tex("T_SurfN", U(0.0045, 0.006, 0.0035), kind="Normal")
    b = g.tex("T_SurfN", U(0.0021, -0.0032, 0.0041), kind="Normal")
    m = g.tex("T_SurfMasks", U(0.00055, 0, 0))
    g.quality
    al = g.hlsl(
        "float x = 0.5 + (M.r - 0.5) * 0.6 + (M.a - 0.5) * 0.10; return smoothstep(0.40, 0.52, x) * Amt;",
        dict(M=(m, "RGBA"), Amt=g.scalar("Algae", 0.0)),
        1,
        "Algae",
    )
    g.out(
        g.hlsl(
            "return lerp(W, float3(0.200, 0.270, 0.042) * lerp(0.7, 1.15, F), Al);",
            dict(W=g.vec("Water", (0.02, 0.03, 0.02)), Al=al, F=(m, "A")),
            3,
        ),
        "BASE_COLOR",
    )
    g.out(g.hlsl("return lerp(0.07, 0.82, Al);", dict(Al=al), 1), "ROUGHNESS")
    g.out(g.e("Constant", r=0.5), "SPECULAR")
    nn = g.hlsl("float2 q = (A.xy + B.xy) * 0.11; return normalize(float3(q, 1.0));", dict(A=a, B=b), 3, "Ripples")
    g.out(g.quality(nn, g.flat()), "NORMAL")
    g.done()


def home_instances():
    mats_ = {
        k: EAL.load_asset(G + "Materials/" + k) for k in ("M_HomeWall", "M_HomePattern", "M_HomeWater", "M_Ground")
    }
    use = {}
    n = 0
    for f in glob.glob(EXH + "SM_*.jtm"):
        b = open(f, "rb").read(200000)
        h = json.loads(b[8 : 8 + struct.unpack("<I", b[4:8])[0]])
        [use.setdefault(s, set()).add(h.get("bake")) for s in h["slots"]]

    def mk(name, parent, sc={}, ve={}, te={}):
        nonlocal n
        m, _ = asset(name, "Materials/Instances", E.MaterialInstanceConstant, E.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(m, mats_[parent])
        [MEL.set_material_instance_scalar_parameter_value(m, k, float(v)) for k, v in sc.items()]
        [MEL.set_material_instance_vector_parameter_value(m, k, E.LinearColor(*v, 1)) for k, v in ve.items()]
        [MEL.set_material_instance_texture_parameter_value(m, k, tex(v)) for k, v in te.items()]
        MEL.update_material_instance(m)
        EAL.save_loaded_asset(m)
        n += 1

    KW = dict(
        h_paint=dict(Rough=0.86, Specular=0.22, Metal=0, Bump=0.45),
        h_gloss=dict(Rough=0.42, Specular=0.5, Metal=0, Bump=0.15),
        h_metal=dict(Rough=0.45, Specular=0.5, Metal=0.8, Bump=0.12),
    )
    for s, bakes in use.items():
        if not home_slot(s):
            continue
        if s == "ground_home":
            mk(
                "MI_ground_home",
                "M_Ground",
                {},
                dict(
                    SandA=srgb((146, 123, 98)),
                    SandB=srgb((112, 92, 73)),
                    GreyA=srgb((154, 138, 115)),
                    GreyB=srgb((123, 107, 87)),
                    GrassA=srgb((108, 109, 64)),
                    GrassB=srgb((80, 85, 48)),
                    RedSoil=srgb((146, 100, 70)),
                    BaseTone=srgb((122, 106, 87)),
                ),
                dict(Mask="T_GroundMask_Home", Bake="T_Bake_H_Ground"),
            )
            continue
        i = HM.get(s)
        if i and i["slot"] == "water":
            mk("MI_" + s, "M_HomeWater", dict(Algae=i["stain"]), dict(Water=i["c"]))
            continue
        for b in bakes:
            if s in KW:
                mk(f"MI_{s}_{b}", "M_HomeWall", KW[s], {}, dict(Bake="T_Bake_" + b))
            else:
                k = i["slot"][4:]
                mk(
                    f"MI_{s}_{b}",
                    "M_HomePattern",
                    dict(
                        Tiling=1 / i["size"],
                        WearAmount=0.75 if i["wear"] else 0.0,
                        Rough=0.92,
                        Bump=0.6 if k == "Slab" else 1.0,
                        Damp=0.0 if k in ("Slab", "Paver") else 1.0,
                    ),
                    dict(ColorA=i["c"], ColorB=i["c2"], Gap=i["gap"], Wear=i["wear"] or i["c2"]),
                    dict(Pattern="T_Pat" + k, PatternNormal=f"T_Pat{k}N", Bake="T_Bake_" + b),
                )
    log("home instances", n)
    instances(EXH)
