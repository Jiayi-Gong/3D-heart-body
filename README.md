# 3D heart and body

A 3D heart, before bypass surgery, and a see-through body to show it in. Made for patient education films.

![The heart from the front](previews/heart-front.png)
![The heart in the see-through body](previews/heart-in-body.png)

**Draft. The anatomy has not yet been checked by a clinician.** For teaching and illustration only, not for diagnosis, planning or measurement.

## Files

| File | What it is | Opens in |
|---|---|---|
| `models/heart.glb` | The heart, with its colours | Most 3D programs and web viewers; Blender |
| `models/heart-in-body.glb` | The heart inside the see-through body | The same |
| `models/heart.blend` | The heart with its full, more detailed surfaces, lights and camera | Blender 5.3 or later |
| `source/build.py` | The code that makes the heart | Blender 5.3's Python |

To use one, open it on GitHub and press the download button. In Blender, `.glb` files open with File > Import > glTF 2.0.

Each chamber, heart artery and heart vein is a separate, named part, so it can be hidden, recoloured or moved. The left front artery is `a_lad`. The aorta and its branches are one part, and so is the lung artery.

To make the heart again: `python source/build.py view --out previews --shots front,left,right,back`

**Want to make another organ?** [RECIPE.md](RECIPE.md) is a short guide for you or an AI agent.

## What to trust, and what not to

- **Front view:** the layout of the chambers, main vessels, heart arteries and veins was placed from an illustrated reference.
- **Depth, the back, the left atrium and the way of the aorta behind the heart:** estimates.
- **Size:** an estimate. The ventricles are about 11 cm from top to tip.
- **The body:** a plain figure, cut off below the waist, with one arm. The heart's place and size in it were set by eye.

**Not there yet:** arteries, veins and fat on the back; the ligament between the aorta and the lung artery; a narrowed artery; a heartbeat; grafts; the legs and second arm.
