"""Shared by all import steps. Runs inside the Unreal editor."""

import os, sys, unreal

sys.path.insert(0, os.path.abspath(unreal.Paths.project_dir()) + "/Tools")
import paths

EXP = paths.TEMPLE
EXH = paths.HOME
TEX = paths.TEXTURES
G = "/Game/Temple/"
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary


def log(*a):
    unreal.log("TEMPLE " + " ".join(str(x) for x in a))


def asset(name, folder, cls, factory):
    p = f"{G}{folder}/{name}"
    if EAL.does_asset_exist(p):
        return EAL.load_asset(p), False
    return AT.create_asset(name, G + folder, cls, factory), True
