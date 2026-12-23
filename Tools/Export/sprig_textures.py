"""Turns the rendered leaf sprigs into textures without dark edges, and measures how much of a card is leaf."""

import json, os, sys, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

F = {}
for k in ("obovate", "lance", "broad"):
    a = np.asarray(Image.open(paths.TEXTURES + f"raw_{k}_pack.png").convert("RGBA")).astype(float) / 255
    n = np.asarray(Image.open(paths.TEXTURES + f"raw_{k}_nor.png").convert("RGBA")).astype(float) / 255
    A = a[..., 3]
    F[k] = float((A > 0.5).mean())
    i = edt(A < 0.98, return_distances=False, return_indices=True)
    c = a[..., :3][tuple(i)]
    m = n[..., :3][tuple(i)] * 2 - 1
    m *= np.sign(m[..., 2:] + 1e-9)
    m[..., 1] *= -1
    m /= np.maximum(np.linalg.norm(m, axis=-1, keepdims=True), 1e-6)
    Image.fromarray((np.dstack([c, A]) * 255 + 0.5).astype("u1")).save(paths.TEXTURES + f"T_Sprig_{k}.png")
    Image.fromarray(((m * 0.5 + 0.5) * 255 + 0.5).astype("u1")).save(paths.TEXTURES + f"T_Sprig_{k}_N.png")
json.dump(F, open(paths.TEXTURES + "sprig_fill.json", "w"))
print(F)
