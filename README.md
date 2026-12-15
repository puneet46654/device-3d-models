# Device 3D models

Two devices modelled in Blender to the makers' published dimensions, each with its own GLB file and its own page in a Next.js and Three.js viewer.

| Device | Size | Model | Page |
| --- | --- | --- | --- |
| Advantech MIC-770 fanless industrial PC | 192 × 230 × 77 mm | `web/public/models/mic-770.glb` | `/mic-770` |
| Teltonika RUT956 cellular router | 110 × 100 × 50 mm | `web/public/models/rut956.glb` | `/rut956` |

Live: https://device-3d-models.vercel.app

Both models are in real-world metres. Ports, pins, threads and lettering are geometry, so they stay sharp up close. Serial numbers, IMEI, passwords and the QR pattern on the labels are dummy values.

## Run the site

```
cd web
npm install
npm run dev
```

While the dev server runs, an open page reloads its model whenever the GLB file changes.

## Rebuild the models

Needs Blender 5.3 on Windows (the scripts use Windows fonts).

```
cd blender
blender -b --factory-startup -P mic770.py -- ../web/public/models/mic-770.glb
blender -b --factory-startup -P rut956.py -- ../web/public/models/rut956.glb
```

`kit.py` holds the shared connectors, materials and export code.

Advantech and Teltonika names and logos belong to their owners. This is an independent project, not affiliated with either company.
