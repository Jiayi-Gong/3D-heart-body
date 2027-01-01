# How to make the heart bypass film again

A 3-minute film in one continuous camera move: a real heart X-ray turns into a 3D heart, a glass body, the operation and its risks. Everything is drawn by
code from the models in this repo, apart from one short clip that an AI video model made.

**Not here, because they are not ours to give:**

- **The spoken words.** They come from another clip- the current project was an alternative take using 3D assets, [What happens in heart bypass surgery?](https://www.youtube.com/watch?v=B6lP5Iwesfg). `film/times.json` has the time of each of the 41 lines with the text left blank. Seek permission frok original creator on wording.
- **The X-ray.** See "The X-ray" in the [README](README.md) for the link. Save it as `xray.png`, 512 x 512.

## Watch it

| File | What it is |
|---|---|
| [`film/watch/heart-bypass-film-no-words.mp4`](film/watch/heart-bypass-film-no-words.mp4) | The finished film, 3 min 8 s, 1920 x 1080 |
| [`film/watch/rough-cut-no-words.mp4`](film/watch/rough-cut-no-words.mp4) | The rough cut it grew from, with simple shapes and flat colours. Every movement was settled here before the detailed models were made |

Both have pictures, music and sounds only: no voice, captions or labels. The X-ray at the start is the ARCADE picture named in the README.
`film/sound/clean_film.py` makes films like these.

## You need

- Blender 5.3's Python: `pip install bpy==5.3.1` (Python 3.13), and `numpy`, `pillow`, `scipy`, `soundfile`
- ffmpeg
- A graphics card. On one RTX 4090, the whole film took about 2 hours at 1920 x 1080. On an ordinary computer a close-up can take a minute a picture, so try single pictures first.

## Steps

Run these from the repo's folder. `work/` is any empty folder.

1. **Try one picture:** `python film/scene.py --xray xray.png --out work/film --size 960 --at 103`. `--at` is a time in seconds, and several can be given with commas. The first run also makes the bent-over figure and keeps it in `work/`, which takes a few minutes.
2. **The film's pictures:** `python film/scene.py --xray xray.png --out work/film --size 1920 --samples 48 --fps 24 --jpg`. Add `--first` and `--last` to do it in parts, or `--part 0/3`, `1/3` and `2/3` to run three at once. It skips pictures that are already there.
3. **The fine steps of the figure bending over:** `python film/whole_poses.py work/figure-in-pain-fine.npz 0/1`, then the same with `join` in place of `0/1`.
4. **The glass figure from head to foot:** `python film/scene.py --whole --xray xray.png --out work/whole --size 1920 --samples 48 --jpg`.
5. **The real man's clip as pictures:** `mkdir work/man` and `ffmpeg -i film/assets/glass-to-real.mp4 work/man/%03d.png`.
6. **Join the two:** `python film/with_person.py work/film work/whole work/whole work/man work/joined`.
7. **Put your words in** `film/times.json`, then the labels and captions: `python film/letter.py work/joined work/silent.mp4 --fps 24 --final`.
8. **Sounds:** `python film/sound/mix_sfx.py film/assets work/silent.mp4 work/sounds.mp4 --person`.
9. **Voice:** record your words as one sound file timed to the film (`film/sound/place_voice.py` shows how we cut and placed ours), then `python film/sound/mix_voice.py voice.wav work/sounds.mp4 work/voiced.mp4`.
10. **Music:** `bash film/sound/shape_music.sh film/assets/music.mp3 film/assets/music.mp3 work`, then `python film/sound/mix_music.py work/lyria-shaped.wav voice.wav work/voiced.mp4 work/final.mp4 --breathe`.

Film times after 42 seconds are 3 seconds later than the times `scene.py` uses, because the real man's part is longer than the one it replaces.

## What each file does

| File | What it does |
|---|---|
| `film/scene.py` | The whole film: camera, light, movement and timing |
| `film/props.py`, `film/join.py` | Where the grafts, ribs and machine go; the join, stitches and clamp |
| `film/whole_poses.py`, `film/pack_poses.py` | The figure bending over in 49 steps; a small file of it, to send to another computer |
| `film/with_person.py` | Fits the real man into the film |
| `film/letter.py` | Labels and captions |
| `film/sound/` | Makes the camera sounds and heartbeat, and mixes the sound |
| `source/chest-3d/`, `source/heart-lung-machine-3d/` | The ribs and the machine. `build.py check` tests the shape, `build.py view` draws it |
| `source/export_film_models.py` | Makes the `.glb` files of the ribs, the machine and the heart with grafts |

## Made with AI, or not

- **Made by AI models:** `real-man-standing.png`, `glass-to-real.mp4` and `music.mp3`. The man is not a real person. Google marks the music with a sound watermark that cannot be heard.
- **Made by our own code:** every other picture, and the camera sounds and heartbeat. The code itself was written with an AI assistant.

The still (Nano Banana 3, from `glass-man-first-frame.png`):

> Turn the pale blue glass figure in image 1 into a real living man, photographed in the same spot. He is a European New Zealander in his early sixties with fair, lightly weathered skin, thinning short grey hair, a lined, ordinary face and a clean-shaven chin, looking calm and neutral with his mouth closed. He wears a plain soft-blue cotton shirt with long sleeves and an open collar, plain dark charcoal trousers and simple dark brown leather lace-up shoes. The clothes sit close to the outline of the figure, with natural folds in the cotton. The heart inside the figure's chest is gone. Fill that area with the plain opaque front of the blue shirt. No part of him is see-through. Both hands are empty, open and relaxed at his sides, each with exactly five natural fingers including the thumb, skin visible from the shirt cuffs down. Keep his standing pose, the slight turn of his body, the angle of his head, both arms hanging a little away from his body, the position of both feet, his height and his place in the frame the same as the figure in image 1. Keep the camera position, the framing, the empty space on both sides and the plain dark slate background unchanged, with no floor line. His whole body is in frame, from the top of his hair to the soles of both shoes. Soft, even studio light from the front left, matching the highlights on the figure in image 1, with a gentle edge of light along his shoulders so the dark trousers and shoes stand clear of the background. Photoreal full-length portrait photograph, natural skin texture, sharp focus from head to shoes. No text, no logos, no other objects.

The clip (Gemini Omni Flash 1.2, editing an 8-second clip of our glass figure, with the still as the reference):

> Gradually turn the glass man into the man in the reference image, in one smooth change that climbs from his feet to his head: shoes first, then trousers, shirt and hands, and last his face and hair. Below the rising edge he is real; above it he is still glass. He is fully real by three and a half seconds, before he bends over, with the shirt covering the heart. He stays this same man to the end, in quiet pain, mouth closed. Keep everything else the same.

The music (Lyria 4):

> A 188-second contemporary ambient piano instrumental to sit under a calm female narrator in a patient information film about heart surgery, 69 BPM in C major. Soft felt piano, played sparsely in the low and middle range, and quiet sustained string and pad notes. The piano carries slow, simple chords with long spaces between them, and no lead melody. Warm, steady and reassuring, at one even, low volume throughout, closing on a soft final C major chord. No drums, no percussion, no pulse. Close, natural recording, gentle highs. Instrumental only, no vocals. [0:00 - 0:37] Opening: felt piano alone, single soft chords [0:37 - 0:49] Stillness: the piano stops, leaving one very faint held low note [0:49 - 1:19] Return: the same sparse felt piano as the opening, alone [1:19 - 2:30] Held notes: quiet sustained strings join under the piano and stay level [2:30 - 3:02] Plain: the strings leave, only a few quiet neutral piano chords, neither bright nor sad [3:02 - 3:08] Close: one warm C major piano chord with a soft held note, fading to silence

## What is simplified

- **The machine:** blood goes from the reservoir straight to the oxygenator. In life it passes through the main pump first. Every size is an estimate from photographs.
- **The ribs:** shapes are read off Gray's Anatomy (1918, public domain). Width, depth and tilt are estimates. Ribs 11 and 12 and the spine are left out.
- **The grafts:** green and blue are a colour code, not nature. Their routes are estimates.
- **The figure** stands upright through the operation. In theatre the patient lies flat.
