/**
 * A one-screen proof that the web app can reach the API. Replaced by real
 * screens in phase 5; useful now to verify the two halves are wired together.
 */
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const HEALTH_URL = API_URL.replace(/\/api\/v1\/?$/, "") + "/health";

export const dynamic = "force-dynamic";

export default async function ApiHealth() {
  let body: string;
  try {
    const res = await fetch(HEALTH_URL, { cache: "no-store" });
    body = JSON.stringify(await res.json(), null, 2);
  } catch {
    body = `Could not reach ${HEALTH_URL}. Is the API running on port 8000?`;
  }

  return (
    <main className="max-w-phone bg-paper min-h-screen w-full px-6 py-8">
      <h1 className="text-lg font-bold">API health</h1>
      <pre className="border-line bg-card mt-3 overflow-x-auto rounded-md border p-3 text-xs">
        {body}
      </pre>
    </main>
  );
}
