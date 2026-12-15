import type { Metadata } from "next";
import DevicePage from "@/components/DevicePage";
import { mic770, rut956 } from "@/lib/devices";

export const metadata: Metadata = { title: "Advantech MIC-770 in 3D" };

export default function Page() {
  return <DevicePage device={mic770} other={rut956} />;
}
