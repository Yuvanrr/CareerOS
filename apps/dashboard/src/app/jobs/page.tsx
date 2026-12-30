"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Job, JobMatch, Paginated } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, Select, Textarea } from "@/components/shared/ui";

const STATUSES = ["discovered", "saved", "applied", "assessment", "interview", "offer", "rejected", "withdrawn", "closed", "expired"];
type ImportPreview = {
  title?: string | null;
  company_name?: string | null;
  location?: string | null;
  employment_type?: string | null;
  experience_level?: string | null;
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  description?: string | null;
  required_skills?: string[];
  preferred_skills?: string[];
  fetched_url?: string;
  ai_available: boolean;
  ai_notes?: string[];
  notes?: string[];
};

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ q: "", company: "", location: "", status: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [showImport, setShowImport] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [form, setForm] = useState({ title: "", company_name: "", location: "", employment_type: "full_time", experience_level: "", description: "", application_url: "", required_skills: "", preferred_skills: "", salary_min: "", salary_max: "" });
  const [importForm, setImportForm] = useState({ url: "", title: "", company_name: "", location: "", employment_type: "", experience_level: "", salary_min: "", salary_max: "", description: "", required_skills: "", preferred_skills: "" });
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [previewing, setPreviewing] = useState(false);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page: String(page), page_size: "25" });
      Object.entries(filters).forEach(([key, value]) => value && params.set(key, value));
      const [jobData, matchData] = await Promise.all([
        api.get<Paginated<Job>>(`/jobs?${params.toString()}`),
        api.get<Paginated<JobMatch>>("/jobs/matches?page_size=200"),
      ]);
      setJobs(jobData.items);
      setTotal(jobData.total);
      setMatches(matchData.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load jobs");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [page, filters]);

  const scoreByJob = new Map(matches.map((match) => [match.job_id, match.overall_score]));

  const submitCreate = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setMessage(null);
    try {
      await api.post<Job>("/jobs", {
        title: form.title,
        company_name: form.company_name,
        location: form.location || null,
        employment_type: form.employment_type || null,
        experience_level: form.experience_level || null,
        description: form.description,
        application_url: form.application_url || null,
        required_skills: form.required_skills.split(",").map((s) => s.trim()).filter(Boolean),
        preferred_skills: form.preferred_skills.split(",").map((s) => s.trim()).filter(Boolean),
        salary_min: form.salary_min ? Number(form.salary_min) : null,
        salary_max: form.salary_max ? Number(form.salary_max) : null,
      });
      setShowCreate(false);
      setForm({ title: "", company_name: "", location: "", employment_type: "full_time", experience_level: "", description: "", application_url: "", required_skills: "", preferred_skills: "", salary_min: "", salary_max: "" });
      setMessage("Job created and matched.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create job");
    } finally {
      setSaving(false);
    }
  };

  const previewImport = async () => {
    if (!importForm.url.trim()) return;
    setPreviewing(true);
    setError(null);
    setMessage(null);
    try {
      const result = await api.post<ImportPreview>("/jobs/import-url/preview", {
        url: importForm.url.trim(),
        title: importForm.title || null,
        company_name: importForm.company_name || null,
        location: importForm.location || null,
        employment_type: importForm.employment_type || null,
        experience_level: importForm.experience_level || null,
        salary_min: importForm.salary_min ? Number(importForm.salary_min) : null,
        salary_max: importForm.salary_max ? Number(importForm.salary_max) : null,
        description: importForm.description || null,
        required_skills: importForm.required_skills.split(",").map((s) => s.trim()).filter(Boolean),
        preferred_skills: importForm.preferred_skills.split(",").map((s) => s.trim()).filter(Boolean),
      });
      setPreview(result);
      setImportForm({
        ...importForm,
        title: result.title ?? importForm.title,
        company_name: result.company_name ?? importForm.company_name,
        location: result.location ?? importForm.location,
        employment_type: result.employment_type ?? importForm.employment_type,
        experience_level: result.experience_level ?? importForm.experience_level,
        salary_min: result.salary_min != null ? String(result.salary_min) : importForm.salary_min,
        salary_max: result.salary_max != null ? String(result.salary_max) : importForm.salary_max,
        description: result.description ?? importForm.description,
        required_skills: (result.required_skills ?? []).join(", "),
        preferred_skills: (result.preferred_skills ?? []).join(", "),
      });
      setMessage(result.ai_available ? "AI extraction completed. Review the draft before importing." : "Fetched page metadata; AI extraction unavailable.");
    } catch (err) {
      setPreview(null);
      setError(err instanceof ApiError ? err.message : "Failed to preview job URL");
    } finally {
      setPreviewing(false);
    }
  };

  const submitImport = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setMessage(null);
    try {
      await api.post<Job>("/jobs/import-url", {
        url: importForm.url,
        title: importForm.title || null,
        company_name: importForm.company_name || null,
        location: importForm.location || null,
        employment_type: importForm.employment_type || null,
        experience_level: importForm.experience_level || null,
        salary_min: importForm.salary_min ? Number(importForm.salary_min) : null,
        salary_max: importForm.salary_max ? Number(importForm.salary_max) : null,
        description: importForm.description || null,
        required_skills: importForm.required_skills.split(",").map((s) => s.trim()).filter(Boolean),
        preferred_skills: importForm.preferred_skills.split(",").map((s) => s.trim()).filter(Boolean),
      });
      setShowImport(false);
      setPreview(null);
      setImportForm({ url: "", title: "", company_name: "", location: "", employment_type: "", experience_level: "", salary_min: "", salary_max: "", description: "", required_skills: "", preferred_skills: "" });
      setMessage("Job imported and matched.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to import job");
    } finally {
      setSaving(false);
    }
  };

  const rescore = async () => {
    try {
      await api.post("/jobs/score-all");
      setMessage("All jobs rescored.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to rescore jobs");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <h1 className="text-2xl font-semibold text-zinc-900">Discover Jobs</h1>
          <p className="mt-1 text-sm text-zinc-500">Manual entry, URL import, duplicate detection, and compatibility scoring.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={rescore}>Rescore all</Button>
          <Button variant="secondary" onClick={() => { setShowImport((v) => !v); setPreview(null); }}>Import URL</Button>
          <Button onClick={() => setShowCreate((v) => !v)}>Add job</Button>
        </div>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} onRetry={load} /> : null}

      {showCreate ? (
        <Card>
          <CardHeader title="Create job" subtitle="Stored locally and immediately scored against your profile" />
          <form onSubmit={submitCreate} className="grid gap-4 px-5 py-5 md:grid-cols-2">
            <Field label="Title"><Input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <Field label="Company"><Input required value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} /></Field>
            <Field label="Location"><Input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></Field>
            <Field label="Employment type">
              <Select value={form.employment_type} onChange={(e) => setForm({ ...form, employment_type: e.target.value })}>
                {["full_time", "part_time", "contract", "internship", "freelance", "temporary"].map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
              </Select>
            </Field>
            <Field label="Experience level">
              <Select value={form.experience_level} onChange={(e) => setForm({ ...form, experience_level: e.target.value })}>
                <option value="">Unknown</option>
                {["intern", "junior", "mid", "senior", "lead", "executive"].map((l) => <option key={l} value={l}>{l}</option>)}
              </Select>
            </Field>
            <Field label="Application URL"><Input type="url" value={form.application_url} onChange={(e) => setForm({ ...form, application_url: e.target.value })} /></Field>
            <Field label="Required skills" hint="Comma-separated"><Input value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} /></Field>
            <Field label="Preferred skills" hint="Comma-separated"><Input value={form.preferred_skills} onChange={(e) => setForm({ ...form, preferred_skills: e.target.value })} /></Field>
            <Field label="Salary min"><Input type="number" value={form.salary_min} onChange={(e) => setForm({ ...form, salary_min: e.target.value })} /></Field>
            <Field label="Salary max"><Input type="number" value={form.salary_max} onChange={(e) => setForm({ ...form, salary_max: e.target.value })} /></Field>
            <div className="md:col-span-2"><Field label="Description"><Textarea rows={6} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field></div>
            <div className="md:col-span-2 flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button>
              <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Create job"}</Button>
            </div>
          </form>
        </Card>
      ) : null}

      {showImport ? (
        <Card>
          <CardHeader title="Import job URL" subtitle="Fetches a single public posting page; no crawling or bypassing access controls" />
          <form onSubmit={submitImport} className="grid gap-4 px-5 py-5 md:grid-cols-2">
            <Field label="Posting URL"><Input required type="url" value={importForm.url} onChange={(e) => setImportForm({ ...importForm, url: e.target.value })} /></Field>
            <Field label="Title override"><Input value={importForm.title} onChange={(e) => setImportForm({ ...importForm, title: e.target.value })} /></Field>
            <Field label="Company override"><Input value={importForm.company_name} onChange={(e) => setImportForm({ ...importForm, company_name: e.target.value })} /></Field>
            <Field label="Location override"><Input value={importForm.location} onChange={(e) => setImportForm({ ...importForm, location: e.target.value })} /></Field>
            <Field label="Employment type">
              <Select value={importForm.employment_type} onChange={(e) => setImportForm({ ...importForm, employment_type: e.target.value })}>
                <option value="">Unknown</option>
                {["full_time", "part_time", "contract", "internship", "freelance", "temporary"].map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
              </Select>
            </Field>
            <Field label="Experience level">
              <Select value={importForm.experience_level} onChange={(e) => setImportForm({ ...importForm, experience_level: e.target.value })}>
                <option value="">Unknown</option>
                {["intern", "junior", "mid", "senior", "lead", "executive"].map((l) => <option key={l} value={l}>{l}</option>)}
              </Select>
            </Field>
            <Field label="Salary min"><Input type="number" value={importForm.salary_min} onChange={(e) => setImportForm({ ...importForm, salary_min: e.target.value })} /></Field>
            <Field label="Salary max"><Input type="number" value={importForm.salary_max} onChange={(e) => setImportForm({ ...importForm, salary_max: e.target.value })} /></Field>
            <Field label="Required skills"><Input value={importForm.required_skills} onChange={(e) => setImportForm({ ...importForm, required_skills: e.target.value })} /></Field>
            <Field label="Preferred skills"><Input value={importForm.preferred_skills} onChange={(e) => setImportForm({ ...importForm, preferred_skills: e.target.value })} /></Field>
            <div className="md:col-span-2"><Field label="Description override"><Textarea rows={4} value={importForm.description} onChange={(e) => setImportForm({ ...importForm, description: e.target.value })} /></Field></div>
            <div className="md:col-span-2 flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={() => setShowImport(false)}>Cancel</Button>
              <Button type="button" variant="secondary" disabled={previewing || saving || !importForm.url.trim()} onClick={previewImport}>{previewing ? "Previewing…" : "Preview with AI"}</Button>
              <Button type="submit" disabled={saving}>{saving ? "Importing…" : "Import"}</Button>
            </div>
          </form>
          {preview ? (
            <div className="border-t border-zinc-100 px-5 py-4 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={preview.ai_available ? "green" : "amber"}>{preview.ai_available ? "AI extraction" : "Metadata only"}</Badge>
                {preview.fetched_url ? <span className="break-all text-xs text-zinc-500">{preview.fetched_url}</span> : null}
              </div>
              {(preview.ai_notes ?? preview.notes ?? []).length ? <ul className="mt-3 list-disc space-y-1 pl-5 text-zinc-600">{(preview.ai_notes ?? preview.notes ?? []).map((note) => <li key={note}>{note}</li>)}</ul> : null}
            </div>
          ) : null}
        </Card>
      ) : null}

      <Card>
        <CardHeader title={`Jobs (${total})`} subtitle="Filters query the local database" />
        <div className="grid gap-3 border-b border-zinc-100 px-5 py-4 md:grid-cols-5">
          <Input placeholder="Search title, company, description" value={filters.q} onChange={(e) => { setPage(1); setFilters({ ...filters, q: e.target.value }); }} />
          <Input placeholder="Company" value={filters.company} onChange={(e) => { setPage(1); setFilters({ ...filters, company: e.target.value }); }} />
          <Input placeholder="Location" value={filters.location} onChange={(e) => { setPage(1); setFilters({ ...filters, location: e.target.value }); }} />
          <Select value={filters.status} onChange={(e) => { setPage(1); setFilters({ ...filters, status: e.target.value }); }}>
            <option value="">All statuses</option>
            {STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
          </Select>
          <Button variant="secondary" onClick={() => { setPage(1); setFilters({ q: "", company: "", location: "", status: "" }); }}>Clear</Button>
        </div>
        <div className="divide-y divide-zinc-100">
          {loading ? <div className="px-5 py-8 text-sm text-zinc-500">Loading jobs…</div> : null}
          {!loading && jobs.length === 0 ? <div className="px-5 py-8"><EmptyState title="No jobs found" description="Add a manual job or import a posting URL to start matching." /></div> : null}
          {jobs.map((job) => {
            const score = scoreByJob.get(job.id);
            return (
              <Link key={job.id} href={`/jobs/${job.id}`} className="block px-5 py-4 hover:bg-zinc-50">
                <div className="flex flex-col justify-between gap-3 md:flex-row md:items-center">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-base font-semibold text-zinc-900">{job.title}</h3>
                      <Badge tone={job.status === "offer" ? "green" : job.status === "rejected" ? "red" : "zinc"}>{job.status}</Badge>
                      {score !== undefined ? <Badge tone={score >= 80 ? "green" : score >= 60 ? "amber" : "zinc"}>Match {Math.round(score)}</Badge> : null}
                    </div>
                    <p className="mt-1 text-sm text-zinc-500">{job.company_name}{job.location ? ` • ${job.location}` : ""} • {job.source}</p>
                    <p className="mt-1 line-clamp-2 text-sm text-zinc-600">{job.description}</p>
                  </div>
                  <div className="text-xs text-zinc-400">{new Date(job.date_discovered).toLocaleDateString()}</div>
                </div>
              </Link>
            );
          })}
        </div>
        <div className="flex items-center justify-between px-5 py-4">
          <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>Previous</Button>
          <span className="text-sm text-zinc-500">Page {page}</span>
          <Button variant="secondary" disabled={page * 25 >= total} onClick={() => setPage((p) => p + 1)}>Next</Button>
        </div>
      </Card>
    </div>
  );
}
