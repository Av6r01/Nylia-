"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { FileText, Plus, Trash2, Copy, Save, Send, RefreshCcw, ArrowUp, ArrowDown, History, Pencil } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import type { EmbedData, EmbedPublication, EmbedSchedule, EmbedTemplate, EmbedVariableItem } from "@/types/api";
import { EmbedPreview } from "@/components/dashboard/embed-preview";

const VARIABLES = ["{user}", "{username}", "{server}", "{member_count}", "{channel}", "{guild_owner}", "{date}", "{time}"];

const emptyEmbed = (): EmbedData => ({
  title: "",
  description: "",
  color: "#5865F2",
  author: null,
  thumbnail: null,
  image: null,
  footer: null,
  timestamp: false,
  fields: [],
});

function normalizeEmbed(e: EmbedData): EmbedData {
  return {
    title: e.title ?? "",
    description: e.description ?? "",
    color: e.color ?? "#5865F2",
    author: e.author ?? null,
    thumbnail: e.thumbnail ?? null,
    image: e.image ?? null,
    footer: e.footer ?? null,
    timestamp: !!e.timestamp,
    fields: (e.fields ?? []).map((f) => ({ name: f.name, value: f.value, inline: !!f.inline })),
  };
}

function payload(embed: EmbedData): any {
  return {
    title: embed.title || null,
    description: embed.description || null,
    color: embed.color ?? null,
    author: embed.author && (embed.author.name || embed.author.icon_url || embed.author.url) ? embed.author : null,
    thumbnail: embed.thumbnail || null,
    image: embed.image || null,
    footer: embed.footer && embed.footer.text ? embed.footer : null,
    timestamp: !!embed.timestamp,
    fields: embed.fields ?? [],
  };
}

export default function EmbedBuilderPage() {
  const params = useParams<{ guildId: string }>();
  const guildId = params.guildId;
  const [embed, setEmbed] = useState<EmbedData>(emptyEmbed());
  const [channels, setChannels] = useState<any[]>([]);
  const [channelId, setChannelId] = useState("");
  const [builtin, setBuiltin] = useState<EmbedTemplate[]>([]);
  const [custom, setCustom] = useState<EmbedTemplate[]>([]);
  const [templateName, setTemplateName] = useState("");
  const [loadedTemplateId, setLoadedTemplateId] = useState<number | null>(null);
  const [publications, setPublications] = useState<EmbedPublication[]>([]);
  const [schedules, setSchedules] = useState<EmbedSchedule[]>([]);
  const [scheduleAt, setScheduleAt] = useState("");
  const [catalog, setCatalog] = useState<EmbedVariableItem[]>([]);
  const [customVars, setCustomVars] = useState<Array<{ name: string; value: string }>>([]);
  const [varSearch, setVarSearch] = useState("");
  const [customName, setCustomName] = useState("");
  const [customValue, setCustomValue] = useState("");
  const [editingMessage, setEditingMessage] = useState<{ message_id: string; channel_id: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const focusedRef = useRef<string>("description");
  const textRefs = useRef<Record<string, HTMLTextAreaElement | HTMLInputElement | null>>({});

  const loadAll = useCallback(async () => {
    try {
      const [tpls, chans, pubs, scheds] = await Promise.all([
        api.getEmbedTemplates(guildId),
        api.getChannels(guildId).catch(() => []),
        api.getEmbedPublications(guildId).catch(() => ({ publications: [] as EmbedPublication[] })),
        api.listEmbedSchedules(guildId).catch(() => ({ schedules: [] as EmbedSchedule[] })),
      ]);
      setBuiltin(tpls.builtin ?? []);
      setCustom(tpls.custom ?? []);
      setChannels((chans as any[]) ?? []);
      setPublications(pubs.publications ?? []);
      setSchedules(scheds.schedules ?? []);
      try {
        const vars = await api.getEmbedVariables(guildId);
        setCatalog(vars.catalog ?? []);
        setCustomVars(vars.custom ?? []);
      } catch {
        /* variable browser is optional */
      }
      if ((chans as any[]).length > 0) setChannelId((c) => c || String((chans as any[])[0].id));
    } catch {
      toast.error("Could not load embed builder data.");
    } finally {
      setLoading(false);
    }
  }, [guildId]);

  useEffect(() => {
    loadAll();
    try {
      const saved = localStorage.getItem(`nylia-embed-draft-${guildId}`);
      if (saved) setEmbed(normalizeEmbed(JSON.parse(saved)));
    } catch {
      /* ignore corrupt drafts */
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [guildId]);

  useEffect(() => {
    try {
      localStorage.setItem(`nylia-embed-draft-${guildId}`, JSON.stringify(embed));
    } catch {
      /* storage full/unavailable */
    }
  }, [embed, guildId]);

  const set = (patch: Partial<EmbedData>) => setEmbed((e) => ({ ...e, ...patch }));

  const insertVariable = (variable: string) => {
    const key = focusedRef.current;
    const el = textRefs.current[key];
    const current = key === "title" ? embed.title ?? "" : key === "description" ? embed.description ?? "" : "";
    if (el && typeof el.selectionStart === "number") {
      const start = el.selectionStart;
      const next = current.slice(0, start) + variable + current.slice(el.selectionEnd ?? start);
      if (key === "title") set({ title: next });
      else set({ description: next });
      requestAnimationFrame(() => {
        el.focus();
        const pos = start + variable.length;
        try {
          (el as HTMLInputElement).setSelectionRange(pos, pos);
        } catch {
          /* textarea fallback */
        }
      });
    } else if (key === "title") {
      set({ title: `${embed.title ?? ""}${variable}` });
    } else {
      set({ description: `${embed.description ?? ""}${variable}` });
    }
  };

  const saveTemplate = async (asNew: boolean) => {
    const name = templateName.trim() || custom.find((t) => t.id === loadedTemplateId)?.name || "";
    if (!name) return toast.error("Name your template first.");
    if (!embed.title && !embed.description && (embed.fields?.length ?? 0) === 0) return toast.error("Add some embed content first.");
    setBusy(true);
    try {
      const saved =
        loadedTemplateId && !asNew
          ? await api.updateEmbedTemplate(guildId, loadedTemplateId, { name, embed: payload(embed) })
          : await api.createEmbedTemplate(guildId, { name, embed: payload(embed) });
      setLoadedTemplateId(saved.id);
      setTemplateName(saved.name);
      toast.success(asNew ? "Template saved as a copy." : "Template saved.");
      await loadAll();
    } catch (e: any) {
      toast.error(e?.message || "Could not save template.");
    } finally {
      setBusy(false);
    }
  };

  const publish = async () => {
    const targetChannel = editingMessage?.channel_id ?? channelId;
    if (!targetChannel) return toast.error("Pick a channel to publish into.");
    if (!embed.title && !embed.description && (embed.fields?.length ?? 0) === 0) return toast.error("Add a title, description, or field first.");
    setBusy(true);
    try {
      if (editingMessage) {
        await api.editEmbedMessage(guildId, editingMessage.message_id, { channel_id: targetChannel, embed: payload(embed) });
        toast.success("Message updated in Discord.");
        setEditingMessage(null);
      } else {
        const res = await api.publishEmbed(guildId, { channel_id: targetChannel, embed: payload(embed) });
        toast.success(`Embed published (message ${res.message_id}).`);
      }
      await loadAll();
    } catch (e: any) {
      toast.error(e?.message || "Publish failed.");
    } finally {
      setBusy(false);
    }
  };

  const channelName = (id: string) => channels.find((c) => String(c.id) === String(id))?.name ?? id;

  if (loading)
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <RefreshCcw className="h-8 w-8 animate-spin text-primary" />
      </div>
    );

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-2 duration-500 pb-20">
      <div>
        <h2 className="text-2xl font-bold text-white flex items-center gap-2">
          <FileText className="h-6 w-6 text-primary" /> Embed Builder
        </h2>
        <p className="text-slate-400 mt-1">
          Design an embed visually, preview it live, save it as a reusable template, and publish it to Discord. Variables like
          {" {server} "} are filled in by the server when published.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[1fr_380px] gap-8 items-start">
        <div className="space-y-4 bg-[#141B2D] border border-slate-800 rounded-3xl p-6">
          <div className="grid grid-cols-1 md:grid-cols-[1fr_130px] gap-3">
            <Input
              value={embed.title ?? ""}
              maxLength={256}
              placeholder="Title"
              className="bg-slate-900/50 border-slate-800"
              ref={(el) => {
                textRefs.current.title = el;
              }}
              onFocus={() => (focusedRef.current = "title")}
              onChange={(e) => set({ title: e.target.value })}
            />
            <Input
              type="color"
              value={typeof embed.color === "string" && embed.color.startsWith("#") ? embed.color : "#5865F2"}
              onChange={(e) => set({ color: e.target.value })}
              className="bg-slate-900/50 border-slate-800 h-10 p-1"
            />
          </div>

          <Textarea
            value={embed.description ?? ""}
            rows={5}
            placeholder="Description — Markdown supported (**bold**, links, emoji)"
            className="bg-slate-900/50 border-slate-800"
            ref={(el) => {
              textRefs.current.description = el;
            }}
            onFocus={() => (focusedRef.current = "description")}
            onChange={(e) => set({ description: e.target.value })}
          />

          <div className="flex flex-wrap gap-1.5 items-center">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Insert variable:</span>
            {VARIABLES.map((v) => (
              <button
                key={v}
                type="button"
                onClick={() => insertVariable(v)}
                className="rounded bg-slate-800 hover:bg-slate-700 px-2 py-1 text-[11px] font-mono text-sky-300"
              >
                {v}
              </button>
            ))}
          </div>

          <details className="rounded-xl bg-slate-900/40 border border-slate-800 p-3">
            <summary className="cursor-pointer text-sm font-bold text-white">All variables ({catalog.length || "…"}), filters &amp; custom variables</summary>
            <div className="mt-3 space-y-3">
              <p className="text-[11px] text-slate-500">
                Click a variable to insert it at your cursor (title/description). Filters:{" "}
                <code className="text-sky-300">{"{user.name|upper}"}</code>, <code className="text-sky-300">{"{server.member_count|number}"}</code>,{" "}
                <code className="text-sky-300">{"{date|DD/MM/YYYY}"}</code>, <code className="text-sky-300">{"{reason|truncate:100}"}</code>. Conditionals:{" "}
                <code className="text-sky-300">{"{#if user.bot}Bot{#else}Human{/if}"}</code>. Missing values resolve to “Unknown”.
              </p>
              <Input value={varSearch} onChange={(e) => setVarSearch(e.target.value)} placeholder="Search variables… e.g. ticket, boost, avatar" className="bg-slate-900/50 border-slate-800" />
              <div className="max-h-64 overflow-y-auto space-y-3 pr-1">
                {Array.from(new Set(catalog.map((v) => v.category))).map((cat) => {
                  const items = catalog.filter(
                    (v) => v.category === cat && (!varSearch.trim() || `${v.name} ${v.description}`.toLowerCase().includes(varSearch.trim().toLowerCase())),
                  );
                  if (items.length === 0) return null;
                  return (
                    <div key={cat}>
                      <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">{cat}</div>
                      <div className="flex flex-wrap gap-1">
                        {items.map((v) => (
                          <button
                            key={v.name}
                            type="button"
                            title={v.description}
                            onClick={() => {
                              focusedRef.current = "description";
                              insertVariable(`{${v.name}}`);
                            }}
                            className="rounded bg-slate-800 hover:bg-slate-700 px-2 py-1 text-[11px] font-mono text-sky-300"
                          >
                            {`{${v.name}}`}
                          </button>
                        ))}
                      </div>
                    </div>
                  );
                })}
                {customVars.length > 0 ? (
                  <div>
                    <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">Custom (this server)</div>
                    <div className="flex flex-wrap gap-1">
                      {customVars.map((v) => (
                        <button
                          key={v.name}
                          type="button"
                          title={v.value}
                          onClick={() => {
                            focusedRef.current = "description";
                            insertVariable(`{${v.name}}`);
                          }}
                          className="rounded bg-emerald-900/60 hover:bg-emerald-800 px-2 py-1 text-[11px] font-mono text-emerald-200"
                        >
                          {`{${v.name}}`}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}
              </div>
              <div className="border-t border-slate-800 pt-3 space-y-2">
                <span className="text-xs font-bold text-slate-300">Your custom variables</span>
                {customVars.map((v) => (
                  <div key={v.name} className="flex items-center gap-2 text-xs">
                    <code className="text-emerald-300 font-mono">{`{${v.name}}`}</code>
                    <span className="flex-1 text-slate-400 truncate">{v.value}</span>
                    <button
                      type="button"
                      className="text-red-400 hover:text-red-300"
                      onClick={async () => {
                        try {
                          await api.deleteCustomVariable(guildId, v.name);
                          setCustomVars(customVars.filter((x) => x.name !== v.name));
                          toast.success("Custom variable deleted.");
                        } catch (e: any) {
                          toast.error(e?.message || "Delete failed.");
                        }
                      }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
                <div className="flex flex-col sm:flex-row gap-2">
                  <Input value={customName} onChange={(e) => setCustomName(e.target.value)} placeholder="name e.g. supportchannel" className="bg-slate-900/50 border-slate-800 flex-1" />
                  <Input value={customValue} onChange={(e) => setCustomValue(e.target.value)} placeholder="value e.g. <#123456789> or text" className="bg-slate-900/50 border-slate-800 flex-1" />
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={busy || !customName.trim()}
                    onClick={async () => {
                      setBusy(true);
                      try {
                        const saved = await api.upsertCustomVariable(guildId, { name: customName.trim(), value: customValue });
                        setCustomVars([...customVars.filter((x) => x.name !== saved.name), { name: saved.name, value: saved.value }].sort((a, b) => a.name.localeCompare(b.name)));
                        setCustomName("");
                        setCustomValue("");
                        toast.success(`Custom variable {${saved.name}} saved.`);
                      } catch (e: any) {
                        toast.error(e?.message || "Could not save custom variable.");
                      } finally {
                        setBusy(false);
                      }
                    }}
                  >
                    Save variable
                  </Button>
                </div>
              </div>
            </div>
          </details>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <Input value={embed.author?.name ?? ""} placeholder="Author name" onChange={(e) => set({ author: { ...(embed.author ?? {}), name: e.target.value || null } })} className="bg-slate-900/50 border-slate-800" />
            <Input value={embed.author?.icon_url ?? ""} placeholder="Author icon URL" onChange={(e) => set({ author: { ...(embed.author ?? {}), icon_url: e.target.value || null } })} className="bg-slate-900/50 border-slate-800" />
            <Input value={embed.author?.url ?? ""} placeholder="Author URL" onChange={(e) => set({ author: { ...(embed.author ?? {}), url: e.target.value || null } })} className="bg-slate-900/50 border-slate-800" />
            <Input value={embed.footer?.icon_url ?? ""} placeholder="Footer icon URL" onChange={(e) => set({ footer: { ...(embed.footer ?? {}), icon_url: e.target.value || null } })} className="bg-slate-900/50 border-slate-800" />
            <Input value={embed.thumbnail ?? ""} placeholder="Thumbnail URL" onChange={(e) => set({ thumbnail: e.target.value || null })} className="bg-slate-900/50 border-slate-800" />
            <Input value={embed.image ?? ""} placeholder="Main image URL" onChange={(e) => set({ image: e.target.value || null })} className="bg-slate-900/50 border-slate-800" />
            <Input value={embed.footer?.text ?? ""} placeholder="Footer text" onChange={(e) => set({ footer: { ...(embed.footer ?? {}), text: e.target.value || null } })} className="bg-slate-900/50 border-slate-800 md:col-span-2" />
          </div>

          <label className="flex items-center gap-2 text-sm text-slate-300">
            <Switch checked={!!embed.timestamp} onCheckedChange={(v) => set({ timestamp: v })} /> Include timestamp
          </label>

          <div className="space-y-2 pt-2 border-t border-slate-800">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-white">Fields ({(embed.fields ?? []).length}/25)</span>
              <Button
                size="sm"
                variant="secondary"
                disabled={(embed.fields?.length ?? 0) >= 25}
                onClick={() => set({ fields: [...(embed.fields ?? []), { name: "", value: "", inline: false }] })}
                className="gap-1"
              >
                <Plus className="h-3.5 w-3.5" /> Add field
              </Button>
            </div>
            {(embed.fields ?? []).map((f, i) => (
              <div key={i} className="rounded-xl bg-slate-900/40 border border-slate-800 p-3 space-y-2">
                <div className="grid grid-cols-[1fr_auto] gap-2">
                  <Input value={f.name} maxLength={256} placeholder="Field name" onChange={(e) => set({ fields: (embed.fields ?? []).map((x, j) => (j === i ? { ...x, name: e.target.value } : x)) })} className="bg-slate-900/50 border-slate-800" />
                  <label className="flex items-center gap-1.5 text-xs text-slate-400">
                    <Switch checked={!!f.inline} onCheckedChange={(v) => set({ fields: (embed.fields ?? []).map((x, j) => (j === i ? { ...x, inline: v } : x)) })} /> Inline
                  </label>
                </div>
                <Textarea value={f.value} rows={2} maxLength={1024} placeholder="Field value" onChange={(e) => set({ fields: (embed.fields ?? []).map((x, j) => (j === i ? { ...x, value: e.target.value } : x)) })} className="bg-slate-900/50 border-slate-800" />
                <div className="flex gap-1 justify-end">
                  <Button size="sm" variant="ghost" onClick={() => {
                    const fields = [...(embed.fields ?? [])];
                    const t = i - 1;
                    if (t < 0) return;
                    [fields[i], fields[t]] = [fields[t], fields[i]];
                    set({ fields });
                  }}><ArrowUp className="h-3.5 w-3.5" /></Button>
                  <Button size="sm" variant="ghost" onClick={() => {
                    const fields = [...(embed.fields ?? [])];
                    const t = i + 1;
                    if (t >= fields.length) return;
                    [fields[i], fields[t]] = [fields[t], fields[i]];
                    set({ fields });
                  }}><ArrowDown className="h-3.5 w-3.5" /></Button>
                  <Button size="sm" variant="ghost" onClick={() => {
                    const fields = [...(embed.fields ?? [])];
                    fields.splice(i + 1, 0, { ...fields[i] });
                    set({ fields });
                  }}><Copy className="h-3.5 w-3.5" /></Button>
                  <Button size="sm" variant="ghost" className="text-red-400" onClick={() => set({ fields: (embed.fields ?? []).filter((_, j) => j !== i) })}><Trash2 className="h-3.5 w-3.5" /></Button>
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-col md:flex-row gap-2 pt-2 border-t border-slate-800">
            <Input value={templateName} onChange={(e) => setTemplateName(e.target.value)} placeholder="Template name — e.g. Rules announcement" className="bg-slate-900/50 border-slate-800 flex-1" />
            <Button variant="secondary" disabled={busy} onClick={() => saveTemplate(false)} className="gap-2">
              <Save className="h-4 w-4" /> {loadedTemplateId ? "Update template" : "Save template"}
            </Button>
            {loadedTemplateId ? (
              <Button variant="ghost" disabled={busy} onClick={() => saveTemplate(true)} className="gap-2">
                <Copy className="h-4 w-4" /> Save as new
              </Button>
            ) : null}
          </div>

          <div className="flex flex-col md:flex-row gap-2">
            <Select value={editingMessage ? editingMessage.channel_id : channelId} onValueChange={setChannelId} disabled={!!editingMessage}>
              <SelectTrigger className="bg-slate-900/50 border-slate-800 flex-1">
                <SelectValue placeholder="Publish channel…" />
              </SelectTrigger>
              <SelectContent className="bg-slate-900 border-slate-800 max-h-[250px]">
                {channels.map((ch: any) => (
                  <SelectItem key={ch.id} value={String(ch.id)}>#{ch.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button onClick={publish} disabled={busy} className="gap-2">
              <Send className="h-4 w-4" /> {editingMessage ? "Update message in Discord" : "Publish to Discord"}
            </Button>
            {editingMessage ? (
              <Button variant="ghost" onClick={() => setEditingMessage(null)}>Cancel edit</Button>
            ) : null}
          </div>

          <div className="flex flex-col md:flex-row gap-2 rounded-xl bg-slate-900/40 border border-slate-800 p-3">
            <div className="flex-1 space-y-1">
              <label className="text-xs font-bold text-slate-400">Schedule for later (UTC, from the channel pick above)</label>
              <input
                type="datetime-local"
                value={scheduleAt}
                onChange={(e) => setScheduleAt(e.target.value)}
                className="w-full rounded-md bg-slate-900/50 border border-slate-800 px-3 py-2 text-sm text-slate-200 [color-scheme:dark]"
              />
            </div>
            <Button
              variant="secondary"
              disabled={busy}
              className="gap-2 self-end"
              onClick={async () => {
                if (!scheduleAt) return toast.error("Pick a date and time first.");
                if (!channelId) return toast.error("Pick a channel first.");
                const runAt = Math.floor(new Date(scheduleAt).getTime() / 1000);
                if (!runAt || runAt * 1000 <= Date.now()) return toast.error("Schedule time must be in the future.");
                setBusy(true);
                try {
                  await api.createEmbedSchedule(guildId, { channel_id: channelId, run_at: runAt, embed: payload(embed) });
                  toast.success(`Scheduled for ${new Date(runAt * 1000).toLocaleString()}.`);
                  await loadAll();
                } catch (e: any) {
                  toast.error(e?.message || "Could not schedule embed.");
                } finally {
                  setBusy(false);
                }
              }}
            >
              <History className="h-4 w-4" /> Schedule embed
            </Button>
          </div>

          {schedules.length > 0 ? (
            <div className="space-y-1.5">
              <span className="text-sm font-bold text-white">Scheduled publications</span>
              {schedules.map((sc) => (
                <div key={sc.id} className="flex items-center gap-2 rounded-lg bg-slate-900/40 border border-slate-800 px-3 py-2 text-xs">
                  <span className="flex-1 text-slate-300 truncate">
                    {new Date(sc.run_at * 1000).toLocaleString()} · #{channelName(sc.channel_id)} · {sc.status}
                    {sc.message_id ? ` · msg ${sc.message_id}` : ""}
                    {sc.error ? ` · ${sc.error}` : ""}
                  </span>
                  {sc.status === "pending" ? (
                    <Button size="sm" variant="ghost" className="text-red-400" onClick={async () => {
                      setBusy(true);
                      try {
                        await api.cancelEmbedSchedule(guildId, sc.id);
                        toast.success("Schedule cancelled.");
                        await loadAll();
                      } catch (e: any) {
                        toast.error(e?.message || "Cancel failed.");
                      } finally {
                        setBusy(false);
                      }
                    }}>Cancel</Button>
                  ) : null}
                </div>
              ))}
            </div>
          ) : null}
        </div>

        <div className="space-y-4">
          <div>
            <h3 className="text-sm font-bold uppercase tracking-widest text-slate-500 mb-2">Live preview</h3>
            <EmbedPreview embed={embed} />
          </div>

          <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-5 space-y-3">
            <h3 className="font-bold text-white text-sm">Built-in templates</h3>
            <div className="flex flex-wrap gap-1.5">
              {builtin.map((t) => (
                <button
                  key={t.name}
                  type="button"
                  className="rounded-full bg-slate-800 hover:bg-slate-700 px-3 py-1 text-xs text-slate-200"
                  onClick={() => {
                    setEmbed(normalizeEmbed(t.embed));
                    setLoadedTemplateId(null);
                    setTemplateName("");
                    setEditingMessage(null);
                    toast.success(`Loaded “${t.name}” template.`);
                  }}
                >
                  {t.name}
                </button>
              ))}
            </div>
            <h3 className="font-bold text-white text-sm pt-2">Your templates</h3>
            {custom.length === 0 ? (
              <p className="text-xs text-slate-500 italic">None saved yet.</p>
            ) : (
              <div className="space-y-1.5">
                {custom.map((t) => (
                  <div key={t.id} className="flex items-center gap-1 rounded-lg bg-slate-900/40 border border-slate-800 px-2.5 py-1.5">
                    <button
                      className="flex-1 text-left text-sm text-slate-200 truncate"
                      onClick={() => {
                        setEmbed(normalizeEmbed(t.embed));
                        setLoadedTemplateId(t.id);
                        setTemplateName(t.name);
                        setEditingMessage(null);
                      }}
                    >
                      {t.name}
                    </button>
                    <Button size="sm" variant="ghost" title="Duplicate" onClick={async () => {
                      if (!t.id) return;
                      setBusy(true);
                      try {
                        await api.duplicateEmbedTemplate(guildId, t.id);
                        toast.success("Template duplicated.");
                        await loadAll();
                      } catch (e: any) {
                        toast.error(e?.message || "Duplicate failed.");
                      } finally {
                        setBusy(false);
                      }
                    }}><Copy className="h-3.5 w-3.5" /></Button>
                    <Button size="sm" variant="ghost" className="text-red-400" title="Delete" onClick={async () => {
                      if (!t.id || !window.confirm(`Delete template “${t.name}”?`)) return;
                      setBusy(true);
                      try {
                        await api.deleteEmbedTemplate(guildId, t.id);
                        if (loadedTemplateId === t.id) setLoadedTemplateId(null);
                        toast.success("Template deleted.");
                        await loadAll();
                      } catch (e: any) {
                        toast.error(e?.message || "Delete failed.");
                      } finally {
                        setBusy(false);
                      }
                    }}><Trash2 className="h-3.5 w-3.5" /></Button>
                  </div>
                ))}
              </div>
            )}
            <p className="text-[11px] text-slate-500">
              Saved templates can be reused for welcome, ticket, verification, and announcement embeds from their own settings pages.
              Your current draft autosaves locally in this browser.
            </p>
          </div>

          <div className="bg-[#141B2D] border border-slate-800 rounded-3xl p-5 space-y-2">
            <h3 className="font-bold text-white text-sm flex items-center gap-2"><History className="h-4 w-4 text-primary" /> Publication history</h3>
            {publications.length === 0 ? (
              <p className="text-xs text-slate-500 italic">Nothing published from the builder yet.</p>
            ) : (
              publications.slice(0, 12).map((pub) => (
                <div key={pub.id} className="flex items-center gap-1 rounded-lg bg-slate-900/40 border border-slate-800 px-2.5 py-1.5 text-xs">
                  <span className="flex-1 text-slate-300 truncate">
                    #{channelName(pub.channel_id)} · msg {pub.message_id ?? "—"} · {(pub.embed.title || "untitled").toString()}
                  </span>
                  {pub.message_id ? (
                    <>
                      <Button size="sm" variant="ghost" title="Edit this message" onClick={() => {
                        setEmbed(normalizeEmbed(pub.embed));
                        setEditingMessage({ message_id: String(pub.message_id), channel_id: pub.channel_id });
                        toast.message("Loaded into the editor — publishing now updates that Discord message.");
                      }}><Pencil className="h-3.5 w-3.5" /></Button>
                      <Button size="sm" variant="ghost" className="text-red-400" title="Delete message" onClick={async () => {
                        if (!pub.message_id || !window.confirm("Delete that Discord message?")) return;
                        setBusy(true);
                        try {
                          await api.deleteEmbedMessage(guildId, String(pub.message_id), pub.channel_id);
                          toast.success("Message deleted.");
                          await loadAll();
                        } catch (e: any) {
                          toast.error(e?.message || "Delete failed.");
                        } finally {
                          setBusy(false);
                        }
                      }}><Trash2 className="h-3.5 w-3.5" /></Button>
                    </>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
