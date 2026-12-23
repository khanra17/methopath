"""Rifle: material, effects, sounds and meshes for /Game/Temple/Gun."""

import glob
from common import *
import materials as MT, unreal as E

D = paths.GUN
LIB = unreal.TempleImportLibrary


class GG(MT.MG):
    def __init__(s, name, **props):
        s.m, _ = asset(name, "Gun", E.Material, E.MaterialFactoryNew())
        MEL.delete_all_material_expressions(s.m)
        s.x = -300
        s.y = 0
        s.n = 0
        for k, v in props.items():
            s.m.set_editor_property(k, v)


def gun():
    g = GG("M_Gun")
    vc = g.e("VertexColor")
    uv = g.uv(1)
    a = g.tex("T_Noise", g.hlsl("return UV * 5.0;", dict(UV=uv), 2))
    b = g.tex("T_Noise", g.hlsl("return UV * float2(1.7, 42.0);", dict(UV=uv), 2))
    c = g.tex("T_Noise", g.hlsl("return UV * 46.0;", dict(UV=uv), 2))
    rm = g.uv(0)
    ins = lambda: dict(C=vc, K=(vc, "A"), A=(a, "R"), B=(b, "G"), F=(c, "R"), RM=rm)
    g.out(
        g.hlsl(
            """float3 c = lerp(C.rgb / 12.92, pow(max((C.rgb + 0.055) / 1.055, 0.0001), 2.4), step(0.04045, C.rgb));
float wood = smoothstep(0.75, 0.9, K); float cloth = smoothstep(0.25, 0.45, K) * (1 - wood);
c *= lerp(1.0, lerp(0.55, 1.35, B) * lerp(0.85, 1.12, A), wood);
c *= lerp(1.0, lerp(0.62, 1.30, F) * lerp(0.80, 1.15, A), cloth);
c *= lerp(1.0, lerp(0.75, 1.30, A), 1 - max(wood, cloth)); return saturate(c);""",
            ins(),
            3,
            "Colour",
        ),
        "BASE_COLOR",
    )
    g.out(
        g.hlsl(
            "float metal = 1 - smoothstep(0.25, 0.45, K); return saturate(RM.x + metal * ((A - 0.5) * 0.35 + (F - 0.5) * 0.12) + (1 - metal) * (B - 0.5) * 0.15);",
            dict(K=(vc, "A"), A=(a, "R"), B=(b, "G"), F=(c, "R"), RM=rm),
            1,
            "Roughness",
        ),
        "ROUGHNESS",
    )
    g.out(g.hlsl("return RM.y;", dict(RM=rm), 1, "Metal"), "METALLIC")
    g.done()
    g = GG(
        "M_GunFlash",
        shading_model=E.MaterialShadingModel.MSM_UNLIT,
        blend_mode=E.BlendMode.BLEND_ADDITIVE,
        two_sided=True,
    )
    uv = g.uv(0)
    g.out(
        g.hlsl(
            """float2 p = UV * 2 - 1; float r = length(p); float a = atan2(p.y, p.x) + Seed * 6.283;
float star = pow(0.5 + 0.5 * cos(a * 5 + sin(a * 2 + Seed * 9) * 1.2), 3.0); float len = lerp(0.34, 0.95, star) * (0.85 + 0.15 * sin(a * 13 + Seed * 40));
float f = saturate(1 - r / len); float core = exp(-r * r * 26); return (float3(1.0, 0.42, 0.12) * f * f * 9 + float3(1.0, 0.80, 0.50) * core * 26) * Fade * step(r, 0.98);""",
            dict(UV=uv, Seed=g.scalar("Seed", 0.3), Fade=g.scalar("Fade", 1.0)),
            3,
            "Muzzle flash",
        ),
        "EMISSIVE_COLOR",
    )
    g.done()
    g = GG(
        "M_GunPuff",
        shading_model=E.MaterialShadingModel.MSM_UNLIT,
        blend_mode=E.BlendMode.BLEND_TRANSLUCENT,
        two_sided=True,
    )
    uv = g.uv(0)
    n = g.tex(
        "T_Noise", g.hlsl("return UV * 0.45 + Seed * float2(3.7, 5.3);", dict(UV=uv, Seed=g.scalar("Seed", 0.3)), 2)
    )
    g.out(g.vec("Tint", (0.62, 0.54, 0.43)), "EMISSIVE_COLOR")
    g.out(
        g.hlsl(
            "float2 p = UV * 2 - 1; float r = length(p) + (N - 0.5) * 0.75; return saturate(smoothstep(0.95, 0.15, r) * smoothstep(1.0, 0.8, length(p)) * lerp(0.55, 1.0, N) * Fade);",
            dict(UV=uv, N=(n, "R"), Fade=g.scalar("Fade", 1.0)),
            1,
            "Dust",
        ),
        "OPACITY",
    )
    g.done()
    g = GG("M_GunHole", blend_mode=E.BlendMode.BLEND_TRANSLUCENT, material_domain=E.MaterialDomain.MD_DEFERRED_DECAL)
    uv = g.uv(0)
    n = g.tex("T_Noise", g.hlsl("return UV * 0.8;", dict(UV=uv), 2))
    q = dict(UV=uv, N=(n, "R"))
    g.out(
        g.hlsl(
            "float r = length(UV * 2 - 1) + (N - 0.5) * 0.35; return lerp(float3(0.008,0.007,0.006), float3(0.42,0.38,0.33), smoothstep(0.24, 0.36, r));",
            q,
            3,
            "Hole",
        ),
        "BASE_COLOR",
    )
    g.out(
        g.hlsl(
            "float r = length(UV * 2 - 1) + (N - 0.5) * 0.45; return saturate(smoothstep(0.85, 0.40, r) * (r < 0.3 ? 1.0 : 0.75)) * Life;",
            dict(**q, Life=g.e("DecalLifetimeOpacity")),
            1,
            "Edge",
        ),
        "OPACITY",
    )
    g.out(g.e("Constant", r=0.95), "ROUGHNESS")
    g.done()
    ts = []
    for f in glob.glob(D + "S_*.wav"):
        t = E.AssetImportTask()
        t.filename = f
        t.destination_path = G + "Gun"
        t.destination_name = os.path.basename(f)[:-4]
        t.replace_existing = True
        t.automated = True
        t.save = True
        ts.append(t)
    AT.import_asset_tasks(ts)
    log("sounds", [bool(EAL.does_asset_exist(G + "Gun/" + t.destination_name)) for t in ts])
    for n in ("Gun", "GunHands", "GunBolt", "GunShell"):
        m = LIB.import_mesh(D + f"SM_{n}.jtm", f"{G}Gun/SM_{n}", {unreal.Name("gun"): EAL.load_asset(G + "Gun/M_Gun")})
        assert m, n
        EAL.save_loaded_asset(m)
        log("mesh", n, m.get_num_triangles(0), m.get_bounding_box())
