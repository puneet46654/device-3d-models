import type { Metadata } from "next";
import DevicePage from "@/components/DevicePage";
import { mic770, rut956 } from "@/lib/devices";

export const metadata: Metadata = { title: "Teltonika RUT956 in 3D" };

export default function Page() {
  return <DevicePage device={rut956} other={mic770} />;
}
