# My Village in Unreal

My village turned into a game. Walk through the Jirat temple and the lanes of Barail, rebuilt in Unreal Engine 5.9 and Blender from a 360 degree photo and street pictures. For Windows and Android.

![The red temple](Docs/Images/red_temple.jpg)

It is made for exploring: no score, no goals. There is a rifle that can be drawn and put away again (G).

## Download

Get the game from the [latest release](https://github.com/khanra17/my-village-in-unreal/releases/latest).

- **Windows:** extract the zip and start `Windows/JiratTemple.exe`, or `Start in Barail home lanes.bat` for the lanes.
- **Android:** install the `.apk` on a 64 bit phone with Android 8 or newer.

The graphics can be set from Low, for older laptops and phones, to very high.

## Pictures

| | |
|---|---|
| ![The big temple and the open hall](Docs/Images/big_temple.jpg) | ![Inside the hall](Docs/Images/inside_the_hall.jpg) |
| ![Durga temple square in Barail](Docs/Images/durga_temple_square.jpg) | ![A lane between painted houses](Docs/Images/turquoise_house_lane.jpg) |
| ![The river bank](Docs/Images/river_bank.jpg) | ![The lanes from above](Docs/Images/from_above.jpg) |

## Maps

| Map | What it is |
|---|---|
| `Content/Temple/Maps/JiratTemple` | The temple yard. The game starts here. |
| `Content/Temple/Maps/HomeLanes` | The village lanes of Barail |

## Controls

| | |
|---|---|
| Move, look | WASD or arrow keys, mouse |
| Run, jump | Shift, Space |
| Fly like a drone | F, then E or Space for up and Q or Ctrl for down |
| Go to a place | number keys |
| Graphics, places, map | Esc or Tab |
| Hide everything on screen | H |
| Rifle | G to draw or put away, left mouse button to fire, right to aim, R to reload |

A gamepad works too. On a phone the left thumb walks and the right thumb looks around.

## Folders

| Folder | Contents |
|---|---|
| `Source/JiratTemple` | The game: `Player`, `World` (light, plants), `Weapon`, `Settings` (graphics), `UI` |
| `Source/JiratTempleEditor` | Imports the meshes. Only used by the editor. |
| `Source/JiratTempleTests` | Automatic checks. Not part of the finished game. |
| `Content/Temple` | Maps, meshes, materials, textures and the rifle |
| `Config` | Unreal settings |
| `Build` | Icons and Android start pictures |
| `Art` | The Blender files (stored with Git LFS) |
| `Tools` | Scripts to build, test and recreate everything |
| `Docs` | Pictures for this page |

Unreal also makes `Binaries`, `Intermediate`, `Saved` and `DerivedDataCache`, and packaging makes `Builds`. They are not in the repository and can be deleted at any time.

## What you need

- Unreal Engine 5.9
- Visual Studio 2022 or newer with the C++ parts listed in `.vsconfig`
- Git Bash, to run the scripts in `Tools`
- For Android: Android SDK with NDK 27.2.12479018 and CMake 3.22.1, and JDK 17 (set `JAVA_HOME` to it)
- Only to recreate the art: Blender 5.3, and Python packages installed once with `Tools/setup_python.sh`

The scripts look in the usual folders. If something is somewhere else, set `UE_ROOT`, `BLENDER`, `PYTHON`, `ANDROID_HOME` or `NDKROOT` first; see `Tools/env.sh`.

## Open and build

Install [Git LFS](https://git-lfs.com) before you clone, or the Blender files will be missing.

Double-click `JiratTemple.uproject`. If Unreal asks to rebuild the modules, answer yes. The first start is slow because Unreal prepares all shaders again.

```bash
Tools/Build/editor.sh            # compile the C++ code for the editor
Tools/Build/package.sh windows   # finished game in Builds/PC
Tools/Build/package.sh android   # finished app in Builds/Android
```

To start the Windows game in the lanes, use the option `-TempleMap=HomeLanes`.

## Test

```bash
Tools/Test/picture_tour.sh temple 2   # a picture and the frame rate of every place, preset 0 to 4
Tools/Test/walk_test.sh home          # walks through the map and reports where it gets stuck
Tools/Test/gun_test.sh home           # draws, fires, aims and reloads
```

Results go to `Saved/Tests`. Let the graphics chip cool down before you compare frame rates: on the laptop this was made on, a hot chip halves them.

The home walk test reports 6 of 180 goals as not reached. That was already so before the scripts were tidied.

## Change the art

Everything is made by scripts, so change the script and not the `.blend` file: a rebuild overwrites it.

1. Change a script in `Tools/Blender` (`temple`, `home`, `gun`, or `shared` for both maps).
2. `Tools/rebuild_art.sh <stages>` builds the Blender files and exports them to `Intermediate/Art`. Run it without a stage to see the list.
3. Close Unreal, make a copy of `Content`, then run `Tools/import_art.sh temple`, `home` or `gun`. The import overwrites the assets, including changes made by hand in the editor.

`Intermediate/Art` is not in the repository. Before you export or import only a part, run `Tools/rebuild_art.sh all` once.
