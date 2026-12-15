import Link from "next/link";
import { mic770, rut956 } from "@/lib/devices";

export default function Home() {
  return (
    <main className="home">
      <h1>Device models</h1>
      <ul>
        {[mic770, rut956].map((d) => (
          <li key={d.slug}>
            <Link href={`/${d.slug}`}>
              <strong>{d.name}</strong>
              <span>{d.kind}</span>
              <span>{d.size}</span>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
