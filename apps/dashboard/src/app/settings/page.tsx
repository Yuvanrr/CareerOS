"use client";

import { FormEvent, useEffect, useState } from "react";
import { api, ApiError, exportUrl } from "@/lib/api";
import { AIStatus, Plugin } from "@/types";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorBox, Field, Input, Loading, Select } from "@/components/shared/ui";

interface SettingsResponse {
  ai: { provider: string; enabled: boolean; config: Record<string, any> };
  storage: Record<string, string>;
  preferences: Record<string, any>;
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [ai, setAi] = useState<AIStatus | null>(null);
  const [plugins, setPlugins] = useState<Plugin[]>([]);
  const [aiForm, setAiForm] = useState({ enabled: true, base_url: "http://127.0.0.1:11434", model: "llama3.1" });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [settingsData, aiData, pluginData] = await Promise.all([
        api.get<SettingsResponse>("/settings"),
        api.get<AIStatus>("/ai/status").catch(() => null),
        api.get<Plugin[]>("/plugins"),
      ]);
      setSettings(settingsData);
      setAi(aiData);
      setPlugins(pluginData);
      setAiForm({
        enabled: settingsData.ai.enabled,
        base_url: String(settingsData.ai.config?.base_url ?? aiData?.base_url ?? "http://127.0.0.1:11434"),
        model: String(settingsData.ai.config?.model ?? aiData?.selected_model ?? aiData?.default_model ?? "llama3.1"),
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load settings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveAi = async (event: FormEvent) => {
    event.preventDefault();
    setBusy("ai");
    setError(null);
    try {
      await api.put("/plugins/ai.ollama/config", { enabled: aiForm.enabled, config: { base_url: aiForm.base_url, model: aiForm.model } });
      setMessage("AI configuration saved.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save AI configuration");
    } finally {
      setBusy(null);
    }
  };

  const checkPlugin = async (pluginId: string) => {
    setBusy(pluginId);
    try {
      await api.post(`/plugins/${pluginId}/health`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Health check failed");
    } finally {
      setBusy(null);
    }
  };

  const togglePlugin = async (plugin: Plugin) => {
    setBusy(`toggle-${plugin.id}`);
    try {
      await api.put(`/plugins/${plugin.id}/config`, { enabled: !plugin.enabled, config: {} });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update plugin");
    } finally {
      setBusy(null);
    }
  };

  const deleteData = async () => {
    if (!window.confirm("Delete ALL CareerOS data? This cannot be undone.")) return;
    setBusy("delete");
    try {
      await api.delete("/settings/data?confirm=true");
      setMessage("All data deleted.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete data");
    } finally {
      setBusy(null);
    }
  };

  if (loading) return <Loading label="Loading settings…" />;
  if (error && !settings) return <ErrorBox message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">Settings</h1>
        <p className="mt-1 text-sm text-zinc-500">Local AI provider, plugin health, storage, and privacy controls.</p>
      </div>

      {message ? <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{message}</div> : null}
      {error ? <ErrorBox message={error} /> : null}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Local AI provider" subtitle="Ollama is the default local inference engine" />
          <form onSubmit={saveAi} className="space-y-4 px-5 py-5">
            <label className="flex items-center gap-2 text-sm text-zinc-700"><input type="checkbox" checked={aiForm.enabled} onChange={(e) => setAiForm({ ...aiForm, enabled: e.target.checked })} />Enable Ollama</label>
            <Field label="Base URL"><Input value={aiForm.base_url} onChange={(e) => setAiForm({ ...aiForm, base_url: e.target.value })} /></Field>
            <Field label="Model"><Input value={aiForm.model} onChange={(e) => setAiForm({ ...aiForm, model: e.target.value })} /></Field>
            <div className="flex items-center justify-between rounded-lg bg-zinc-50 px-3 py-2 text-sm">
              <span className="text-zinc-600">Status</span>
              <Badge tone={ai?.available ? "green" : "amber"}>{ai?.available ? "Available" : "Unavailable"}</Badge>
            </div>
            {ai?.error ? <p className="text-sm text-red-600">{ai.error}</p> : null}
            <div className="flex justify-end"><Button type="submit" disabled={busy === "ai"}>{busy === "ai" ? "Saving…" : "Save AI settings"}</Button></div>
          </form>
        </Card>

        <Card>
          <CardHeader title="Plugins" subtitle="Provider adapters are independently replaceable" />
          <div className="divide-y divide-zinc-100">
            {plugins.map((plugin) => (
              <div key={plugin.id} className="flex flex-col gap-3 px-5 py-4 md:flex-row md:items-center md:justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-medium text-zinc-900">{plugin.name}</h3>
                    <Badge tone={plugin.health_status === "healthy" ? "green" : plugin.health_status === "unknown" ? "zinc" : "amber"}>{plugin.health_status}</Badge>
                    {!plugin.enabled ? <Badge tone="red">disabled</Badge> : null}
                  </div>
                  <p className="mt-1 text-xs text-zinc-500">{plugin.id} • v{plugin.version} • {plugin.capabilities.join(", ")}</p>
                  {plugin.last_error ? <p className="mt-1 text-xs text-red-600">{plugin.last_error}</p> : null}
                </div>
                <div className="flex gap-2">
                  <Button variant="secondary" disabled={busy === plugin.id} onClick={() => checkPlugin(plugin.id)}>Check</Button>
                  <Button variant="ghost" disabled={busy === `toggle-${plugin.id}`} onClick={() => togglePlugin(plugin)}>Toggle</Button>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Storage" subtitle="Local-first data locations" />
          <div className="space-y-3 px-5 py-5 text-sm">
            <div className="flex justify-between"><span className="text-zinc-500">Database</span><span className="font-medium">{settings?.storage?.data_dir ?? "data"}</span></div>
            <div className="flex justify-between"><span className="text-zinc-500">Uploads/exports</span><span className="font-medium">{settings?.storage?.upload_dir ?? "data/uploads"}</span></div>
            <div className="flex justify-between"><span className="text-zinc-500">AI provider</span><span className="font-medium">{settings?.ai?.provider ?? "ollama"}</span></div>
          </div>
        </Card>
        <Card>
          <CardHeader title="Data controls" subtitle="Export or delete all local CareerOS data" />
          <div className="flex flex-wrap gap-3 px-5 py-5">
            <a className="rounded-lg border border-zinc-300 bg-white px-4 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-50" href={exportUrl("/settings/export")}>Export JSON</a>
            <Button variant="danger" disabled={busy === "delete"} onClick={deleteData}>{busy === "delete" ? "Deleting…" : "Delete all data"}</Button>
          </div>
        </Card>
      </div>
    </div>
  );
}
