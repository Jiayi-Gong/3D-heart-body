# Recipe: a 3D organ from a flat picture, in code

For an AI agent (or a person) with Python and Blender. It is how the heart here was made. The worked example is [`source/build.py`](source/build.py): copy it and change the numbers.

## You need

- Python 3.13 with Blender's own module: `pip install bpy==5.3.1`. No Blender window is needed.
- One clear front view of the organ that you are allowed to use, approved by a clinician.
- A way to look at the pictures you render. Without looking, this does not work.

## Steps

1. **Put a grid over the picture.** Crop to the organ and draw a numbered line every 50 units. Read every position off the grid. Never place a part from memory.
2. **Write the numbers down as data,** at the top of the script:
   - each chamber: its outline, as a list of points
   - each large vessel: points along its middle, each with a half width
   - each small vessel: points along its way, with a width at the start and at the end
   - depth, which a flat picture cannot show: give your best value and mark it ESTIMATE.
3. **Chambers.** Fill each outline with balls that just touch its edge, flatten them a little front to back, then melt them together (Remesh modifier, voxel mode) and smooth. The front keeps its outline and the depth comes out rounded.
4. **Large vessels.** Run a round tube along each line. Vessels that open into one another are melted together, so that they branch. Widen a vessel where it enters the organ, and start it inside the organ.
5. **Small vessels.** Shine a ray from the front at each point to find the surface, and lay the tube there, partly sunk in. Taper it.
6. **Fat and other coverings.** Measure the distance over the surface to the nearest groove, add some noise, and use the result twice: to raise the surface and to choose the colour.
7. **Materials.** This is where it starts to look real:
   - two close shades mixed by noise, never one flat colour
   - fibres: noise stretched along the direction the muscle really runs, winding round the organ
   - a little light passing under the surface (subsurface), a thin wet coat, uneven roughness
   - vessels take on the organ's colour where they join it.
8. **Look, list, fix.** Render small, put the picture beside the reference, write down every difference, fix, repeat. Then turn it at least 50 degrees each way: most faults show only from the side.
9. **Export.** Web files (`.glb`) cannot carry computed colours. Bake the colours on to the points of the surface first, then open the exported file fresh and look at it again.
10. **A clinician checks it** from several angles before anyone else uses it. Agreeing to the flat picture is not agreeing to the depth.

## Fitting it to a real X-ray

1. Trace each vessel as a line down its middle. Give a few points on each and let the line find the darkest way between them.
2. Work out from which side the picture was taken. In a heart X-ray, a catheter on the left of the picture means the camera was on the patient's right.
3. Search for the camera turn, tilt, size and shift at which the model's edge and main artery match the picture.
4. Send a ray from that camera through each traced point. Where it meets the heart is where the vessel goes. An X-ray sees through the heart, so some vessels belong on the far side.
5. Look from that same camera: model and X-ray must line up.

## Faults we met, and the fix

| What we saw | Why | Fix |
|---|---|---|
| The build ran for over four minutes and did not finish | Points were moved one by one while reading the surface, so Blender redid all its sums each time | Read everything, work it out, write once (`foreach_set`). It then took 2.5 seconds |
| Fat smeared into a sheet round the side | Distance was measured on the flat front view | Measure in 3D, from points on the surface |
| Muscle looked like wood | Streaks all ran level | Wind the fibres round the organ's long axis |
| Vessels looked like pipes pushed in | Separate tubes with hard joins | Melt them together, widen the root, blend the colour, pack fat round the join |
| The arm looked stuck on to the body | Two finished solids were pushed together | Describe each part as a distance from its surface, blend the distances, and only then make one skin (`source/body.py`) |
| Fat looked like a string of sausages | An even width and evenly spaced lumps | Several sizes of noise on the edge, lower lumps |

## Rules worth keeping

- Check sizes against published measurements, in code. A body that looked roughly right was wrong in 13 of 22 sizes until it was measured (`check()` in `source/body.py`).

- Preview at about 800 pixels and 20 samples, with the denoiser on. Go large only at the end.
- Keep each part separate and named, so that it can be hidden, coloured or moved.
- Say in the notes which parts are measured and which are estimates.
- Do not use an image generator for the anatomy: it invents vessels.

## Asking an agent to do it

> Read RECIPE.md and source/build.py. Build a 3D [organ] from the attached picture the same way. Put a numbered grid on the picture first and show me the numbers you read. Mark every depth as an estimate. After each render, put it beside the picture and list what differs before you change anything.
