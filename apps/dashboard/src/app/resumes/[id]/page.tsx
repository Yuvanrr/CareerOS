"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ApiError, exportUrl } from "@/lib/api";
import { Job, Paginated, Resume, ResumeVersion } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, ScoreBar, Select, Textarea } from "@/components/shared/ui";

type ResumeDetail = Resume & { versions: ResumeVersion[] };
type Analysis = { ats_score: number; completeness_score: number; keyword_score: number; issues: string[]; recommendations: string[]; missing_keywords: string[]; ai_summary?: string | null; ai_available: boolean };
type OptimizeResult = { draft_version_id?: number | null; suggestions: string[]; missing_information: string[]; requires_user_approval: boolean; ai_available?: boolean; ai_changes?: string[]; draft_ai_generated?: boolean };

export default function ResumeDetailPage() {
  const params = useParams();
  const resumeId = String(params.id);
  const [resume, setResume] = useState<ResumeDetail | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<number | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [optimizeJobId, setOptimizeJobId] = useState("");
  const [optimizeResult, setOptimizeResult] = useState<OptimizeResult | null>(null);
  const [draftContent, setDraftContent] = useState("");
  const [changesSummary, setChangesSummary] = useState("");
  const [approveDraft, setApproveDraft] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [resumeData, jobData] = await Promise.all([
        api.get<ResumeDetail>(`/resumes/${resumeId}`),
        api.get<Paginated<Job>>("/jobs?page_size=100"),
      ]);
      setResume(resumeData);
      setJobs(jobData.items);
      const latest = [...(resumeData.versions ?? [])].sort((a, b) => b.version_number - a.version_number)[0];
      setSelectedVersionId(latest?.id ?? null);
      setDraftContent(latest?.content ?? "");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load resume");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [resumeId]);

  const selectedVersion = resume?.versions?.find((version) => version.id === selectedVersionId) ?? null;

  const runAnalysis = async () => {
    setBusy("analysis");
    setError(null);
    try {
      setAnalysis(await api.post<Analysis>(`/resumes/${resumeId}/analyze${selectedVersionId ? `?version_id=${selectedVersionId}` : ""}`));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Analysis failed");
    } finally {
      setBusy(null);
    }
  };

  const optimize = async (event: FormEvent) => {
    event.preventDefault();
    if (!optimizeJobId) return;
    setBusy("optimize");
    setError(null);
    try {
      const result = await api.post<OptimizeResult>(`/resumes/${resumeId}/optimize`, { job_id: Number(optimizeJobId), base_version_id: selectedVersionId, create_draft: true });
      setOptimizeResult(result);
      setMessage(result.draft_ai_generated ? "AI-generated draft created. Review carefully before approving." : "Draft tailoring notes created. Review before approving.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Optimization failed");
    } finally {
      setBusy(null);
    }
  };

  const saveVersion = async (event: FormEvent) => {
    event.preventDefault();
    setBusy("save");
    setError(null);
    try {
      await api.post(`/resumes/${resumeId}/versions`, { content: draftContent, format: selectedVersion?.format ?? "markdown", changes_summary: changesSummary || undefined, source_job_id: optimizeJobId ? Number(optimizeJobId) : (selectedVersion?.source_job_id ?? null), approve: approveDraft });
      setMessage(approveDraft ? "Version saved and approved." : "Draft version saved.");
      setChangesSummary("");
      setApproveDraft(false);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save version");
    } finally {
      setBusy(null);
    }
  };

  const approveVersion = async (versionId: number) => {
    setBusy(`approve-${versionId}`);
    try {
      await api.post(`/resumes/versions/${versionId}/approve`);
      setMessage("Version approved.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to approve version");
    } finally {
      setBusy(null);
    }
  };

  if (loading) return <Loading label="Loading resume…" />;
  if (error && !resume) return <ErrorBox message={error} onRetry={load} />;
  if (!resume) return <EmptyState title="Resume not found" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
        <div>
          <Link href="/resumes" className="text-sm text-zinc-500 hover:text-zinc-900">← Back to resumes</Link>
          <h1 className="mt-2 text-2xl font-semibold text-zinc-900">{resume.title}</h1>
          <p className="mt-1 text-sm text-zinc-500">{resume.original_filename ?? "Resume"} • {resume.file_type?.toUpperCase()} • {resume.versions?.length ?? 0} versions</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-50" href={exportUrl(`/resumes/${resume.id}/export?format=pdf`)}>Export PDF</a>
          <a className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-50" href={exportUrl(`/resumes/${resume.id}/export?format=docx`)}>Export DOCX</a>
        </div>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} /> : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader title="Version history" subtitle="Original uploads are preserved; edits create new versions" />
            <div className="divide-y divide-zinc-100">
              {(resume.versions ?? []).map((version) => (
                <div key={version.id} className="flex flex-col gap-3 px-5 py-4 md:flex-row md:items-center md:justify-between">
                  <button className="text-left" onClick={() => { setSelectedVersionId(version.id); setDraftContent(version.content); }}>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-zinc-900">v{version.version_number}</span>
                      <Badge tone={version.approved ? "green" : version.status === "draft" ? "amber" : "zinc"}>{version.approved ? "approved" : version.status}</Badge>
                      {version.ai_generated ? <Badge tone="purple">AI draft</Badge> : null}
                    </div>
                    <p className="mt-1 text-xs text-zinc-500">{new Date(version.created_at).toLocaleString()}</p>
                    {version.changes_summary ? <p className="mt-1 line-clamp-2 text-sm text-zinc-600">{version.changes_summary}</p> : null}
                  </button>
                  {!version.approved ? <Button variant="secondary" disabled={busy === `approve-${version.id}`} onClick={() => approveVersion(version.id)}>Approve</Button> : null}
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader title="Resume content" subtitle={selectedVersion ? `Editing base for v${selectedVersion.version_number}` : "Select a version"} />
            <form onSubmit={saveVersion} className="space-y-4 px-5 py-5">
              <Textarea rows={18} value={draftContent} onChange={(e) => setDraftContent(e.target.value)} />
              <Field label="Changes summary"><Input value={changesSummary} onChange={(e) => setChangesSummary(e.target.value)} placeholder="What changed and why" /></Field>
              <label className="flex items-center gap-2 text-sm text-zinc-600"><input type="checkbox" checked={approveDraft} onChange={(e) => setApproveDraft(e.target.checked)} />Approve this version immediately</label>
              <div className="flex justify-end"><Button type="submit" disabled={busy === "save" || !draftContent.trim()}>{busy === "save" ? "Saving…" : "Save new version"}</Button></div>
            </form>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader title="Analyze" subtitle="Deterministic ATS and completeness checks" action={<Button variant="secondary" disabled={busy === "analysis"} onClick={runAnalysis}>{busy === "analysis" ? "Analyzing…" : "Run analysis"}</Button>} />
            <div className="space-y-4 px-5 py-5">
              {analysis ? (
                <>
                  <ScoreBar value={analysis.ats_score} label="ATS readability" />
                  <ScoreBar value={analysis.completeness_score} label="Completeness" />
                  <ScoreBar value={analysis.keyword_score} label="Profile keyword coverage" />
                  {analysis.issues.length ? <div><h3 className="text-sm font-medium text-zinc-900">Issues</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-zinc-600">{analysis.issues.map((issue) => <li key={issue}>{issue}</li>)}</ul></div> : null}
                  {analysis.recommendations.length ? <div><h3 className="text-sm font-medium text-zinc-900">Recommendations</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-zinc-600">{analysis.recommendations.map((rec) => <li key={rec}>{rec}</li>)}</ul></div> : null}
                  {analysis.ai_summary ? <div className="rounded-lg bg-zinc-50 p-3 text-sm text-zinc-700"><span className="font-medium">AI summary:</span> {analysis.ai_summary}</div> : null}
                </>
              ) : <p className="text-sm text-zinc-500">Run analysis to evaluate the selected version.</p>}
            </div>
          </Card>

          <Card>
            <CardHeader title="Optimize for a job" subtitle="Creates a draft with tailoring notes; never invents experience" />
            <form onSubmit={optimize} className="space-y-4 px-5 py-5">
              <Field label="Job">
                <Select value={optimizeJobId} onChange={(e) => setOptimizeJobId(e.target.value)} required>
                  <option value="">Select job…</option>
                  {jobs.map((job) => <option key={job.id} value={job.id}>{job.title} — {job.company_name}</option>)}
                </Select>
              </Field>
              <Button type="submit" disabled={busy === "optimize" || !optimizeJobId}>{busy === "optimize" ? "Optimizing…" : "Generate draft"}</Button>
            </form>
            {optimizeResult ? (
              <div className="space-y-3 border-t border-zinc-100 px-5 py-5 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-zinc-600">User approval required before finalizing.</p>
                  <Badge tone={optimizeResult.ai_available ? "green" : "amber"}>{optimizeResult.ai_available ? "AI available" : "AI unavailable"}</Badge>
                  {optimizeResult.draft_ai_generated ? <Badge tone="purple">AI draft</Badge> : null}
                </div>
                {optimizeResult.ai_changes?.length ? <div><h3 className="font-medium text-zinc-900">AI changes</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-zinc-600">{optimizeResult.ai_changes.map((change) => <li key={change}>{change}</li>)}</ul></div> : null}
                {optimizeResult.suggestions.length ? <div><h3 className="font-medium text-zinc-900">Suggestions</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-zinc-600">{optimizeResult.suggestions.map((s) => <li key={s}>{s}</li>)}</ul></div> : null}
                {optimizeResult.missing_information.length ? <div><h3 className="font-medium text-zinc-900">Missing information</h3><ul className="mt-2 list-disc space-y-1 pl-5 text-zinc-600">{optimizeResult.missing_information.map((m) => <li key={m}>{m}</li>)}</ul></div> : null}
              </div>
            ) : null}
          </Card>
        </div>
      </div>
    </div>
  );
}
