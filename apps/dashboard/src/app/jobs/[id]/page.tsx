"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Job, JobMatch } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Loading, ScoreBar, Select } from "@/components/shared/ui";

type JobDetail = Job & { match?: JobMatch | null };
const STATUSES = ["discovered", "saved", "applied", "assessment", "interview", "offer", "rejected", "withdrawn", "closed", "expired"];

export default function JobDetailPage() {
  const params = useParams();
  const jobId = String(params.id);
  const [job, setJob] = useState<JobDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setJob(await api.get<JobDetail>(`/jobs/${jobId}`));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load job");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [jobId]);

  const updateStatus = async (status: string) => {
    if (!job) return;
    setSaving(true);
    try {
      const updated = await api.patch<Job>(`/jobs/${job.id}`, { status });
      setJob({ ...job, ...updated });
      setMessage("Job status updated.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update status");
    } finally {
      setSaving(false);
    }
  };

  const createApplication = async () => {
    if (!job) return;
    setSaving(true);
    try {
      const application = await api.post<{ id: number }>("/applications", { job_id: job.id, status: "interested" });
      setMessage(`Application created. Track it in Applications.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create application");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <Loading label="Loading job…" />;
  if (error && !job) return <ErrorBox message={error} onRetry={load} />;
  if (!job) return <EmptyState title="Job not found" />;

  const match = job.match;
  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
        <div>
          <Link href="/jobs" className="text-sm text-zinc-500 hover:text-zinc-900">← Back to jobs</Link>
          <h1 className="mt-2 text-2xl font-semibold text-zinc-900">{job.title}</h1>
          <p className="mt-1 text-sm text-zinc-500">{job.company_name}{job.location ? ` • ${job.location}` : ""} • {job.source}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select value={job.status} disabled={saving} onChange={(e) => updateStatus(e.target.value)} className="w-40">
            {STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
          </Select>
          <Button onClick={createApplication} disabled={saving}>Create application</Button>
          <Link href={`/resumes`} className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-50">Optimize resume</Link>
        </div>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} /> : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader title="Description" subtitle="Imported posting content" />
            <div className="max-h-[480px] overflow-y-auto whitespace-pre-wrap px-5 py-5 text-sm text-zinc-700">{job.description || "No description provided."}</div>
          </Card>
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader title="Required skills" />
              <div className="flex flex-wrap gap-2 px-5 py-4">{(job.required_skills ?? []).length ? job.required_skills?.map((skill) => <Badge key={skill} tone="blue">{skill}</Badge>) : <p className="text-sm text-zinc-500">None listed</p>}</div>
            </Card>
            <Card>
              <CardHeader title="Preferred skills" />
              <div className="flex flex-wrap gap-2 px-5 py-4">{(job.preferred_skills ?? []).length ? job.preferred_skills?.map((skill) => <Badge key={skill} tone="purple">{skill}</Badge>) : <p className="text-sm text-zinc-500">None listed</p>}</div>
            </Card>
          </div>
          {job.application_url ? <Card><CardHeader title="Application link" /><div className="px-5 py-4"><a className="break-all text-sm text-blue-600 hover:underline" href={job.application_url} target="_blank" rel="noreferrer">{job.application_url}</a></div></Card> : null}
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader title="Compatibility" subtitle={match?.explanation ?? "No match calculated yet"} />
            <div className="space-y-4 px-5 py-5">
              {match ? (
                <>
                  <ScoreBar value={match.overall_score} label="Overall score" />
                  <ScoreBar value={match.skill_score} label="Skill compatibility" />
                  <ScoreBar value={match.eligibility_score} label="Eligibility" />
                  <ScoreBar value={match.suitability_score} label="Suitability" />
                  <div className="text-xs text-zinc-500">Confidence {Math.round(match.confidence)}% • {match.scoring_version}</div>
                </>
              ) : <p className="text-sm text-zinc-500">Run scoring from the jobs list to generate a match.</p>}
            </div>
          </Card>

          {match ? (
            <Card>
              <CardHeader title="Match analysis" />
              <div className="space-y-4 px-5 py-5 text-sm">
                <div><h3 className="font-medium text-zinc-900">Matched skills</h3><div className="mt-2 flex flex-wrap gap-2">{match.matched_skills.map((s) => <Badge key={s} tone="green">{s}</Badge>)}</div></div>
                <div><h3 className="font-medium text-zinc-900">Missing required</h3><div className="mt-2 flex flex-wrap gap-2">{match.missing_required_skills.map((s) => <Badge key={s} tone="red">{s}</Badge>)}</div></div>
                <div><h3 className="font-medium text-zinc-900">Missing preferred</h3><div className="mt-2 flex flex-wrap gap-2">{match.missing_preferred_skills.map((s) => <Badge key={s} tone="amber">{s}</Badge>)}</div></div>
                {match.concerns.length ? <div><h3 className="font-medium text-zinc-900">Eligibility concerns</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-zinc-600">{match.concerns.map((c) => <li key={c}>{c}</li>)}</ul></div> : null}
                {match.recommendations.length ? <div><h3 className="font-medium text-zinc-900">Recommendations</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-zinc-600">{match.recommendations.map((r) => <li key={r}>{r}</li>)}</ul></div> : null}
              </div>
            </Card>
          ) : null}
        </div>
      </div>
    </div>
  );
}
