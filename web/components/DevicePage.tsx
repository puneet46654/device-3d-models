import Link from "next/link";
import Viewer from "./Viewer";
import type { Device } from "@/lib/devices";

export default function DevicePage({ device, other }: { device: Device; other: Device }) {
  return (
    <main className="device">
      <header>
        <div>
          <h1>{device.name}</h1>
          <p>
            {device.kind}, {device.size}
          </p>
        </div>
        <nav>
          <Link href="/">All devices</Link>
          <Link href={`/${other.slug}`}>{other.model}</Link>
          <a href={device.glb} download>
            Download GLB
          </a>
        </nav>
      </header>
      <Viewer src={device.glb} label={device.name} />
    </main>
  );
}
