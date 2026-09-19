type HealthResponse = {
  status: string;
  service: string;
};

type Job = {
  id: number;
  title: string;
  company: string;
  location?: string;
  score?: number;
};

async function getApiHealth(): Promise<HealthResponse | null> {
  try {
    const response = await fetch("http://127.0.0.1:8000/health", {
      cache: "no-store",
    });

    if (!response.ok) {
      return null;
    }

    return response.json();
  } catch {
    return null;
  }
}

async function getJobs(): Promise<Job[] | null> {
  try {
    const response = await fetch("http://127.0.0.1:8000/jobs", {
      cache: "no-store",
    });
    if (!response.ok) return null;
    return response.json();
  } catch {
    return null;
  }
}

export default async function Home() {
  const health = await getApiHealth();
  const jobs = await getJobs();
  const isOnline = health?.status === "healthy";

  return (
    <main className="flex min-h-screen items-center justify-center bg-zinc-950 text-zinc-100">
      <section className="w-full max-w-2xl rounded-2xl border border-zinc-800 bg-zinc-900 p-8 shadow-xl">
        <p className="mb-2 text-sm font-medium uppercase tracking-widest text-zinc-400">
          CareerOS
        </p>

        <h1 className="text-4xl font-semibold tracking-tight">
          Career Intelligence Platform
        </h1>

        <p className="mt-4 text-zinc-400">
          Local-first job discovery, resume intelligence and application
          management.
        </p>

        <div className="mt-8 flex items-center justify-between rounded-xl border border-zinc-800 bg-zinc-950 p-4">
          <div>
            <p className="font-medium">API status</p>
            <p className="text-sm text-zinc-500">
              {health?.service ?? "careeros-api"}
            </p>
          </div>

          <span
            className={`rounded-full px-3 py-1 text-sm font-medium ${
              isOnline
                ? "bg-emerald-950 text-emerald-400"
                : "bg-red-950 text-red-400"
            }`}
          >
            {isOnline ? "Online" : "Offline"}
          </span>
        </div>

        <section className="mt-6">
          <h2 className="text-lg font-medium">Suggested matches</h2>
          <p className="text-sm text-zinc-500">Jobs discovered by CareerOS</p>

          <div className="mt-4 space-y-3">
            {jobs && jobs.length > 0 ? (
              jobs.map((job) => (
                <div
                  key={job.id}
                  className="flex items-center justify-between rounded-md border border-zinc-800 bg-zinc-950 p-3"
                >
                  <div>
                    <p className="font-medium">{job.title}</p>
                    <p className="text-sm text-zinc-500">{job.company}</p>
                    {job.location && (
                      <p className="text-xs text-zinc-400">{job.location}</p>
                    )}
                  </div>
                  <div className="text-right">
                    {typeof job.score === "number" && (
                      <p className="text-sm text-emerald-400">{(job.score * 100).toFixed(0)}%</p>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <p className="text-sm text-zinc-500">No jobs available</p>
            )}
          </div>
        </section>
      </section>
    </main>
  );
}