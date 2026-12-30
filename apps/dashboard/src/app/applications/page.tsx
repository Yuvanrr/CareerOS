"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Application, Job, KanbanResponse, Paginated } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, Select, Textarea } from "@/components/shared/ui";

const STATUSES = ["interested", "shortlisted", "preparing", "applied", "assessment", "interview", "offer", "rejected", "withdrawn", "archived"];

export default function ApplicationsPage() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [kanban, setKanban] = useState<KanbanResponse | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [view, setView] = useState<"table" | "kanban">("kanban");
  const [statusFilter, setStatusFilter] = useState("");
  const [query, setQuery] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ job_id: "", title: "", company_name: "", status: "interested", notes: "" });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page_size: "200", include_archived: "false" });
      if (statusFilter) params.set("status", statusFilter);
      if (query) params.set("q", query);
      const [appData, kanbanData, jobData] = await Promise.all([
        api.get<Paginated<Application>>(`/applications?${params.toString()}`),
        api.get<KanbanResponse>("/applications/kanban"),
        api.get<Paginated<Job>>("/jobs?page_size=100"),
      ]);
      setApplications(appData.items);
      setKanban(kanbanData);
      setJobs(jobData.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load applications");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timeout = setTimeout(load, 250);
    return () => clearTimeout(timeout);
  }, [statusFilter, query]);

  const updateStatus = async (application: Application, status: string) => {
    try {
      await api.patch<Application>(`/applications/${application.id}`, { status });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update application");
    }
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post<Application>("/applications", {
        job_id: form.job_id ? Number(form.job_id) : null,
        title: form.title || null,
        company_name: form.company_name || null,
        status: form.status,
        notes: form.notes || null,
      });
      setShowCreate(false);
      setForm({ job_id: "", title: "", company_name: "", status: "interested", notes: "" });
      setMessage("Application created.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create application");
    } finally {
      setSaving(false);
    }
  };

  if (loading && applications.length === 0) return <Loading label="Loading applications…" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <h1 className="text-2xl font-semibold text-zinc-900">Applications</h1>
          <p className="mt-1 text-sm text-zinc-500">Track every opportunity from interest to offer or rejection.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Input placeholder="Search applications" value={query} onChange={(e) => setQuery(e.target.value)} className="w-56" />
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="w-44">
            <option value="">All statuses</option>
            {STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
          </Select>
          <div className="flex rounded-lg border border-zinc-300 bg-white p-1">
            <button className={`rounded-md px-3 py-1.5 text-sm ${view === "kanban" ? "bg-zinc-950 text-white" : "text-zinc-600"}`} onClick={() => setView("kanban")}>Kanban</button>
            <button className={`rounded-md px-3 py-1.5 text-sm ${view === "table" ? "bg-zinc-950 text-white" : "text-zinc-600"}`} onClick={() => setView("table")}>Table</button>
          </div>
          <Button onClick={() => setShowCreate((v) => !v)}>New application</Button>
        </div>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} onRetry={load} /> : null}

      {showCreate ? (
        <Card>
          <CardHeader title="Create application" subtitle="Link to a discovered job or enter details manually" />
          <form onSubmit={submit} className="grid gap-4 px-5 py-5 md:grid-cols-2">
            <Field label="Job">
              <Select value={form.job_id} onChange={(e) => {
                const job = jobs.find((item) => String(item.id) === e.target.value);
                setForm({ ...form, job_id: e.target.value, title: job?.title ?? form.title, company_name: job?.company_name ?? form.company_name });
              }}>
                <option value="">Manual entry</option>
                {jobs.map((job) => <option key={job.id} value={job.id}>{job.title} — {job.company_name}</option>)}
              </Select>
            </Field>
            <Field label="Status">
              <Select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                {STATUSES.filter((s) => s !== "archived").map((status) => <option key={status} value={status}>{status}</option>)}
              </Select>
            </Field>
            <Field label="Title"><Input required={!form.job_id} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <Field label="Company"><Input required={!form.job_id} value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} /></Field>
            <div className="md:col-span-2"><Field label="Notes"><Textarea rows={3} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field></div>
            <div className="md:col-span-2 flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button>
              <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Create"}</Button>
            </div>
          </form>
        </Card>
      ) : null}

      {view === "kanban" ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
          {(kanban?.columns ?? []).map((column) => (
            <div key={column.status} className="rounded-xl border border-zinc-200 bg-zinc-50 p-3">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold capitalize text-zinc-900">{column.status}</h2>
                <Badge tone="zinc">{column.applications.length}</Badge>
              </div>
              <div className="space-y-3">
                {column.applications.length === 0 ? <p className="rounded-lg border border-dashed border-zinc-300 p-4 text-center text-xs text-zinc-400">Empty</p> : null}
                {column.applications.map((app) => (
                  <Card key={app.id} className="p-3">
                    <Link href={`/applications/${app.id}`} className="block">
                      <p className="font-medium text-zinc-900 hover:underline">{app.title}</p>
                      <p className="mt-1 text-sm text-zinc-500">{app.company_name}</p>
                    </Link>
                    <div className="mt-3">
                      <Select value={app.status} onChange={(e) => updateStatus(app, e.target.value)} className="text-xs">
                        {STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
                      </Select>
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <Card>
          <CardHeader title={`Applications (${applications.length})`} />
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-zinc-100 text-sm">
              <thead className="bg-zinc-50 text-left text-xs uppercase tracking-wide text-zinc-500">
                <tr><th className="px-5 py-3">Role</th><th className="px-5 py-3">Company</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Applied</th><th className="px-5 py-3">Updated</th></tr>
              </thead>
              <tbody className="divide-y divide-zinc-100">
                {applications.length === 0 ? <tr><td colSpan={5} className="px-5 py-10 text-center text-zinc-500">No applications match the current filters.</td></tr> : null}
                {applications.map((app) => (
                  <tr key={app.id} className="hover:bg-zinc-50">
                    <td className="px-5 py-3"><Link href={`/applications/${app.id}`} className="font-medium text-zinc-900 hover:underline">{app.title}</Link></td>
                    <td className="px-5 py-3 text-zinc-600">{app.company_name}</td>
                    <td className="px-5 py-3"><Select value={app.status} onChange={(e) => updateStatus(app, e.target.value)} className="w-36 text-xs"><option value="">{app.status}</option>{STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}</Select></td>
                    <td className="px-5 py-3 text-zinc-600">{app.applied_at ?? "—"}</td>
                    <td className="px-5 py-3 text-zinc-600">{new Date(app.updated_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
