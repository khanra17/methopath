"""Import meshes and assemble the level."""

import glob, json, math, struct
from common import *
import materials as MT

LIB = unreal.TempleImportLibrary


def head(f):
    b = open(f, "rb").read(200000)
    return json.loads(b[8 : 8 + struct.unpack("<I", b[4:8])[0]])


def meshes(names=None, exp=None):
    done = []
    for f in sorted(glob.glob((exp or EXP) + "SM_*.jtm"), key=os.path.getsize):
        n = os.path.basename(f)[:-4]
        if names and n not in names:
            continue
        h = head(f)
        mats = {unreal.Name(s): unreal.load_asset(MT.lookup(s, h.get("bake"))) for s in h["slots"]}
        bad = [str(k) for k, v in mats.items() if v is None]
        assert not bad, (n, bad)
        fo = (
            "Home"
            if exp
            else (
                "Trees"
                if "Tree_" in n or n[3:] in ("PalmA", "PalmB", "Areca", "Bent_Tree", "Banyan_Trunk", "Surface_Roots")
                else (
                    "Scatter"
                    if n[3:7] in ("Gras", "DryL", "Pebb")
                    else "Vehicles" if n[3:7] in ("Bike", "Moto", "Scoo") else "Site"
                )
            )
        )
        m = LIB.import_mesh(f, f"{G}Meshes/{fo}/{n}", mats)
        assert m, n
        EAL.save_loaded_asset(m)
        done.append(n)
        log("mesh", n, "lods", m.get_num_lods(), [m.get_num_triangles(i) for i in range(m.get_num_lods())])
    return done


def find(n):
    for fo in ("Site", "Trees", "Vehicles", "Scatter", "Home"):
        p = f"{G}Meshes/{fo}/{n}"
        if EAL.does_asset_exist(p):
            return EAL.load_asset(p)
    raise KeyError(n)


def xf(M):
    """Blender 4x4 -> Unreal transform (mirror Y, metres to cm)"""
    sx, sy, sz = [math.sqrt(sum(M[r][c] ** 2 for r in range(3))) for c in range(3)]
    R = [[M[r][c] / (sx, sy, sz)[c] for c in range(3)] for r in range(3)]
    S = (1, -1, 1)
    R = [[R[r][c] * S[r] * S[c] for c in range(3)] for r in range(3)]
    ax = lambda c: unreal.Vector(R[0][c], R[1][c], R[2][c])
    rot = unreal.MathLibrary.make_rotation_from_axes(ax(0), ax(1), ax(2))
    return unreal.Transform(unreal.Vector(M[0][3] * 100, -M[1][3] * 100, M[2][3] * 100), rot, unreal.Vector(sx, sy, sz))


def mesh_actor(m):
    a = LIB.spawn_in_level(unreal.StaticMeshActor, unreal.Transform())
    assert a and m
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.static_mesh_component.set_static_mesh(m)
    return a


def air(spawn, L, sky=80, title=None):
    # --- light, sky, air
    az, el = 188, 43
    s = spawn(unreal.DirectionalLight, (0, 0, 3000), (0, -el, 0), "Sun", "Light and air")
    d = unreal.Vector(
        -math.sin(math.radians(az)) * math.cos(math.radians(el)),
        math.cos(math.radians(az)) * math.cos(math.radians(el)),
        -math.sin(math.radians(el)),
    )
    s.set_actor_rotation(unreal.MathLibrary.make_rot_from_x(d), False)
    c = s.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(
        intensity=9.5,
        light_color=unreal.Color(r=255, g=240, b=218),
        atmosphere_sun_light=False,
        light_source_angle=0.6,
        volumetric_scattering_intensity=0.8,
        enable_light_shaft_bloom=True,
        bloom_scale=0.05,
        bloom_threshold=0.6,
        dynamic_shadow_distance_movable_light=9000.0,
        dynamic_shadow_cascades=4,
        cascade_distribution_exponent=2.2,
        contact_shadow_length=0.02,
    ).items():
        c.set_editor_property(k, v)
    dome = mesh_actor(unreal.load_object(None, "/Engine/EngineSky/SM_SkySphere.SM_SkySphere"))
    dome.set_actor_label("Sky")
    dome.set_folder_path("Light and air")
    dome.set_actor_scale3d(unreal.Vector(sky, sky, sky))
    q = dome.static_mesh_component
    q.set_material(0, EAL.load_asset(G + "Materials/M_Sky"))
    q.set_collision_profile_name("NoCollision")
    q.set_editor_property("cast_shadow", False)
    q.set_editor_property("affect_dynamic_indirect_lighting", False)
    q.set_editor_property("affect_distance_field_lighting", False)
    k = spawn(unreal.SkyLight, (0, 0, 800), label="Sky light", folder="Light and air").light_component
    k.set_mobility(unreal.ComponentMobility.MOVABLE)
    [
        k.set_editor_property(a, b)
        for a, b in dict(
            source_type=unreal.SkyLightSourceType.SLS_CAPTURED_SCENE,
            intensity=0.85,
            lower_hemisphere_is_black=True,
            lower_hemisphere_color=unreal.LinearColor(0.33, 0.27, 0.19, 1),
            sky_distance_threshold=10000.0,
            cubemap_resolution=128,
            real_time_capture=False,
        ).items()
    ]
    fg = spawn(unreal.ExponentialHeightFog, (0, 0, 0), label="Winter haze", folder="Light and air")
    fc = fg.component
    [
        fc.set_editor_property(a, b)
        for a, b in dict(
            fog_density=0.0095,
            fog_height_falloff=0.05,
            fog_max_opacity=0.62,
            start_distance=2000.0,
            enable_volumetric_fog=True,
            volumetric_fog_scattering_distribution=0.55,
            volumetric_fog_distance=6000.0,
            volumetric_fog_extinction_scale=0.45,
            volumetric_fog_albedo=unreal.Color(r=236, g=228, b=214),
        ).items()
    ]
    try:
        fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.62, 0.68, 0.74, 1))
    except Exception:
        fc.set_editor_property("fog_inscattering_color", unreal.LinearColor(0.62, 0.68, 0.74, 1))
    for lab, (x, y, z), I, rad in L["lights"]:
        b = spawn(
            unreal.PointLight, (x * 100, -y * 100, z * 100), label=lab, folder="Light and air"
        ).point_light_component
        b.set_mobility(unreal.ComponentMobility.MOVABLE)
        [
            b.set_editor_property(a, v)
            for a, v in dict(
                intensity=I,
                intensity_units=unreal.LightUnits.CANDELAS,
                light_color=unreal.Color(r=255, g=208, b=142),
                attenuation_radius=rad,
                cast_shadows=False,
                source_radius=12.0,
                max_draw_distance=3500.0,
                max_distance_fade_range=600.0,
            ).items()
        ]
    pp = spawn(unreal.PostProcessVolume, label="Colour grade", folder="Light and air")
    pp.set_editor_property("unbound", True)
    S = pp.settings
    for a, v in dict(
        auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,
        auto_exposure_apply_physical_camera_exposure=False,
        auto_exposure_bias=0.0,
        bloom_intensity=0.35,
        vignette_intensity=0.22,
        lens_flare_intensity=0.0,
        motion_blur_amount=0.0,
        local_exposure_shadow_contrast_scale=0.75,
        local_exposure_highlight_contrast_scale=0.8,
        film_toe=0.5,
        color_contrast=unreal.Vector4(1.0, 1.0, 1.0, 1.0),
        color_saturation=unreal.Vector4(1.0, 1.0, 1.0, 1.0),
    ).items():
        S.set_editor_property(a, v)
        try:
            S.set_editor_property("override_" + a, True)
        except Exception:
            log("no override flag", a)
    pp.set_editor_property("settings", S)
    en = spawn(unreal.TempleEnvironment, label="Graphics link", folder="Light and air")
    en.set_editor_property("parameters", EAL.load_asset(G + "Materials/MPC_Temple"))
    en.set_editor_property("sun", s)
    en.set_editor_property("fog", fg)
    [en.set_editor_property(a, b) for a, b in (title or {}).items()]


def level():
    LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    AS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    path = G + "Maps/JiratTemple"
    if EAL.does_asset_exist(path):
        LS.load_level(path)
        [
            AS.destroy_actor(a)
            for a in AS.get_all_level_actors()
            if not isinstance(a, (unreal.WorldSettings, unreal.Brush))
        ]
    else:
        assert LS.new_level(path, False)
    L = json.load(open(EXP + "layout.json"))
    n = 0

    def spawn(cls, loc=(0, 0, 0), rot=(0, 0, 0), label="", folder=""):
        a = LIB.spawn_in_level(cls, unreal.Transform(unreal.Vector(*loc), unreal.Rotator(*rot)))
        assert a, label
        a.set_actor_label(label)
        a.set_folder_path(folder)
        return a

    def put(mesh, label, folder, t=None, loc=None, prim=None):
        nonlocal n
        a = mesh_actor(find(mesh))
        a.set_actor_label(label)
        a.set_folder_path(folder)
        a.set_actor_transform(t or unreal.Transform(unreal.Vector(*loc)), False, False)
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.STATIC)
        if prim is not None:
            c.set_default_custom_primitive_data_float(0, prim)
        n += 1
        return a

    for f in sorted(glob.glob(EXP + "SM_*.jtm")):
        k = os.path.basename(f)[:-4]
        h = head(f)
        if "origin" in h:
            put(
                k,
                k[3:].replace("_", " "),
                (
                    "Village/Trees"
                    if k in ("SM_Banyan_Trunk", "SM_Surface_Roots", "SM_Bent_Tree")
                    else "Village/Buildings and ground"
                ),
                loc=h["origin"],
            )
    import array

    sun = json.load(open(EXP + "vehicle_sun.json")) if os.path.exists(EXP + "vehicle_sun.json") else {}
    for lab, mesh, M in L["objects"]:
        put(
            "SM_" + mesh,
            lab,
            "Village/Palms" if mesh in ("PalmA", "PalmB", "Areca") else "Village/Bicycles and motorbikes",
            xf(M),
            prim=sun.get(lab, 1.0),
        )
    hero = ("near", "right", "banyan", "lean", "round", "shrub")
    inst = {}
    for lab, mesh, M in L["trees"]:
        if mesh in hero:
            put("SM_Tree_" + mesh, lab, "Village/Trees", xf(M))
        else:
            inst.setdefault(mesh, []).append(xf(M))
    sc = spawn(unreal.TempleScatter, label="Surrounding trees", folder="Village/Trees")
    sg = spawn(unreal.TempleScatter, label="Grass, leaves and pebbles", folder="Village")

    def rec(T):
        q = T.rotation
        t = T.translation
        s = T.scale3d
        return [t.x, t.y, t.z, q.x, q.y, q.z, q.w, s.x, s.y, s.z]

    for k, v in inst.items():
        f = EXP + f"inst_{k}.bin"
        array.array("f", [x for t in v for x in rec(t)]).tofile(open(f, "wb"))
        assert LIB.add_scatter_layer(sc, find("SM_Tree_" + k), 0, 0, f) == len(v)
    tot = 0
    for f in sorted(glob.glob(EXP + "scat_*.bin")):
        _, mesh, lay, step = os.path.basename(f)[:-4].split("_")
        c = LIB.add_scatter_layer(sg, find("SM_" + mesh), int(lay), int(step), f)
        assert c > 0, f
        tot += c
    air(
        spawn,
        L,
        80,
        dict(
            title="Jirat Temple",
            subtitle="A walk in the village",
            other_map="/Game/Temple/Maps/HomeLanes",
            other_map_label="Go to the home lanes in Barail",
        ),
    )
    # --- incense smoke: two crossed upright sheets rising from the tray by the stairs
    SMOKE = L["smoke"]
    for i, yaw in enumerate((35, 125)):
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        q = mesh_actor(unreal.load_object(None, "/Engine/BasicShapes/Plane.Plane"))
        q.set_actor_label(f"Incense smoke {i+1}")
        q.set_folder_path("Village")
        q.set_actor_transform(
            unreal.Transform(
                unreal.Vector(*SMOKE),
                unreal.MathLibrary.make_rotation_from_axes(
                    unreal.Vector(cy, sy, 0), unreal.Vector(0, 0, -1), unreal.Vector(-sy, cy, 0)
                ),
                unreal.Vector(2.4, 2.4, 1.0),
            ),
            False,
            False,
        )
        c = q.static_mesh_component
        c.set_material(0, EAL.load_asset(G + "Materials/M_Smoke"))
        c.set_collision_profile_name("NoCollision")
        [
            c.set_editor_property(k, False)
            for k in ("cast_shadow", "affect_dynamic_indirect_lighting", "affect_distance_field_lighting")
        ]
    # --- visitor start and places
    nm = {
        "CAM 360 - where you stood": "1_Where_you_stood",
        "CAM Red temple": "2_Red_temple",
        "CAM Temple close": "3_Temple_steps",
        "CAM West door": "4_West_door",
        "CAM Open hall": "5_Open_hall",
        "CAM Inside the hall": "6_Inside_the_hall",
        "CAM Big temple": "7_Big_temple",
        "CAM Banyan & bicycles": "8_Old_banyan",
        "CAM Brick path": "9_Brick_path",
        "CAM Gate": "A_Village_gate",
        "CAM Overview": "B_From_above",
    }
    for cn, M, lens in L["cams"]:
        f = unreal.Vector(-M[0][2], M[1][2], -M[2][2])
        r = unreal.MathLibrary.make_rot_from_x(f)
        a = spawn(
            unreal.TargetPoint,
            (M[0][3] * 100, -M[1][3] * 100, M[2][3] * 100 + (8 if "Over" not in cn else 0)),
            label=nm[cn][2:].replace("_", " "),
            folder="Places",
        )
        a.set_actor_rotation(r, False)
        a.set_editor_property("tags", ["Viewpoint", nm[cn]] + (["Aerial"] if "Over" in cn else []))
    spawn(unreal.PlayerStart, (0, 0, 110), (0, 0, -90), "Visitor start", "Places")
    LS.save_current_level()
    log("level: actors", n, "scatter", tot, "trees", {k: len(v) for k, v in inst.items()})
    return n


def home_meshes(names=None):
    return meshes(names, EXH)


def home_level():
    """the lanes where the user grew up"""
    import array, random

    LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    AS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    path = G + "Maps/HomeLanes"
    X = EXH
    if EAL.does_asset_exist(path):
        LS.load_level(path)
        [
            AS.destroy_actor(a)
            for a in AS.get_all_level_actors()
            if not isinstance(a, (unreal.WorldSettings, unreal.Brush))
        ]
    else:
        assert LS.new_level(path, False)
    L = json.load(open(X + "layout.json"))
    n = 0
    rn = random.Random(3)

    def spawn(cls, loc=(0, 0, 0), rot=(0, 0, 0), label="", folder=""):
        a = LIB.spawn_in_level(cls, unreal.Transform(unreal.Vector(*loc), unreal.Rotator(*rot)))
        assert a, label
        a.set_actor_label(label)
        a.set_folder_path(folder)
        return a

    def put(mesh, label, folder, t=None, loc=None, prim=None):
        nonlocal n
        a = mesh_actor(find(mesh))
        a.set_actor_label(label)
        a.set_folder_path(folder)
        a.set_actor_transform(t or unreal.Transform(unreal.Vector(*loc)), False, False)
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.STATIC)
        n += 1
        if prim is not None:
            c.set_default_custom_primitive_data_float(0, prim)
        return a

    for f in sorted(glob.glob(X + "SM_H_*.jtm")):
        k = os.path.basename(f)[:-4]
        h = head(f)
        b = h.get("bake", "")
        a = put(
            k,
            k[5:].replace("_", " "),
            "Barail/"
            + ({"H_Ground": "Ground, lanes and water", "H_White": "Poles and wires"}.get(b) or "Houses " + b[2:]),
            loc=h["origin"],
        )
        if any(MT.HM.get(s, {}).get("slot") == "water" for s in h["slots"]):
            a.static_mesh_component.set_collision_profile_name("NoCollision")
            a.static_mesh_component.set_editor_property("cast_shadow", False)
    inst = {}

    def rec(T):
        q = T.rotation
        t = T.translation
        s = T.scale3d
        return [t.x, t.y, t.z, q.x, q.y, q.z, q.w, s.x, s.y, s.z]

    for lab, mesh, M in L["objects"]:
        if mesh == "Banyan_Trunk":
            put("SM_Banyan_Trunk", lab, "Barail/Trees", xf(M))
        else:
            inst.setdefault(("SM_" + mesh, 0, 0), []).append(xf(M))
    for lab, mesh, M in L["trees"]:
        if mesh == "bush":
            st = rn.choice((0, 1, 1, 2))
            inst.setdefault(("SM_Tree_bush", 5, st), []).append(xf(M))
        elif mesh == "banyan":
            put("SM_Tree_banyan", lab, "Barail/Trees", xf(M))
        else:
            inst.setdefault(("SM_Tree_" + mesh, 0, 0), []).append(xf(M))
    for mesh, M in L["plants"]:
        k = mesh[:-1]
        lay, st = (5, rn.choice((0, 1, 1, 2, 2, 2))) if k in ("Weed", "Taro") else (0, 0)
        inst.setdefault(("SM_" + mesh, lay, st), []).append(xf(M))
    sc = spawn(unreal.TempleScatter, label="Trees and garden plants", folder="Barail/Trees")
    sg = spawn(unreal.TempleScatter, label="Grass, weeds and leaves", folder="Barail/Trees")
    for (k, lay, st), v in inst.items():
        f = X + f"inst_{k}_{lay}_{st}.bin"
        array.array("f", [x for t in v for x in rec(t)]).tofile(open(f, "wb"))
        assert LIB.add_scatter_layer(sg if lay else sc, find(k), lay, st, f) == len(v)
    tot = 0
    for f in sorted(glob.glob(X + "scat_*.bin")):
        _, mesh, lay, step = os.path.basename(f)[:-4].split("_")
        c = LIB.add_scatter_layer(sg, find("SM_" + mesh), int(lay), int(step), f)
        assert c > 0, f
        tot += c
    air(
        spawn,
        dict(lights=[]),
        110,
        dict(
            title="Barail",
            subtitle="The lanes where you grew up",
            other_map="/Game/Temple/Maps/JiratTemple",
            other_map_label="Go to the Jirat temple",
            max_fly_radius=9800.0,
            max_fly_height=6000.0,
            centre=unreal.Vector2D(200.0, -2300.0),
        ),
    )
    for cn, M, lens in sorted(L["cams"]):
        nm = cn[4:]
        tag = nm[0] + "_" + nm[2:].replace(" ", "_")
        f = unreal.Vector(-M[0][2], M[1][2], -M[2][2])
        r = unreal.MathLibrary.make_rot_from_x(f)
        a = spawn(unreal.TargetPoint, (M[0][3] * 100, -M[1][3] * 100, M[2][3] * 100 + 8), label=nm[2:], folder="Places")
        a.set_actor_rotation(r, False)
        a.set_editor_property("tags", ["Viewpoint", tag] + (["Aerial"] if "above" in cn else []))
    c0 = sorted(L["cams"])[0][1]
    spawn(unreal.PlayerStart, (c0[0][3] * 100, -c0[1][3] * 100, 110), (0, 0, -90), "Visitor start", "Places")
    LS.save_current_level()
    log("home level: actors", n, "scatter", tot, "instanced", {k[0] + str(k[2]): len(v) for k, v in inst.items()})
    return n
