"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { AIStatus, AnalyticsOverview, Profile } from "@/types";
import { Badge, Card, CardHeader, EmptyState, ErrorBox, Loading, ScoreBar, Stat } from "@/components/shared/ui";

export default function DashboardPage() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [ai, setAi] = useState<AIStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [overviewData, profileData, aiData] = await Promise.all([
        api.get<AnalyticsOverview>("/analytics/overview"),
        api.get<Profile>("/profile"),
        api.get<AIStatus>("/ai/status").catch(() => null),
      ]);
      setOverview(overviewData);
      setProfile(profileData);
      setAi(aiData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <Loading label="Loading CareerOS overview…" />;
  if (error) return <ErrorBox message={error} onRetry={load} />;

  const metrics = overview?.metrics;
  const profileComplete = Boolean(profile?.full_name || profile?.headline || (profile?.skills?.length ?? 0) > 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <h1 className="text-2xl font-semibold text-zinc-900">Career Overview</h1>
          <p className="mt-1 text-sm text-zinc-500">Evidence-based pipeline health for your job search.</p>
        </div>
        <div className="flex gap-2">
          <Link href="/jobs" className="rounded-lg bg-zinc-950 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800">Discover jobs</Link>
          <Link href="/profile" className="rounded-lg border border-zinc-300 bg-white px-4 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-50">Edit profile</Link>
        </div>
      </div>

      {!profileComplete ? (
        <EmptyState
          title="Complete your career profile"
          description="Matching, resume analysis, and recommendations become accurate once your verified profile exists."
          action={<Link href="/profile" className="rounded-lg bg-zinc-950 px-4 py-2 text-sm font-medium text-white">Set up profile</Link>}
        />
      ) : null}

      {ai && !ai.available ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Local AI is unavailable{ai.error ? `: ${ai.error}` : ""}. Deterministic matching still works; configure Ollama in Settings for AI summaries.
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Jobs discovered" value={metrics?.total_jobs ?? 0} />
        <Stat label="Strong matches" value={metrics?.matching_jobs ?? 0} hint="Score ≥ 60" />
        <Stat label="High priority" value={metrics?.high_priority_jobs ?? 0} hint="Score ≥ 80" />
        <Stat label="Applications submitted" value={metrics?.applications_submitted ?? 0} />
        <Stat label="Interviews" value={metrics?.interviews_received ?? 0} />
        <Stat label="Pending" value={metrics?.pending_applications ?? 0} />
        <Stat label="Rejections" value={metrics?.rejections ?? 0} />
        <Stat label="Success rate" value={`${metrics?.success_rate ?? 0}%`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Recent activity" subtitle="Latest persisted events from your CareerOS database" />
          <div className="divide-y divide-zinc-100">
            {(overview?.recent_activity ?? []).length === 0 ? (
              <p className="px-5 py-8 text-sm text-zinc-500">No activity yet. Import a resume, add a job, or create an application.</p>
            ) : (
              overview?.recent_activity.map((item, index) => (
                <div key={`${item.type}-${index}`} className="flex items-start justify-between gap-4 px-5 py-3">
                  <div>
                    <Badge tone={item.type === "job_discovered" ? "blue" : "purple"}>{item.type.replace("_", " ")}</Badge>
                    <p className="mt-2 text-sm text-zinc-700">{item.message}</p>
                  </div>
                  <span className="whitespace-nowrap text-xs text-zinc-400">{item.created_at ? new Date(item.created_at).toLocaleString() : ""}</span>
                </div>
              ))
            )}
          </div>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader title="Skill gaps" subtitle="Recurring missing requirements across strong matches" />
            <div className="flex flex-wrap gap-2 px-5 py-4">
              {(metrics?.skill_gaps ?? []).length === 0 ? <p className="text-sm text-zinc-500">No gaps detected yet.</p> : metrics?.skill_gaps.map((skill) => <Badge key={skill} tone="amber">{skill}</Badge>)}
            </div>
          </Card>
          <Card>
            <CardHeader title="Recommendations" subtitle="Generated only when enough history exists" />
            <div className="space-y-4 px-5 py-4">
              {(overview?.recommendations ?? []).length === 0 ? <p className="text-sm text-zinc-500">Recommendations will appear after more applications and matches.</p> : overview?.recommendations.map((rec) => (
                <div key={rec.id} className="rounded-lg border border-zinc-100 p-3">
                  <div className="flex items-center justify-between gap-3">
                    <h3 className="text-sm font-semibold text-zinc-900">{rec.title}</h3>
                    <ScoreBar value={rec.confidence * 100} />
                  </div>
                  <p className="mt-2 text-sm text-zinc-600">{rec.rationale}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
