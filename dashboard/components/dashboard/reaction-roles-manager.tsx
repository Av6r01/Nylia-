"use client";

import React, { useCallback, useEffect, useState } from "react";
import { MousePointer2, Plus, Trash2, Send, Copy, EyeOff, History, ArrowUp, ArrowDown, RefreshCcw, Save, Layers } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import type { RRPanel } from "@/types/api";
import { EmbedPreview } from "./embed-preview";

interface Props {
  guildId: string;
  roles: any[];
  channels: any[];
}

type DraftOption = { role_id: string; emoji: string; label: string; description: string; group: string };

const emptyDraft = (): any => ({
  id: null,
  channel_id: "",
  mode: "button",
  enabled: true,
  title: "Self Roles",
  description: "Pick your roles below:",
  colorHex: "#5865F2",
  image_url: "",
  thumbnail_url: "",
  footer_text: "",
  options: [] as DraftOption[],
  settings: {
    policy: "any",
    remove_on_unreact: true,
    remove_reaction_on_claim: false,
    button_mode: "toggle",
    min_select: 0,
    max_select: null as number | null,
    placeholder: "Choose your roles",
    required_role_ids: [] as string[],
    excluded_role_ids: [] as string[],
    max_roles: null as number | null,
    log_channel_id: null as string | null,
  },
});

function draftFromPanel(p: RRPanel): any {
  return {
    ...emptyDraft(),
    id: p.id,
    channel_id: p.channel_id ?? "",
    mode: p.mode,
    enabled: p.enabled,
    title: p.title,
    description: p.description,
    colorHex: `#${(p.color || 0x5865f2).toString(16).padStart(6, "0")}`,
    image_url: p.image_url ?? "",
    thumbnail_url: p.thumbnail_url ?? "",
    footer_text: p.footer_text ?? "",
    options: (p.options ?? []).map((o) => ({
      role_id: o.role_id,
      emoji: o.emoji ?? "",
      label: o.label ?? "",
      description: o.description ?? "",
      group: o.group ?? "",
    })),
    settings: { ...emptyDraft().settings, ...(p.settings ?? {}) },
  };
}

function payloadFromDraft(d: any): any {
  return {
    channel_id: d.channel_id || null,
    mode: d.mode,
    enabled: d.enabled,
    title: d.title,
    description: d.description,
    color: d.colorHex,
    image_url: d.image_url || null,
    thumbnail_url: d.thumbnail_url || null,
    footer_text: d.footer_text || null,
    options: d.options.map((o: DraftOption) => ({
      role_id: o.role_id,
      emoji: o.emoji || null,
      label: o.label || null,
      description: o.description || null,
      group: o.group || null,
    })),
    settings: {
      ...d.settings,
      log_channel_id: d.settings.log_channel_id || null,
      max_roles: d.settings.max_roles === "" ? null : d.settings.max_roles,
      max_select: d.settings.max_select === "" ? null : d.settings.max_select,
    },
  };
}

export function ReactionRolesManager({ guildId, roles, channels }: Props) {
  const [panels, setPanels] = useState<RRPanel[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState<any>(emptyDraft());
  const [logsFor, setLogsFor] = useState<number | null>(null);
  const [logs, setLogs] = useState<any[]>([]);

  const filteredRoles = roles.filter((r) => r.name !== "@everyone");
  const roleName = (id: string) => filteredRoles.find((r) => String(r.id) === String(id))?.name ?? id;

  const load = useCallback(async () => {
    try {
      const data = await api.getRRPanels(guildId);
      setPanels(data.panels ?? []);
    } catch {
      toast.error("Could not load reaction-role panels.");
    } finally {
      setLoading(false);
    }
  }, [guildId]);

  useEffect(() => {
    load();
  }, [load]);

  const set = (patch: any) => setDraft((d: any) => ({ ...d, ...patch }));
  const setSettings = (patch: any) => setDraft((d: any) => ({ ...d, settings: { ...d.settings, ...patch } }));
  const setOption = (idx: number, patch: Partial<DraftOption>) =>
    setDraft((d: any) => ({
      ...d,
      options: d.options.map((o: DraftOption, i: number) => (i === idx ? { ...o, ...patch } : o)),
    }));
  const moveOption = (idx: number, dir: number) =>
    setDraft((d: any) => {
      const next = [...d.options];
      const target = idx + dir;
      if (target < 0 || target >= next.length) return d;
      [next[idx], next[target]] = [next[target], next[idx]];
      return { ...d, options: next };
    });

  const save = async (publishAfter = false) => {
    if (!draft.title.trim()) return toast.error("Give the panel a title.");
    if (draft.options.length === 0) return toast.error("Add at least one role option.");
    if (draft.options.some((o: DraftOption) => !o.role_id)) return toast.error("Every option needs a role.");
    setBusy(true);
    try {
      const payload = payloadFromDraft(draft);
      const saved: RRPanel = draft.id
        ? await api.updateRRPanel(guildId, draft.id, payload)
        : await api.createRRPanel(guildId, payload);
      setDraft(draftFromPanel(saved));
      await load();
      toast.success(draft.id ? "Panel updated." : "Panel created.");
      if (publishAfter) {
        if (!draft.channel_id && !saved.channel_id) {
          toast.error("Pick a channel before publishing.");
        } else {
          const pub = await api.publishRRPanel(guildId, saved.id, draft.channel_id || saved.channel_id);
          toast.success(`Published (message ${pub.message_id}).`);
          await load();
          setDraft((d: any) => ({ ...d, id: saved.id }));
        }
      }
    } catch (e: any) {
      toast.error(e?.message || "Could not save panel.");
    } finally {
      setBusy(false);
    }
  };

  const publishExisting = async (p: RRPanel) => {
    if (!p.channel_id) return toast.error("This panel has no channel yet — open it, pick a channel, and save first.");
    setBusy(true);
    try {
      const pub = await api.publishRRPanel(guildId, p.id, p.channel_id);
      toast.success(`Published (message ${pub.message_id}).`);
      await load();
    } catch (e: any) {
      toast.error(e?.message || "Publish failed.");
    } finally {
      setBusy(false);
    }
  };

  const previewEmbed = {
    title: draft.title,
    description: draft.description,
    color: draft.colorHex,
    image: draft.image_url || null,
    thumbnail: draft.thumbnail_url || null,
    footer: draft.footer_text ? { text: draft.footer_text } : null,
    fields:
      draft.options.length > 0
        ? [
            {
              name: "Roles",
              value: draft.options
                .map((o: DraftOption) => `${o.emoji ? `${o.emoji} ` : ""}${o.label || roleName(o.role_id)}${o.group ? ` · ${o.group}` : ""}`)
                .join("\n"),
              inline: false,
            },
          ]
        : [],
  };

  const toggleRoleList = (key: "required_role_ids" | "excluded_role_ids", roleId: string, on: boolean) => {
    const current: string[] = draft.settings[key] ?? [];
    setSettings({
      [key]: on ? [...new Set([...current, roleId])] : current.filter((x) => x !== roleId),
    });
  };

  if (loading)
    return (
      <div className="flex items-center justify-center py-16">
        <RefreshCcw className="h-6 w-6 animate-spin text-primary" />
      </div>
    );

  return (
    <div className="space-y-6">
      {/* Existing panels */}
      <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-white flex items-center gap-2">
            <Layers className="h-5 w-5 text-primary" /> Role Panels ({panels.length})
          </h3>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setDraft(emptyDraft())}
            className="gap-1"
          >
            <Plus className="h-4 w-4" /> New panel
          </Button>
        </div>
        {panels.length === 0 ? (
          <p className="text-sm text-slate-500 italic">No panels yet — create one below. Reaction, button, and select-menu modes are all supported.</p>
        ) : (
          <div className="space-y-2">
            {panels.map((p) => (
              <div key={p.id} className="flex flex-wrap items-center gap-3 p-3 rounded-xl bg-slate-900/40 border border-slate-800">
                <button
                  className="text-left min-w-[180px] flex-1"
                  onClick={() => {
                    setDraft(draftFromPanel(p));
                    setLogsFor(null);
                  }}
                >
                  <span className="block font-bold text-white text-sm">{p.title}</span>
                  <span className="block text-xs text-slate-500">
                    {p.mode} · {p.options.length} role(s) · {p.message_id ? `published · msg ${p.message_id}` : "draft"} · {p.enabled ? "enabled" : "disabled"}
                  </span>
                </button>
                <Button size="sm" variant="secondary" disabled={busy} onClick={() => publishExisting(p)} className="gap-1">
                  <Send className="h-3.5 w-3.5" /> {p.message_id ? "Update" : "Publish"}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={busy || !p.message_id}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      await api.unpublishRRPanel(guildId, p.id, true);
                      toast.success("Panel unpublished and its message deleted.");
                      await load();
                    } catch (e: any) {
                      toast.error(e?.message || "Unpublish failed.");
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="gap-1 text-slate-300"
                >
                  <EyeOff className="h-3.5 w-3.5" /> Unpublish
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      const clone = await api.duplicateRRPanel(guildId, p.id);
                      toast.success("Panel duplicated as a disabled draft.");
                      await load();
                      setDraft(draftFromPanel(clone));
                    } catch (e: any) {
                      toast.error(e?.message || "Duplicate failed.");
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="gap-1 text-slate-300"
                >
                  <Copy className="h-3.5 w-3.5" /> Duplicate
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={busy}
                  onClick={async () => {
                    if (logsFor === p.id) {
                      setLogsFor(null);
                      return;
                    }
                    try {
                      const res = await api.getRRPanelLogs(guildId, p.id);
                      setLogs(res.logs ?? []);
                      setLogsFor(p.id);
                    } catch {
                      toast.error("Could not load panel history.");
                    }
                  }}
                  className="gap-1 text-slate-300"
                >
                  <History className="h-3.5 w-3.5" /> History
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={busy}
                  onClick={async () => {
                    if (!window.confirm(`Delete panel “${p.title}”? This cannot be undone.`)) return;
                    setBusy(true);
                    try {
                      await api.deleteRRPanel(guildId, p.id, false);
                      toast.success("Panel deleted.");
                      if (draft.id === p.id) setDraft(emptyDraft());
                      await load();
                    } catch (e: any) {
                      toast.error(e?.message || "Delete failed.");
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="text-red-400 hover:text-red-300 hover:bg-red-400/10"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
                {logsFor === p.id ? (
                  <div className="w-full rounded-lg bg-black/30 border border-slate-800 p-3 text-xs text-slate-300 max-h-40 overflow-y-auto">
                    {logs.length === 0 ? (
                      <span className="italic text-slate-500">No assignments recorded yet.</span>
                    ) : (
                      logs.map((l) => (
                        <div key={l.id}>
                          {l.action === "add" ? "+" : "−"} role {roleName(l.role_id)} → user {l.user_id}
                        </div>
                      ))
                    )}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Editor */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-4 bg-[#141B2D] border border-slate-800 rounded-3xl p-6">
          <h3 className="font-bold text-white flex items-center gap-2">
            <MousePointer2 className="h-5 w-5 text-primary" /> {draft.id ? "Edit panel" : "Create panel"}
          </h3>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <label className="text-xs font-bold text-slate-400">Interaction type</label>
              <Select value={draft.mode} onValueChange={(v) => set({ mode: v })}>
                <SelectTrigger className="bg-slate-900/50 border-slate-800"><SelectValue /></SelectTrigger>
                <SelectContent className="bg-slate-900 border-slate-800">
                  <SelectItem value="reaction">Reaction</SelectItem>
                  <SelectItem value="button">Buttons</SelectItem>
                  <SelectItem value="select">Select menu</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1">
              <label className="text-xs font-bold text-slate-400">Channel</label>
              <Select value={draft.channel_id} onValueChange={(v) => set({ channel_id: v })}>
                <SelectTrigger className="bg-slate-900/50 border-slate-800"><SelectValue placeholder="Select channel…" /></SelectTrigger>
                <SelectContent className="bg-slate-900 border-slate-800 max-h-[250px]">
                  {channels.map((ch: any) => (
                    <SelectItem key={ch.id} value={String(ch.id)}>#{ch.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-[1fr_130px] gap-3">
            <Input value={draft.title} onChange={(e) => set({ title: e.target.value })} placeholder="Panel title" className="bg-slate-900/50 border-slate-800" />
            <Input type="color" value={draft.colorHex} onChange={(e) => set({ colorHex: e.target.value })} className="bg-slate-900/50 border-slate-800 h-10 p-1" />
          </div>
          <Textarea value={draft.description} onChange={(e) => set({ description: e.target.value })} placeholder="Panel description" className="bg-slate-900/50 border-slate-800" rows={3} />
          <div className="grid grid-cols-2 gap-3">
            <Input value={draft.image_url} onChange={(e) => set({ image_url: e.target.value })} placeholder="Image URL (optional)" className="bg-slate-900/50 border-slate-800" />
            <Input value={draft.thumbnail_url} onChange={(e) => set({ thumbnail_url: e.target.value })} placeholder="Thumbnail URL (optional)" className="bg-slate-900/50 border-slate-800" />
          </div>
          <Input value={draft.footer_text} onChange={(e) => set({ footer_text: e.target.value })} placeholder="Footer text (optional)" className="bg-slate-900/50 border-slate-800" />

          <div className="flex items-center justify-between rounded-xl bg-slate-900/40 border border-slate-800 px-4 py-3">
            <span className="text-sm text-slate-300">Panel enabled</span>
            <Switch checked={draft.enabled} onCheckedChange={(v) => set({ enabled: v })} />
          </div>

          {draft.mode === "reaction" ? (
            <div className="space-y-3 rounded-xl bg-slate-900/40 border border-slate-800 p-4">
              <label className="text-xs font-bold text-slate-400">Reaction policy</label>
              <Select value={draft.settings.policy} onValueChange={(v) => setSettings({ policy: v })}>
                <SelectTrigger className="bg-slate-900/50 border-slate-800"><SelectValue /></SelectTrigger>
                <SelectContent className="bg-slate-900 border-slate-800">
                  <SelectItem value="any">Any — react to claim, un-react to remove</SelectItem>
                  <SelectItem value="unique">Unique — only one emoji&apos;s roles at a time</SelectItem>
                  <SelectItem value="once">Once — claim once, then locked</SelectItem>
                </SelectContent>
              </Select>
              <label className="flex items-center gap-2 text-sm text-slate-300">
                <Switch checked={draft.settings.remove_on_unreact} onCheckedChange={(v) => setSettings({ remove_on_unreact: v })} /> Remove role when the reaction is taken away
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-300">
                <Switch checked={draft.settings.remove_reaction_on_claim} onCheckedChange={(v) => setSettings({ remove_reaction_on_claim: v })} /> Remove the member&apos;s reaction after claiming
              </label>
            </div>
          ) : null}

          {draft.mode === "button" ? (
            <div className="space-y-2 rounded-xl bg-slate-900/40 border border-slate-800 p-4">
              <label className="text-xs font-bold text-slate-400">Button behaviour</label>
              <Select value={draft.settings.button_mode} onValueChange={(v) => setSettings({ button_mode: v })}>
                <SelectTrigger className="bg-slate-900/50 border-slate-800"><SelectValue /></SelectTrigger>
                <SelectContent className="bg-slate-900 border-slate-800">
                  <SelectItem value="toggle">Toggle (add ⇄ remove)</SelectItem>
                  <SelectItem value="add_only">Add only</SelectItem>
                  <SelectItem value="remove_only">Remove only</SelectItem>
                </SelectContent>
              </Select>
            </div>
          ) : null}

          {draft.mode === "select" ? (
            <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-900/40 border border-slate-800 p-4">
              <div className="space-y-1">
                <label className="text-xs font-bold text-slate-400">Min selections</label>
                <Input type="number" min={0} value={draft.settings.min_select} onChange={(e) => setSettings({ min_select: Number(e.target.value || 0) })} className="bg-slate-900/50 border-slate-800" />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-bold text-slate-400">Max selections (blank = all)</label>
                <Input type="number" min={1} value={draft.settings.max_select ?? ""} onChange={(e) => setSettings({ max_select: e.target.value === "" ? null : Number(e.target.value) })} className="bg-slate-900/50 border-slate-800" />
              </div>
              <div className="col-span-2">
                <Input value={draft.settings.placeholder} onChange={(e) => setSettings({ placeholder: e.target.value })} placeholder="Select placeholder" className="bg-slate-900/50 border-slate-800" />
              </div>
            </div>
          ) : null}

          {/* Options */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-white">Role options</span>
              <Button
                size="sm"
                variant="secondary"
                disabled={draft.options.length >= 25}
                onClick={() => set({ options: [...draft.options, { role_id: "", emoji: "", label: "", description: "", group: "" }] })}
                className="gap-1"
              >
                <Plus className="h-3.5 w-3.5" /> Add role
              </Button>
            </div>
            {draft.options.length === 0 ? (
              <p className="text-xs text-slate-500 italic">No options yet. Roles with admin/moderation permissions, managed roles, and @everyone are refused by the server.</p>
            ) : (
              draft.options.map((opt: DraftOption, idx: number) => (
                <div key={idx} className="rounded-xl bg-slate-900/40 border border-slate-800 p-3 space-y-2">
                  <div className="grid grid-cols-[64px_1fr] gap-2">
                    <Input value={opt.emoji} onChange={(e) => setOption(idx, { emoji: e.target.value })} placeholder="😀" maxLength={32} className="bg-slate-900/50 border-slate-800" />
                    <Select value={opt.role_id} onValueChange={(v) => setOption(idx, { role_id: v })}>
                      <SelectTrigger className="bg-slate-900/50 border-slate-800"><SelectValue placeholder="Select role…" /></SelectTrigger>
                      <SelectContent className="bg-slate-900 border-slate-800 max-h-[250px]">
                        {filteredRoles.map((r: any) => (
                          <SelectItem key={r.id} value={String(r.id)} disabled={draft.options.some((o: DraftOption, j: number) => j !== idx && o.role_id === String(r.id))}>
                            {r.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="grid grid-cols-[1fr_120px] gap-2">
                    <Input value={opt.label} onChange={(e) => setOption(idx, { label: e.target.value })} placeholder="Button / option label (defaults to role name)" className="bg-slate-900/50 border-slate-800" />
                    <Input value={opt.group} onChange={(e) => setOption(idx, { group: e.target.value })} placeholder="Group (exclusive)" className="bg-slate-900/50 border-slate-800" />
                  </div>
                  <Input value={opt.description} onChange={(e) => setOption(idx, { description: e.target.value })} placeholder="Description (select menus)" className="bg-slate-900/50 border-slate-800" />
                  <div className="flex gap-1 justify-end">
                    <Button size="sm" variant="ghost" onClick={() => moveOption(idx, -1)} disabled={idx === 0}><ArrowUp className="h-3.5 w-3.5" /></Button>
                    <Button size="sm" variant="ghost" onClick={() => moveOption(idx, 1)} disabled={idx === draft.options.length - 1}><ArrowDown className="h-3.5 w-3.5" /></Button>
                    <Button size="sm" variant="ghost" className="text-red-400" onClick={() => set({ options: draft.options.filter((_: any, i: number) => i !== idx) })}><Trash2 className="h-3.5 w-3.5" /></Button>
                  </div>
                </div>
              ))
            )}
            <p className="text-[11px] text-slate-500">Options sharing a group name are exclusive: claiming one removes the others.</p>
          </div>

          {/* Advanced rules */}
          <div className="space-y-3 rounded-xl bg-slate-900/40 border border-slate-800 p-4">
            <span className="text-sm font-bold text-white">Advanced rules</span>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="text-xs font-bold text-slate-400">Max roles from this panel (blank = unlimited)</label>
                <Input type="number" min={1} value={draft.settings.max_roles ?? ""} onChange={(e) => setSettings({ max_roles: e.target.value === "" ? null : Number(e.target.value) })} className="bg-slate-900/50 border-slate-800" />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-bold text-slate-400">Log channel (optional)</label>
                <Select value={draft.settings.log_channel_id || "none"} onValueChange={(v) => setSettings({ log_channel_id: v === "none" ? null : v })}>
                  <SelectTrigger className="bg-slate-900/50 border-slate-800"><SelectValue placeholder="No logging channel" /></SelectTrigger>
                  <SelectContent className="bg-slate-900 border-slate-800 max-h-[250px]">
                    <SelectItem value="none">No logging channel</SelectItem>
                    {channels.map((ch: any) => (
                      <SelectItem key={ch.id} value={String(ch.id)}>#{ch.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div>
              <span className="text-xs font-bold text-slate-400">Must already have ALL of these roles</span>
              <div className="flex flex-wrap gap-x-4 gap-y-1 mt-1 max-h-28 overflow-y-auto">
                {filteredRoles.map((r: any) => (
                  <label key={r.id} className="flex items-center gap-1.5 text-[13px] text-slate-300 cursor-pointer">
                    <input type="checkbox" className="accent-iris-500" checked={(draft.settings.required_role_ids ?? []).includes(String(r.id))} onChange={(e) => toggleRoleList("required_role_ids", String(r.id), e.target.checked)} />
                    {r.name}
                  </label>
                ))}
              </div>
            </div>
            <div>
              <span className="text-xs font-bold text-slate-400">Blocked if member has ANY of these roles</span>
              <div className="flex flex-wrap gap-x-4 gap-y-1 mt-1 max-h-28 overflow-y-auto">
                {filteredRoles.map((r: any) => (
                  <label key={r.id} className="flex items-center gap-1.5 text-[13px] text-slate-300 cursor-pointer">
                    <input type="checkbox" className="accent-iris-500" checked={(draft.settings.excluded_role_ids ?? []).includes(String(r.id))} onChange={(e) => toggleRoleList("excluded_role_ids", String(r.id), e.target.checked)} />
                    {r.name}
                  </label>
                ))}
              </div>
            </div>
          </div>

          <div className="flex gap-2">
            <Button onClick={() => save(false)} disabled={busy} variant="secondary" className="flex-1 gap-2">
              <Save className="h-4 w-4" /> Save panel
            </Button>
            <Button onClick={() => save(true)} disabled={busy} className="flex-1 gap-2">
              <Send className="h-4 w-4" /> Save & publish
            </Button>
          </div>
        </div>

        {/* Preview */}
        <div className="space-y-3">
          <h3 className="font-bold text-white">Live preview</h3>
          <EmbedPreview embed={previewEmbed} />
          {draft.mode === "button" ? (
            <div className="flex flex-wrap gap-2 rounded-lg bg-[#313338] p-3 max-w-[520px]">
              {draft.options.length === 0 ? (
                <span className="text-xs text-slate-500 italic">Buttons will appear here.</span>
              ) : (
                draft.options.map((o: DraftOption, i: number) => (
                  <span key={i} className="rounded bg-slate-700 px-3 py-1.5 text-sm text-slate-100">
                    {o.emoji ? `${o.emoji} ` : ""}{o.label || roleName(o.role_id) || "Role"}
                  </span>
                ))
              )}
            </div>
          ) : null}
          {draft.mode === "select" ? (
            <div className="rounded-lg bg-[#313338] p-3 max-w-[520px]">
              <div className="rounded bg-[#1E1F22] px-3 py-2 text-sm text-slate-400 flex justify-between">
                <span>{draft.settings.placeholder || "Choose your roles"}</span>
                <span>▾</span>
              </div>
              <div className="mt-1 rounded bg-black/30 px-3 py-2 text-xs text-slate-400">
                {draft.options.map((o: DraftOption) => `${o.emoji ? `${o.emoji} ` : ""}${o.label || roleName(o.role_id)}`).join(" · ") || "No options yet"}
              </div>
            </div>
          ) : null}
          {draft.mode === "reaction" ? (
            <p className="text-xs text-slate-500 max-w-[520px]">
              On publish the bot adds each option&apos;s emoji as a reaction to the panel message. Members react to claim and un-react to remove (per the policy above).
            </p>
          ) : null}
        </div>
      </div>
    </div>
  );
}
