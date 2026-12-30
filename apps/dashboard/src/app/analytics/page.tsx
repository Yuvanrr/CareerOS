"use client";

import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { AnalyticsOverview } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Loading, ScoreBar, Stat } from "@/components/shared/ui";

export default function AnalyticsPage() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [dismissing, setDismissing] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setOverview(await api.get<AnalyticsOverview>("/analytics/overview"));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load analytics");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const dismiss = async (id: string) => {
    if (!overview) return;
    setDismissing(id);
    try {
      const ids = overview.recommendations.filter((rec) => rec.dismissed || rec.id === id).map((rec) => rec.id);
      await api.put("/settings/preferences/analytics", { value: { recommendation_ids: [...new Set(ids)] } });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to dismiss recommendation");
    } finally {
      setDismissing(null);
    }
  };

  if (loading) return <Loading label="Loading analytics…" />;
  if (error && !overview) return <ErrorBox message={error} onRetry={load} />;
  if (!overview) return <EmptyState title="No analytics yet" />;

  const metrics = overview.metrics;
  const visibleRecommendations = overview.recommendations.filter((rec) => !rec.dismissed);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">Career Analytics</h1>
        <p className="mt-1 text-sm text-zinc-500">Conversion metrics and recommendations derived from your real application history.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Stat label="Applications submitted" value={metrics.applications_submitted} />
        <Stat label="Interviews" value={metrics.interviews_received} />
        <Stat label="Offers" value={metrics.success_rate ? `${metrics.success_rate}%` : "0%"} hint="Positive response rate" />
        <Stat label="Rejections" value={metrics.rejections} />
        <Stat label="Pending follow-ups" value={metrics.upcoming_followups} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Recommendations" subtitle="Evidence-based suggestions; dismiss items you disagree with" />
          <div className="space-y-4 px-5 py-5">
            {visibleRecommendations.length === 0 ? <p className="text-sm text-zinc-500">No active recommendations. More application history will improve evidence quality.</p> : null}
            {visibleRecommendations.map((rec) => (
              <div key={rec.id} className="rounded-lg border border-zinc-200 p-4">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h3 className="font-semibold text-zinc-900">{rec.title}</h3>
                    <p className="mt-1 text-sm text-zinc-600">{rec.rationale}</p>
                    <div className="mt-3"><ScoreBar value={rec.confidence * 100} label="Confidence" /></div>
                  </div>
                  <Button variant="ghost" disabled={dismissing === rec.id} onClick={() => dismiss(rec.id)}>Dismiss</Button>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader title="Skill gaps" subtitle="Missing requirements across strong matches" />
            <div className="flex flex-wrap gap-2 px-5 py-4">
              {metrics.skill_gaps.length === 0 ? <p className="text-sm text-zinc-500">No gaps detected.</p> : metrics.skill_gaps.map((skill) => <Badge key={skill} tone="amber">{skill}</Badge>)}
            </div>
          </Card>
          <Card>
            <CardHeader title="Recent activity" />
            <div className="divide-y divide-zinc-100">
              {overview.recent_activity.length === 0 ? <p className="px-5 py-6 text-sm text-zinc-500">No recent activity.</p> : null}
              {overview.recent_activity.map((item, index) => (
                <div key={index} className="px-5 py-3">
                  <Badge tone="zinc">{item.type.replace("_", " ")}</Badge>
                  <p className="mt-2 text-sm text-zinc-700">{item.message}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
