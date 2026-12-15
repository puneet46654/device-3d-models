"use client";

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import styles from "./Viewer.module.css";

const SCALE = 10; // GLBs are in real metres; enlarge for comfortable depth and shadow precision

const VIEWS = {
  Overview: [-0.62, 0.62, 1],
  Front: [0, 0.12, 1],
  Rear: [0, 0.12, -1],
  Left: [-1, 0.12, 0],
  Right: [1, 0.12, 0],
  Top: [0, 1, 0.001],
  Underside: [0, -1, 0.001],
} as const;
type ViewName = keyof typeof VIEWS;

type Api = { goTo: (v: ViewName) => void; spin: (on: boolean) => void };

// Vertex colours hold baked ambient occlusion. Three applies them to base colour only, so
// also darken environment reflections, otherwise port interiors glow.
function occludeReflections(mt: THREE.MeshStandardMaterial) {
  mt.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace(
      "#include <aomap_fragment>",
      "#include <aomap_fragment>\n  reflectedLight.indirectSpecular *= vColor.r * vColor.r;\n  reflectedLight.directSpecular *= smoothstep(0.0, 0.5, vColor.r);",
    );
  };
  mt.customProgramCacheKey = () => "ao-reflections";
}

export default function Viewer({ src, label }: { src: string; label: string }) {
  const host = useRef<HTMLDivElement>(null);
  const api = useRef<Api | null>(null);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState<"loading" | "ready" | "missing">("loading");
  const [view, setView] = useState<ViewName | null>("Overview");
  const [spinning, setSpinning] = useState(false);

  useEffect(() => {
    const el = host.current!;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.NeutralToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.autoUpdate = false;
    el.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const pmrem = new THREE.PMREMGenerator(renderer);
    const room = new RoomEnvironment();
    const env = pmrem.fromScene(room, 0.02);
    scene.environment = env.texture;
    scene.environmentIntensity = 0.9;

    const key = new THREE.DirectionalLight(0xffffff, 2.6);
    key.position.set(-2.2, 4.5, 3.2);
    key.castShadow = true;
    key.shadow.mapSize.set(4096, 4096);
    key.shadow.radius = 5;
    key.shadow.bias = -0.0002;
    key.shadow.normalBias = 0.004;
    Object.assign(key.shadow.camera, { left: -2, right: 2, top: 2, bottom: -2, near: 1, far: 12 });
    const rim = new THREE.DirectionalLight(0xffffff, 0.6);
    rim.position.set(3, 2, -3.5);
    const fill = new THREE.DirectionalLight(0xffffff, 0.9); // follows the camera so every side is readable
    scene.add(key, rim, fill);

    const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.ShadowMaterial({ opacity: 0.3 }));
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    const camera = new THREE.PerspectiveCamera(28, 1, 0.02, 60);
    camera.position.set(-3, 3, 5);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.zoomToCursor = true;
    controls.autoRotateSpeed = 1.2;

    let model: THREE.Object3D | null = null;
    const centre = new THREE.Vector3();
    const half = new THREE.Vector3(1, 1, 1);
    let radius = 1;
    let dirty = true;
    let disposed = false;
    let flight: { from: THREE.Vector3; to: THREE.Vector3; tFrom: THREE.Vector3; start: number } | null = null;

    const viewPosition = (v: ViewName) => {
      // Closest distance at which every corner of the bounding box is inside the frame.
      const dir = new THREE.Vector3(...VIEWS[v]).normalize();
      const right = new THREE.Vector3(0, 1, 0).cross(dir).normalize();
      const up = dir.clone().cross(right);
      const tanV = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * 0.74; // room for header and buttons
      const tanH = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * camera.aspect * 0.88;
      let dist = 0;
      for (let i = 0; i < 8; i++) {
        const p = new THREE.Vector3(i & 1 ? half.x : -half.x, i & 2 ? half.y : -half.y, i & 4 ? half.z : -half.z);
        dist = Math.max(dist, p.dot(dir) + Math.max(Math.abs(p.dot(right)) / tanH, Math.abs(p.dot(up)) / tanV));
      }
      return centre.clone().addScaledVector(dir, dist);
    };

    const goTo = (v: ViewName, instant = false) => {
      const to = viewPosition(v);
      if (instant || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        camera.position.copy(to);
        controls.target.copy(centre);
        controls.update();
      } else {
        flight = { from: camera.position.clone(), to, tFrom: controls.target.clone(), start: performance.now() };
      }
      dirty = true;
    };

    api.current = {
      goTo: (v) => goTo(v),
      spin: (on) => {
        controls.autoRotate = on;
        dirty = true;
      },
    };

    controls.addEventListener("change", () => (dirty = true));
    controls.addEventListener("start", () => {
      flight = null;
      setView(null);
    });

    const free = (o: THREE.Object3D) =>
      o.traverse((c) => {
        const m = c as THREE.Mesh;
        if (!m.isMesh) return;
        m.geometry.dispose();
        for (const mt of [m.material].flat() as THREE.MeshStandardMaterial[]) {
          mt.normalMap?.dispose();
          mt.map?.dispose();
          mt.dispose();
        }
      });

    const loader = new GLTFLoader();
    const load = (first: boolean) =>
      loader.load(
        `${src}?v=${first ? "0" : Date.now()}`,
        (g) => {
          if (disposed) return free(g.scene);
          if (model) {
            scene.remove(model);
            free(model);
          }
          const isFirst = !model;
          model = g.scene;
          model.scale.setScalar(SCALE);
          const aniso = renderer.capabilities.getMaxAnisotropy();
          model.traverse((c) => {
            const m = c as THREE.Mesh;
            if (!m.isMesh) return;
            m.castShadow = m.receiveShadow = true;
            const mt = m.material as THREE.MeshStandardMaterial;
            if (mt.normalMap) mt.normalMap.anisotropy = aniso;
            if (mt.vertexColors) occludeReflections(mt);
          });
          const b = new THREE.Box3().setFromObject(model);
          const c = b.getCenter(new THREE.Vector3());
          model.position.sub(new THREE.Vector3(c.x, b.min.y, c.z));
          const s = b.getSize(new THREE.Vector3());
          centre.set(0, s.y / 2, 0);
          half.copy(s).multiplyScalar(0.5);
          radius = s.length() / 2;
          controls.minDistance = radius * 0.25;
          controls.maxDistance = radius * 9;
          scene.add(model);
          renderer.shadowMap.needsUpdate = true;
          if (isFirst) {
            const asked = new URLSearchParams(window.location.search).get("view") as ViewName | null;
            const start = asked && asked in VIEWS ? asked : "Overview";
            setView(start);
            goTo(start, true);
          }
          dirty = true;
          setStatus("ready");
        },
        (e) => e.total && setProgress(Math.round((e.loaded / e.total) * 100)),
        () => !model && setStatus("missing"),
      );
    load(true);

    // Development only: pick up a newly exported GLB without a page refresh.
    let stamp: string | null = null;
    let poll: ReturnType<typeof setInterval> | undefined;
    if (process.env.NODE_ENV === "development") {
      poll = setInterval(async () => {
        try {
          const r = await fetch(src, { method: "HEAD", cache: "no-store" });
          const s = r.ok ? `${r.headers.get("last-modified")}${r.headers.get("content-length")}` : null;
          if (s && s !== stamp) {
            if (stamp !== null || !model) load(false);
            stamp = s;
          }
        } catch {}
      }, 4000);
    }

    const resize = new ResizeObserver(() => {
      const { clientWidth: w, clientHeight: h } = el;
      if (!w || !h) return;
      renderer.setSize(w, h);
      camera.aspect = w / h;
      camera.setViewOffset(w, h, 0, Math.round(h * 0.035), w, h); // keep clear of the view buttons
      camera.updateProjectionMatrix();
      dirty = true;
    });
    resize.observe(el);

    renderer.setAnimationLoop((now) => {
      if (flight) {
        const t = Math.min(1, (now - flight.start) / 900);
        const k = 1 - Math.pow(1 - t, 4);
        const target = flight.tFrom.clone().lerp(centre, k);
        const a = new THREE.Spherical().setFromVector3(flight.from.clone().sub(flight.tFrom));
        const z = new THREE.Spherical().setFromVector3(flight.to.clone().sub(centre));
        let d = z.theta - a.theta;
        d = Math.atan2(Math.sin(d), Math.cos(d));
        const s = new THREE.Spherical(
          THREE.MathUtils.lerp(a.radius, z.radius, k),
          THREE.MathUtils.lerp(a.phi, z.phi, k),
          a.theta + d * k,
        ).makeSafe();
        camera.position.setFromSpherical(s).add(target);
        controls.target.copy(target);
        if (t === 1) flight = null;
        dirty = true;
      }
      controls.update();
      if (dirty) {
        dirty = false;
        fill.position.copy(camera.position);
        renderer.render(scene, camera);
      }
    });

    return () => {
      disposed = true;
      clearInterval(poll);
      resize.disconnect();
      renderer.setAnimationLoop(null);
      controls.dispose();
      if (model) free(model);
      env.dispose();
      room.dispose();
      pmrem.dispose();
      renderer.dispose();
      renderer.domElement.remove();
      api.current = null;
    };
  }, [src]);

  return (
    <section className={styles.viewer} aria-label={`3D model of ${label}`}>
      <div ref={host} className={styles.canvas} />
      {status !== "ready" && (
        <p className={styles.status} role="status">
          {status === "loading" ? `Loading model ${progress ? `${progress}%` : ""}` : "This model is still being built. It will appear here when it is exported."}
        </p>
      )}
      <div className={styles.bar} role="group" aria-label="Camera views">
        {(Object.keys(VIEWS) as ViewName[]).map((v) => (
          <button
            key={v}
            aria-pressed={view === v}
            onClick={() => {
              setView(v);
              api.current?.goTo(v);
            }}
          >
            {v}
          </button>
        ))}
        <button
          className={styles.spin}
          aria-pressed={spinning}
          onClick={() => {
            api.current?.spin(!spinning);
            setSpinning(!spinning);
          }}
        >
          Rotate
        </button>
      </div>
    </section>
  );
}
