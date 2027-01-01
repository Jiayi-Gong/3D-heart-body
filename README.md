# 3D heart and body

A 3D heart, before and after bypass surgery, with a see-through body, ribs and a heart-lung machine. Made for a patient film about heart bypass surgery, and the code of that film is here too: **[FILM.md](FILM.md) shows how to make it again.**

![The heart from the front](previews/heart-front.png)
![The heart in the see-through chest](previews/heart-in-chest.png)
![The heart in the whole body](previews/heart-in-body.png)
![The heart with both grafts](previews/heart-with-grafts.png)
![The ribs and breastbone](previews/ribs.png)
![The heart-lung machine](previews/heart-lung-machine.png)

**Draft. The anatomy has not yet been checked by a clinician.** For teaching and illustration only, not for diagnosis, planning or measurement.

[![A picture from the film](previews/film.jpg)](film/watch/heart-bypass-film-no-words.mp4)

Watch the film without its words: [finished](film/watch/heart-bypass-film-no-words.mp4) · [rough cut](film/watch/rough-cut-no-words.mp4). Press the download button if GitHub does not play it.

## Files

| File | What it is | Opens in |
|---|---|---|
| `models/heart.glb` | The heart, with its colours | Most 3D programs and web viewers; Blender |
| `models/heart-in-body.glb` | The heart inside the see-through body | The same |
| `models/heart-with-grafts.glb` | The heart after the operation, with both grafts on | Most 3D programs and web viewers; Blender |
| `models/ribs.glb` | Ribs 1 to 10 and the breastbone, in two halves that can be moved apart | The same |
| `models/heart-lung-machine.glb` | A plain, unbranded heart-lung machine | The same |
| `models/heart.blend` | The heart with its full, more detailed surfaces, lights and camera | Blender 5.3 or later |
| `source/` | The code: `build.py` makes the heart, `body.py` the body, `export.py` the files above | Blender 5.3's Python |
| `film/` | The film: scene, captions, sound and the files it uses | See [FILM.md](FILM.md) |

To use one, open it on GitHub and press the download button. In Blender, `.glb` files open with File > Import > glTF 2.0.

Each chamber, heart artery and heart vein is a separate, named part, so it can be hidden, recoloured or moved. The left front artery is `a_lad`. The aorta and its branches are one part, and so is the lung artery.

To make pictures of the heart: `python source/build.py view --out previews --shots front,left,right,back`. To make all the files again: `python source/export.py --out models`

**Want to make another organ?** [RECIPE.md](RECIPE.md) is a short guide for you or an AI agent.

## What to trust, and what not to

- **Front view:** the layout of the chambers, main vessels, right heart artery and veins was placed from an illustrated reference.
- **Left heart arteries:** traced from a real heart X-ray (an angiogram) and wrapped on to this heart, with the narrowing at the width we measured. One X-ray is flat, so how far each artery runs round the heart is an estimate. All of them are drawn 1.3 times wider than the picture's scale gives.
- **Depth, the back, the left atrium and the way of the aorta behind the heart:** estimates.
- **Size:** an estimate. The ventricles are about 11 cm from top to tip.
- **The body:** a plain adult man, 175.6 cm tall. Its proportions follow the averages of 4,082 men in the 2012 US Army survey (ANSUR II), who were younger and fitter than most patients. 19 of the 22 sizes we checked are within 6%; the seat, the top of the thigh and the height of the crotch are 7 to 8% under. Muscle shapes, the face and the heart's place in the chest are estimates.

**Not there yet:** arteries, veins and fat on the back; the ligament between the aorta and the lung artery; a heartbeat.

## The X-ray

It is not kept here as a file, though it is seen at the start of the two films. It is picture `73.png` in the `stenosis/test` part of the ARCADE set, which its makers list as CC0 (free to use):

- the original: [doi.org/10.5281/zenodo.10390295](https://doi.org/10.5281/zenodo.10390295)
- the copy we read: [huggingface.co/datasets/MedOtter/ARCADE](https://huggingface.co/datasets/MedOtter/ARCADE)
- the paper: Popov and others, 2024, [doi.org/10.1038/s41597-023-02871-z](https://doi.org/10.1038/s41597-023-02871-z)

`source/trace_xray.py` traces it. `source/arteries.json` holds the result, as numbers only.

## Licence

[CC BY 4.0](LICENSE): use, change and share everything here, for any purpose, as long as you credit it, link to the licence and say if you changed it.

Suggested credit: "3D heart and body by Jiayi Gong, github.com/Jiayi-Gong/3D-heart-body, CC BY 4.0"
