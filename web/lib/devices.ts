export type Device = { slug: string; model: string; name: string; kind: string; size: string; glb: string };

export const mic770: Device = {
  slug: "mic-770",
  model: "MIC-770",
  name: "Advantech MIC-770",
  kind: "Fanless industrial PC",
  size: "192 × 230 × 77 mm",
  glb: "/models/mic-770.glb",
};

export const rut956: Device = {
  slug: "rut956",
  model: "RUT956",
  name: "Teltonika RUT956",
  kind: "Industrial cellular router",
  size: "110 × 100 × 50 mm",
  glb: "/models/rut956.glb",
};
