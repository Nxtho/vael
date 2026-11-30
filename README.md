# Vael

A scroll-through cartoon site about a sword with a gem in it. The camera flies through a 3D toon valley as you scroll: birds flap past, the windmill turns, the flag waves, grass and trees sway in the wind, and the sky goes from sunset to night. You can engrave your name on the blade.

Plain HTML with three.js from a CDN. No build step.

## Run it

Any static server works, for example:

```
python -m http.server
```

Then open http://localhost:8000. GitHub Pages works too (Settings > Pages > Deploy from branch > main).

## The sword

The model is built by a Blender script so it can be changed and rebuilt:

```
blender --background --python blender/build_sword.py -- .
python blender/glb2json.py toon_sword.glb sword.json
```

It's exported as glTF JSON (`sword.json`) rather than .glb so it can be hosted anywhere that serves JSON. The site turns the Blender materials into toon shading and adds the ink outlines live.

## Animated props

`blender/build_animations.py` builds the bird (wing flap), windmill (blade spin) and flag (shape key wave) and exports each with its animation:

```
blender --background --python blender/build_animations.py -- .
python blender/glb2json.py bird.glb bird.json   # same for windmill and flag
```

`world.js` loads them, swaps the materials for toon shading, adds ink outlines and plays the clips.
