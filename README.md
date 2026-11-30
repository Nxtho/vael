# Vael

A scroll-through cartoon site about a sword with a gem in it. The sky goes from sunset to night as you scroll, the sword spins and zooms with each section, and you can engrave your name on the blade.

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
