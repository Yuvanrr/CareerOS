"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Application } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, Select, Textarea } from "@/components/shared/ui";

const STATUSES = ["interested", "shortlisted", "preparing", "applied", "assessment", "interview", "offer", "rejected", "withdrawn", "archived"];

export default function ApplicationDetailPage() {
  const params = useParams();
  const applicationId = String(params.id);
  const [application, setApplication] = useState<Application | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [interview, setInterview] = useState({ interview_type: "", scheduled_at: "", notes: "" });
  const [followup, setFollowup] = useState({ due_at: "", note: "" });

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setApplication(await api.get<Application>(`/applications/${applicationId}`));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load application");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [applicationId]);

  const update = async (patch: Partial<Application>) => {
    if (!application) return;
    setSaving(true);
    try {
      const updated = await api.patch<Application>(`/applications/${application.id}`, patch);
      setApplication(updated);
      setMessage("Application updated.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update application");
    } finally {
      setSaving(false);
    }
  };

  const addNote = async (event: FormEvent) => {
    event.preventDefault();
    if (!application || !note.trim()) return;
    try {
      await api.post<Application>(`/applications/${application.id}/activities`, { activity_type: "note", message: note });
      setNote("");
      setMessage("Note added.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add note");
    }
  };

  const addInterview = async (event: FormEvent) => {
    event.preventDefault();
    if (!application) return;
    try {
      await api.post<Application>(`/applications/${application.id}/interviews`, { interview_type: interview.interview_type || null, scheduled_at: interview.scheduled_at ? new Date(interview.scheduled_at).toISOString() : null, notes: interview.notes || null });
      setInterview({ interview_type: "", scheduled_at: "", notes: "" });
      setMessage("Interview scheduled.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to schedule interview");
    }
  };

  const addFollowup = async (event: FormEvent) => {
    event.preventDefault();
    if (!application || !followup.due_at) return;
    try {
      await api.post<Application>(`/applications/${application.id}/followups`, { due_at: new Date(followup.due_at).toISOString(), note: followup.note || null });
      setFollowup({ due_at: "", note: "" });
      setMessage("Follow-up scheduled.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to schedule follow-up");
    }
  };

  if (loading) return <Loading label="Loading application…" />;
  if (error && !application) return <ErrorBox message={error} onRetry={load} />;
  if (!application) return <EmptyState title="Application not found" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
        <div>
          <Link href="/applications" className="text-sm text-zinc-500 hover:text-zinc-900">← Back to applications</Link>
          <h1 className="mt-2 text-2xl font-semibold text-zinc-900">{application.title}</h1>
          <p className="mt-1 text-sm text-zinc-500">{application.company_name}{application.source_url ? ` • ${application.source_url}` : ""}</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone={application.status === "offer" ? "green" : application.status === "rejected" ? "red" : "blue"}>{application.status}</Badge>
          <Select value={application.status} disabled={saving} onChange={(e) => update({ status: e.target.value })} className="w-40">
            {STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
          </Select>
        </div>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} /> : null}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card>
            <CardHeader title="Details" />
            <div key={application.id} className="grid gap-4 px-5 py-5 md:grid-cols-2">
              <Field label="Applied at"><Input type="date" value={application.applied_at ?? ""} onChange={(e) => update({ applied_at: e.target.value || null })} /></Field>
              <Field label="Rejection reason"><Input defaultValue={application.rejection_reason ?? ""} onBlur={(e) => { if (e.target.value !== (application.rejection_reason ?? "")) void update({ rejection_reason: e.target.value || null }); }} /></Field>
              <Field label="Recruiter name"><Input defaultValue={application.recruiter_name ?? ""} onBlur={(e) => { if (e.target.value !== (application.recruiter_name ?? "")) void update({ recruiter_name: e.target.value || null }); }} /></Field>
              <Field label="Recruiter email"><Input type="email" defaultValue={application.recruiter_email ?? ""} onBlur={(e) => { if (e.target.value !== (application.recruiter_email ?? "")) void update({ recruiter_email: e.target.value || null }); }} /></Field>
              <div className="md:col-span-2"><Field label="Notes"><Textarea rows={5} defaultValue={application.notes ?? ""} onBlur={(e) => { if (e.target.value !== (application.notes ?? "")) void update({ notes: e.target.value }); }} /></Field></div>
            </div>
          </Card>

          <Card>
            <CardHeader title="Activity timeline" subtitle="Status changes, notes, interviews, and follow-ups" />
            <form onSubmit={addNote} className="flex gap-2 border-b border-zinc-100 px-5 py-4">
              <Input placeholder="Add a note…" value={note} onChange={(e) => setNote(e.target.value)} />
              <Button type="submit" variant="secondary">Add note</Button>
            </form>
            <div className="divide-y divide-zinc-100">
              {(application.activities ?? []).length === 0 ? <p className="px-5 py-6 text-sm text-zinc-500">No activity yet.</p> : null}
              {[...(application.activities ?? [])].reverse().map((activity) => (
                <div key={activity.id} className="flex items-start justify-between gap-4 px-5 py-3">
                  <div><Badge tone={activity.activity_type === "status_change" ? "blue" : "zinc"}>{activity.activity_type}</Badge><p className="mt-2 text-sm text-zinc-700">{activity.message}</p></div>
                  <span className="whitespace-nowrap text-xs text-zinc-400">{new Date(activity.created_at).toLocaleString()}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader title="Interviews" />
            <form onSubmit={addInterview} className="space-y-3 px-5 py-4">
              <Input placeholder="Type (phone, technical, onsite)" value={interview.interview_type} onChange={(e) => setInterview({ ...interview, interview_type: e.target.value })} />
              <Input type="datetime-local" value={interview.scheduled_at} onChange={(e) => setInterview({ ...interview, scheduled_at: e.target.value })} />
              <Textarea rows={2} placeholder="Notes" value={interview.notes} onChange={(e) => setInterview({ ...interview, notes: e.target.value })} />
              <Button type="submit" variant="secondary">Schedule interview</Button>
            </form>
            <div className="divide-y divide-zinc-100 border-t border-zinc-100">
              {(application.interviews ?? []).map((item: any) => (
                <div key={item.id} className="px-5 py-3 text-sm">
                  <div className="flex items-center justify-between"><span className="font-medium text-zinc-900">{item.interview_type ?? "Interview"}</span><Badge tone={item.status === "completed" ? "green" : "amber"}>{item.status}</Badge></div>
                  <p className="mt-1 text-zinc-500">{item.scheduled_at ? new Date(item.scheduled_at).toLocaleString() : "Unscheduled"}</p>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <CardHeader title="Follow-ups" />
            <form onSubmit={addFollowup} className="space-y-3 px-5 py-4">
              <Input type="datetime-local" required value={followup.due_at} onChange={(e) => setFollowup({ ...followup, due_at: e.target.value })} />
              <Textarea rows={2} placeholder="Follow-up note" value={followup.note} onChange={(e) => setFollowup({ ...followup, note: e.target.value })} />
              <Button type="submit" variant="secondary">Schedule follow-up</Button>
            </form>
            <div className="divide-y divide-zinc-100 border-t border-zinc-100">
              {(application.followups ?? []).map((item: any) => (
                <div key={item.id} className="px-5 py-3 text-sm">
                  <div className="flex items-center justify-between"><span className="font-medium text-zinc-900">{new Date(item.due_at).toLocaleString()}</span><Badge tone={item.status === "done" ? "green" : "amber"}>{item.status}</Badge></div>
                  {item.note ? <p className="mt-1 text-zinc-600">{item.note}</p> : null}
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
