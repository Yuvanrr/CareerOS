"use client";

import { FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Education, Experience, Profile, Skill } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, Select, Textarea } from "@/components/shared/ui";

const emptySkill: Skill = { name: "", proficiency: "", years: null, verified: false };
const emptyExperience: Experience = { title: "", company: "", location: "", employment_type: "full_time", is_current: false, description: "", verified: false };
const emptyEducation: Education = { institution: "", degree: "", field: "", verified: false };

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setProfile(await api.get<Profile>("/profile"));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load profile");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const update = <K extends keyof Profile>(key: K, value: Profile[K]) => {
    setProfile((current) => (current ? { ...current, [key]: value } : current));
  };

  const updateSkill = (index: number, patch: Partial<Skill>) => {
    setProfile((current) => {
      if (!current) return current;
      const skills = [...(current.skills ?? [])];
      skills[index] = { ...skills[index], ...patch };
      return { ...current, skills };
    });
  };

  const updateExperience = (index: number, patch: Partial<Experience>) => {
    setProfile((current) => {
      if (!current) return current;
      const experiences = [...(current.experiences ?? [])];
      experiences[index] = { ...experiences[index], ...patch };
      return { ...current, experiences };
    });
  };

  const updateEducation = (index: number, patch: Partial<Education>) => {
    setProfile((current) => {
      if (!current) return current;
      const education = [...(current.education ?? [])];
      education[index] = { ...education[index], ...patch };
      return { ...current, education };
    });
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!profile) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const payload = {
        ...profile,
        skills: (profile.skills ?? []).filter((skill) => skill.name.trim()),
        experiences: (profile.experiences ?? []).filter((exp) => exp.title.trim()),
        education: (profile.education ?? []).filter((edu) => edu.institution.trim()),
      };
      const saved = await api.put<Profile>("/profile", payload);
      setProfile(saved);
      setMessage("Profile saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <Loading label="Loading career profile…" />;
  if (error && !profile) return <ErrorBox message={error} onRetry={load} />;
  if (!profile) return <EmptyState title="No profile found" />;

  return (
    <form onSubmit={submit} className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <h1 className="text-2xl font-semibold text-zinc-900">Career Profile</h1>
          <p className="mt-1 text-sm text-zinc-500">Verified profile data powers deterministic matching and resume analysis.</p>
        </div>
        <div className="flex items-center gap-3">
          {profile.unverified_items ? <Badge tone="amber">{profile.unverified_items} unverified items</Badge> : null}
          <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Save profile"}</Button>
        </div>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} /> : null}

      <Card>
        <CardHeader title="Personal information" subtitle="Contact and positioning details" />
        <div className="grid gap-4 px-5 py-5 md:grid-cols-2">
          <Field label="Full name"><Input value={profile.full_name ?? ""} onChange={(e) => update("full_name", e.target.value)} /></Field>
          <Field label="Headline"><Input value={profile.headline ?? ""} onChange={(e) => update("headline", e.target.value)} placeholder="Backend Engineer" /></Field>
          <Field label="Email"><Input type="email" value={profile.email ?? ""} onChange={(e) => update("email", e.target.value)} /></Field>
          <Field label="Phone"><Input value={profile.phone ?? ""} onChange={(e) => update("phone", e.target.value)} /></Field>
          <Field label="Location"><Input value={profile.location ?? ""} onChange={(e) => update("location", e.target.value)} /></Field>
          <Field label="Website"><Input value={profile.website ?? ""} onChange={(e) => update("website", e.target.value)} /></Field>
          <Field label="Years of experience"><Input type="number" min={0} step={0.5} value={profile.years_experience ?? ""} onChange={(e) => update("years_experience", e.target.value === "" ? null : Number(e.target.value))} /></Field>
          <Field label="Experience level">
            <Select value={profile.experience_level ?? ""} onChange={(e) => update("experience_level", e.target.value || null)}>
              <option value="">Select…</option>
              {["intern", "junior", "mid", "senior", "lead", "executive"].map((level) => <option key={level} value={level}>{level}</option>)}
            </Select>
          </Field>
          <div className="md:col-span-2"><Field label="Professional summary"><Textarea rows={4} value={profile.summary ?? ""} onChange={(e) => update("summary", e.target.value)} /></Field></div>
        </div>
      </Card>

      <Card>
        <CardHeader title="Preferences" subtitle="Comma-separated values for roles, locations, and employment types" />
        <div className="grid gap-4 px-5 py-5 md:grid-cols-2">
          <Field label="Target roles" hint="e.g. Backend Engineer, Platform Engineer"><Input value={(profile.target_roles ?? []).join(", ")} onChange={(e) => update("target_roles", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))} /></Field>
          <Field label="Preferred locations"><Input value={(profile.preferred_locations ?? []).join(", ")} onChange={(e) => update("preferred_locations", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))} /></Field>
          <Field label="Employment preferences"><Input value={(profile.employment_preferences ?? []).join(", ")} onChange={(e) => update("employment_preferences", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))} /></Field>
          <Field label="Relocation"><Input value={profile.relocation ?? ""} onChange={(e) => update("relocation", e.target.value)} placeholder="Open to relocation" /></Field>
          <Field label="Salary min"><Input type="number" value={profile.salary_min ?? ""} onChange={(e) => update("salary_min", e.target.value === "" ? null : Number(e.target.value))} /></Field>
          <Field label="Salary max"><Input type="number" value={profile.salary_max ?? ""} onChange={(e) => update("salary_max", e.target.value === "" ? null : Number(e.target.value))} /></Field>
          <Field label="Salary currency"><Input value={profile.salary_currency ?? ""} onChange={(e) => update("salary_currency", e.target.value)} placeholder="USD" /></Field>
          <div className="md:col-span-2"><Field label="Career objective"><Textarea rows={3} value={profile.career_objective ?? ""} onChange={(e) => update("career_objective", e.target.value)} /></Field></div>
        </div>
      </Card>

      <Card>
        <CardHeader title="Skills" subtitle="Mark imported/AI-extracted items as verified only after review" action={<Button type="button" variant="secondary" onClick={() => update("skills", [...(profile.skills ?? []), { ...emptySkill }])}>Add skill</Button>} />
        <div className="space-y-3 px-5 py-5">
          {(profile.skills ?? []).length === 0 ? <p className="text-sm text-zinc-500">No skills yet.</p> : null}
          {(profile.skills ?? []).map((skill, index) => (
            <div key={skill.id ?? index} className="grid gap-3 rounded-lg border border-zinc-200 p-3 md:grid-cols-[1fr_160px_120px_auto]">
              <Input placeholder="Skill name" value={skill.name} onChange={(e) => updateSkill(index, { name: e.target.value })} />
              <Select value={skill.proficiency ?? ""} onChange={(e) => updateSkill(index, { proficiency: e.target.value || null })}>
                <option value="">Proficiency</option>
                {["beginner", "intermediate", "advanced", "expert"].map((p) => <option key={p} value={p}>{p}</option>)}
              </Select>
              <Input type="number" min={0} step={0.5} placeholder="Years" value={skill.years ?? ""} onChange={(e) => updateSkill(index, { years: e.target.value === "" ? null : Number(e.target.value) })} />
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-2 text-sm text-zinc-600"><input type="checkbox" checked={Boolean(skill.verified)} onChange={(e) => updateSkill(index, { verified: e.target.checked })} />Verified</label>
                <Button type="button" variant="ghost" onClick={() => update("skills", (profile.skills ?? []).filter((_, i) => i !== index))}>Remove</Button>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <CardHeader title="Experience" subtitle="Roles, internships, and relevant work history" action={<Button type="button" variant="secondary" onClick={() => update("experiences", [...(profile.experiences ?? []), { ...emptyExperience }])}>Add experience</Button>} />
        <div className="space-y-4 px-5 py-5">
          {(profile.experiences ?? []).length === 0 ? <p className="text-sm text-zinc-500">No experience added.</p> : null}
          {(profile.experiences ?? []).map((exp, index) => (
            <div key={exp.id ?? index} className="space-y-3 rounded-lg border border-zinc-200 p-4">
              <div className="grid gap-3 md:grid-cols-3">
                <Input placeholder="Title" value={exp.title} onChange={(e) => updateExperience(index, { title: e.target.value })} />
                <Input placeholder="Company" value={exp.company ?? ""} onChange={(e) => updateExperience(index, { company: e.target.value })} />
                <Input placeholder="Location" value={exp.location ?? ""} onChange={(e) => updateExperience(index, { location: e.target.value })} />
                <Select value={exp.employment_type ?? ""} onChange={(e) => updateExperience(index, { employment_type: e.target.value || null })}>
                  <option value="">Employment type</option>
                  {["full_time", "part_time", "contract", "internship", "freelance", "temporary"].map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
                </Select>
                <Input type="date" value={exp.start_date ?? ""} onChange={(e) => updateExperience(index, { start_date: e.target.value || null })} />
                <Input type="date" value={exp.end_date ?? ""} disabled={exp.is_current} onChange={(e) => updateExperience(index, { end_date: e.target.value || null })} />
              </div>
              <div className="flex flex-wrap items-center gap-4">
                <label className="flex items-center gap-2 text-sm text-zinc-600"><input type="checkbox" checked={Boolean(exp.is_current)} onChange={(e) => updateExperience(index, { is_current: e.target.checked, end_date: e.target.checked ? null : exp.end_date })} />Current role</label>
                <label className="flex items-center gap-2 text-sm text-zinc-600"><input type="checkbox" checked={Boolean(exp.verified)} onChange={(e) => updateExperience(index, { verified: e.target.checked })} />Verified</label>
                <Button type="button" variant="ghost" className="ml-auto" onClick={() => update("experiences", (profile.experiences ?? []).filter((_, i) => i !== index))}>Remove</Button>
              </div>
              <Textarea rows={3} placeholder="Description and achievements" value={exp.description ?? ""} onChange={(e) => updateExperience(index, { description: e.target.value })} />
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <CardHeader title="Education" subtitle="Degrees, bootcamps, and relevant coursework" action={<Button type="button" variant="secondary" onClick={() => update("education", [...(profile.education ?? []), { ...emptyEducation }])}>Add education</Button>} />
        <div className="space-y-3 px-5 py-5">
          {(profile.education ?? []).length === 0 ? <p className="text-sm text-zinc-500">No education added.</p> : null}
          {(profile.education ?? []).map((edu, index) => (
            <div key={edu.id ?? index} className="grid gap-3 rounded-lg border border-zinc-200 p-3 md:grid-cols-[1fr_1fr_1fr_auto]">
              <Input placeholder="Institution" value={edu.institution} onChange={(e) => updateEducation(index, { institution: e.target.value })} />
              <Input placeholder="Degree" value={edu.degree ?? ""} onChange={(e) => updateEducation(index, { degree: e.target.value })} />
              <Input placeholder="Field" value={edu.field ?? ""} onChange={(e) => updateEducation(index, { field: e.target.value })} />
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-2 text-sm text-zinc-600"><input type="checkbox" checked={Boolean(edu.verified)} onChange={(e) => updateEducation(index, { verified: e.target.checked })} />Verified</label>
                <Button type="button" variant="ghost" onClick={() => update("education", (profile.education ?? []).filter((_, i) => i !== index))}>Remove</Button>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </form>
  );
}
