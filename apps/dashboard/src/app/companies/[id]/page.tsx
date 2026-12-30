"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Company } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, Textarea } from "@/components/shared/ui";

type Research = { company: Company; evidence: { verified_info?: Record<string, any>; inferred_info?: Record<string, any>; sources?: string[]; open_jobs?: string[]; applications_count?: number; notes?: string | null }; ai_summary?: string | null; ai_available: boolean };

export default function CompanyDetailPage() {
  const params = useParams();
  const companyId = String(params.id);
  const [research, setResearch] = useState<Research | null>(null);
  const [form, setForm] = useState({ overview: "", application_notes: "", technology_stack: "" });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.post<Research>(`/companies/${companyId}/research`, { include_ai_summary: false });
      setResearch(data);
      setForm({ overview: data.company.overview ?? "", application_notes: data.company.application_notes ?? "", technology_stack: (data.company.technology_stack ?? []).join(", ") });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load company");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [companyId]);

  const summarize = async () => {
    setBusy("summary");
    try {
      setResearch(await api.post<Research>(`/companies/${companyId}/research`, { include_ai_summary: true }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "AI summary unavailable");
    } finally {
      setBusy(null);
    }
  };

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy("save");
    try {
      await api.patch<Company>(`/companies/${companyId}`, { overview: form.overview || null, application_notes: form.application_notes || null, technology_stack: form.technology_stack.split(",").map((s) => s.trim()).filter(Boolean) });
      setMessage("Company updated.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update company");
    } finally {
      setBusy(null);
    }
  };

  if (loading) return <Loading label="Loading company research…" />;
  if (error && !research) return <ErrorBox message={error} onRetry={load} />;
  if (!research) return <EmptyState title="Company not found" />;

  const company = research.company;
  const evidence = research.evidence;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
        <div>
          <Link href="/companies" className="text-sm text-zinc-500 hover:text-zinc-900">← Back to companies</Link>
          <h1 className="mt-2 text-2xl font-semibold text-zinc-900">{company.name}</h1>
          <p className="mt-1 text-sm text-zinc-500">{company.industry ?? "Industry unknown"}{company.size ? ` • ${company.size}` : ""}{company.website ? ` • ${company.website}` : ""}</p>
        </div>
        <Button variant="secondary" disabled={busy === "summary"} onClick={summarize}>{busy === "summary" ? "Summarizing…" : "Generate AI summary"}</Button>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} /> : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader title="Evidence" subtitle="Only stored, verifiable information is shown" />
            <div className="grid gap-4 px-5 py-5 md:grid-cols-2">
              <div>
                <h3 className="text-sm font-medium text-zinc-900">Verified info</h3>
                <pre className="mt-2 max-h-64 overflow-auto rounded-lg bg-zinc-50 p-3 text-xs text-zinc-700">{JSON.stringify(evidence.verified_info ?? {}, null, 2)}</pre>
              </div>
              <div>
                <h3 className="text-sm font-medium text-zinc-900">Inferred info</h3>
                <pre className="mt-2 max-h-64 overflow-auto rounded-lg bg-zinc-50 p-3 text-xs text-zinc-700">{JSON.stringify(evidence.inferred_info ?? {}, null, 2)}</pre>
              </div>
              <div className="md:col-span-2">
                <h3 className="text-sm font-medium text-zinc-900">Open roles in CareerOS</h3>
                <div className="mt-2 flex flex-wrap gap-2">{(evidence.open_jobs ?? []).length ? evidence.open_jobs?.map((job) => <Badge key={job} tone="blue">{job}</Badge>) : <p className="text-sm text-zinc-500">No linked jobs yet.</p>}</div>
              </div>
              <div className="md:col-span-2">
                <h3 className="text-sm font-medium text-zinc-900">Sources</h3>
                <div className="mt-2 flex flex-wrap gap-2">{(evidence.sources ?? []).length ? evidence.sources?.map((source) => <Badge key={source} tone="zinc">{source}</Badge>) : <p className="text-sm text-zinc-500">No sources recorded.</p>}</div>
              </div>
            </div>
          </Card>

          <Card>
            <CardHeader title="Edit company notes" />
            <form onSubmit={save} className="space-y-4 px-5 py-5">
              <Field label="Overview"><Textarea rows={4} value={form.overview} onChange={(e) => setForm({ ...form, overview: e.target.value })} /></Field>
              <Field label="Technology stack" hint="Comma-separated"><Input value={form.technology_stack} onChange={(e) => setForm({ ...form, technology_stack: e.target.value })} /></Field>
              <Field label="Application notes"><Textarea rows={4} value={form.application_notes} onChange={(e) => setForm({ ...form, application_notes: e.target.value })} /></Field>
              <div className="flex justify-end"><Button type="submit" disabled={busy === "save"}>{busy === "save" ? "Saving…" : "Save changes"}</Button></div>
            </form>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader title="AI research summary" subtitle="Generated only from stored evidence; uncertainty is explicit" />
            <div className="px-5 py-5 text-sm text-zinc-700">
              {research.ai_summary ? <p className="whitespace-pre-wrap">{research.ai_summary}</p> : <p className="text-zinc-500">No summary yet. Generate one after adding verified company information.</p>}
            </div>
          </Card>
          <Card>
            <CardHeader title="Pipeline" />
            <div className="space-y-3 px-5 py-5 text-sm">
              <div className="flex justify-between"><span className="text-zinc-500">Open jobs</span><span className="font-medium">{company.open_jobs ?? 0}</span></div>
              <div className="flex justify-between"><span className="text-zinc-500">Applications</span><span className="font-medium">{company.applications_count ?? evidence.applications_count ?? 0}</span></div>
              <div className="flex justify-between"><span className="text-zinc-500">Careers page</span>{company.careers_url ? <a className="font-medium text-blue-600 hover:underline" href={company.careers_url} target="_blank" rel="noreferrer">Open</a> : <span className="text-zinc-400">—</span>}</div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
