"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Company } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, Textarea } from "@/components/shared/ui";

export default function CompaniesPage() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [query, setQuery] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", website: "", careers_url: "", industry: "", size: "", overview: "", technology_stack: "" });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page_size: "100" });
      if (query) params.set("q", query);
      setCompanies(await api.get<Company[]>(`/companies?${params.toString()}`));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load companies");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timeout = setTimeout(load, 250);
    return () => clearTimeout(timeout);
  }, [query]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await api.post<Company>("/companies", {
        name: form.name,
        website: form.website || null,
        careers_url: form.careers_url || null,
        industry: form.industry || null,
        size: form.size || null,
        overview: form.overview || null,
        technology_stack: form.technology_stack.split(",").map((s) => s.trim()).filter(Boolean),
      });
      setShowCreate(false);
      setForm({ name: "", website: "", careers_url: "", industry: "", size: "", overview: "", technology_stack: "" });
      setMessage("Company saved.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save company");
    } finally {
      setSaving(false);
    }
  };

  if (loading && companies.length === 0) return <Loading label="Loading companies…" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <h1 className="text-2xl font-semibold text-zinc-900">Companies</h1>
          <p className="mt-1 text-sm text-zinc-500">Evidence-backed company research with explicit verified vs inferred information.</p>
        </div>
        <div className="flex gap-2">
          <Input placeholder="Search companies" value={query} onChange={(e) => setQuery(e.target.value)} className="w-64" />
          <Button onClick={() => setShowCreate((v) => !v)}>Add company</Button>
        </div>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} onRetry={load} /> : null}

      {showCreate ? (
        <Card>
          <CardHeader title="Add company" subtitle="Only store information you can verify or clearly mark as inferred" />
          <form onSubmit={submit} className="grid gap-4 px-5 py-5 md:grid-cols-2">
            <Field label="Name"><Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Website"><Input type="url" value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} /></Field>
            <Field label="Careers URL"><Input type="url" value={form.careers_url} onChange={(e) => setForm({ ...form, careers_url: e.target.value })} /></Field>
            <Field label="Industry"><Input value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} /></Field>
            <Field label="Size"><Input value={form.size} onChange={(e) => setForm({ ...form, size: e.target.value })} placeholder="e.g. 51-200" /></Field>
            <Field label="Technology stack" hint="Comma-separated"><Input value={form.technology_stack} onChange={(e) => setForm({ ...form, technology_stack: e.target.value })} /></Field>
            <div className="md:col-span-2"><Field label="Overview"><Textarea rows={4} value={form.overview} onChange={(e) => setForm({ ...form, overview: e.target.value })} /></Field></div>
            <div className="md:col-span-2 flex justify-end gap-2"><Button type="button" variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button><Button type="submit" disabled={saving}>{saving ? "Saving…" : "Save"}</Button></div>
          </form>
        </Card>
      ) : null}

      {companies.length === 0 ? <EmptyState title="No companies yet" description="Companies are created automatically when jobs reference them, or add one manually." /> : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {companies.map((company) => (
            <Card key={company.id} className="p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-semibold text-zinc-900">{company.name}</h2>
                  <p className="mt-1 text-sm text-zinc-500">{company.industry ?? "Industry unknown"}{company.size ? ` • ${company.size}` : ""}</p>
                </div>
                <Badge tone="blue">{company.open_jobs ?? 0} open</Badge>
              </div>
              {company.overview ? <p className="mt-3 line-clamp-3 text-sm text-zinc-600">{company.overview}</p> : null}
              <div className="mt-4 flex items-center justify-between text-sm">
                <span className="text-zinc-500">{company.applications_count ?? 0} applications</span>
                <Link href={`/companies/${company.id}`} className="font-medium text-zinc-900 hover:underline">Research →</Link>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
