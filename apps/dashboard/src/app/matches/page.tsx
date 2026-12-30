"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { JobMatch, Paginated } from "@/types";
import { Badge, Card, EmptyState, ErrorBox, Loading, ScoreBar } from "@/components/shared/ui";

export default function MatchesPage() {
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.get<Paginated<JobMatch>>("/jobs/matches?page_size=100");
      setMatches(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load matches");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <Loading label="Loading job matches…" />;
  if (error) return <ErrorBox message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">Job Matches</h1>
        <p className="mt-1 text-sm text-zinc-500">Explainable compatibility scores generated from your verified profile and job requirements.</p>
      </div>
      {matches.length === 0 ? (
        <EmptyState title="No matches yet" description="Create your profile and add or import jobs to generate compatibility scores." action={<Link href="/jobs" className="rounded-lg bg-zinc-950 px-4 py-2 text-sm font-medium text-white">Discover jobs</Link>} />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {matches.map((match) => (
            <Card key={match.id} className="p-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <Link href={`/jobs/${match.job_id}`} className="text-lg font-semibold text-zinc-900 hover:underline">{match.job?.title ?? `Job #${match.job_id}`}</Link>
                  <p className="mt-1 text-sm text-zinc-500">{match.job?.company_name}{match.job?.location ? ` • ${match.job.location}` : ""}</p>
                </div>
                <Badge tone={match.overall_score >= 80 ? "green" : match.overall_score >= 60 ? "amber" : "zinc"}>{Math.round(match.overall_score)}</Badge>
              </div>
              <div className="mt-4 space-y-3">
                <ScoreBar value={match.skill_score} label="Skills" />
                <ScoreBar value={match.eligibility_score} label="Eligibility" />
                <ScoreBar value={match.suitability_score} label="Suitability" />
              </div>
              <p className="mt-4 text-sm text-zinc-600">{match.explanation}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                {match.missing_required_skills.slice(0, 5).map((skill) => <Badge key={skill} tone="red">Missing: {skill}</Badge>)}
                {match.matched_skills.slice(0, 5).map((skill) => <Badge key={skill} tone="green">{skill}</Badge>)}
              </div>
            </Card>
          ))}
        </div>
      )}
      <p className="text-sm text-zinc-500">{total} match{total === 1 ? "" : "es"} stored.</p>
    </div>
  );
}
