"use client";

import Link from "next/link";
import { FormEvent, useEffect, useRef, useState } from "react";
import { api, ApiError, exportUrl } from "@/lib/api";
import { Paginated, Resume } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading } from "@/components/shared/ui";

export default function ResumesPage() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [title, setTitle] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.get<Paginated<Resume>>("/resumes?page_size=100");
      setResumes(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load resumes");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const upload = async (event: FormEvent) => {
    event.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) {
      setError("Choose a PDF, DOCX, TXT, or Markdown resume.");
      return;
    }
    setUploading(true);
    setError(null);
    setMessage(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      if (title) formData.append("title", title);
      await api.post<Resume>("/resumes", formData);
      setTitle("");
      if (fileRef.current) fileRef.current.value = "";
      setMessage("Resume uploaded and stored locally.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to upload resume");
    } finally {
      setUploading(false);
    }
  };

  if (loading) return <Loading label="Loading resumes…" />;
  if (error && resumes.length === 0) return <ErrorBox message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">Resumes</h1>
        <p className="mt-1 text-sm text-zinc-500">Original documents are preserved locally; tailored versions require approval.</p>
      </div>

      <Card>
        <CardHeader title="Upload resume" subtitle="PDF, DOCX, TXT, or Markdown up to the configured size limit" />
        <form onSubmit={upload} className="grid gap-4 px-5 py-5 md:grid-cols-[1fr_1fr_auto] md:items-end">
          <Field label="Title"><Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Backend resume" /></Field>
          <Field label="File"><Input ref={fileRef} type="file" accept=".pdf,.docx,.txt,.md" required /></Field>
          <Button type="submit" disabled={uploading}>{uploading ? "Uploading…" : "Upload"}</Button>
        </form>
      </Card>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} onRetry={load} /> : null}

      {resumes.length === 0 ? (
        <EmptyState title="No resumes yet" description="Upload a resume to extract text, analyze ATS readiness, and create job-specific drafts." />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {resumes.map((resume) => (
            <Card key={resume.id} className="p-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="text-lg font-semibold text-zinc-900">{resume.title}</h2>
                  <p className="mt-1 text-sm text-zinc-500">{resume.original_filename ?? "Uploaded document"} • {resume.file_type?.toUpperCase()}</p>
                </div>
                <Badge tone={resume.status === "active" ? "green" : "zinc"}>{resume.status}</Badge>
              </div>
              <div className="mt-4 flex flex-wrap items-center gap-2 text-sm">
                <span className="text-zinc-500">{resume.version_count ?? 0} version(s)</span>
                <Link href={`/resumes/${resume.id}`} className="rounded-lg bg-zinc-950 px-3 py-1.5 font-medium text-white hover:bg-zinc-800">Open</Link>
                <a className="rounded-lg border border-zinc-300 px-3 py-1.5 font-medium text-zinc-700 hover:bg-zinc-50" href={exportUrl(`/resumes/${resume.id}/export?format=pdf`)}>PDF</a>
                <a className="rounded-lg border border-zinc-300 px-3 py-1.5 font-medium text-zinc-700 hover:bg-zinc-50" href={exportUrl(`/resumes/${resume.id}/export?format=docx`)}>DOCX</a>
              </div>
            </Card>
          ))}
        </div>
      )}
      <p className="text-sm text-zinc-500">{total} resume{total === 1 ? "" : "s"} stored.</p>
    </div>
  );
}
