"use client";

import React, { useEffect, useState } from "react";
import { BellRing, Save, Send, RefreshCcw, Plus, Trash2, ShieldCheck, Star, Handshake } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";

type Chan = { id: string; name: string };
type Role = { id: string; name: string };

const ev = (over: any = {}) => ({
  enabled: false, channel_id: "", title: "", description: "", color: "#5865F2",
  thumbnail: "avatar", image_url: "", footer: "", timestamp: true, mention: false, ...over,
});
const defaults = () => ({
  leave: ev(), ban: ev(), unban: ev(),
  member_update: { ...ev(), nickname: true, username: true, roles: true },
  boost: { ...ev(), booster_role_id: null, remove_booster_role_on_loss: false },
  honeypot: { enabled: false, channel_id: "", log_channel_id: "", action: "log_only", test_mode: true, staff_exempt: true, exempt_role_ids: [], exempt_user_ids: [] },
  role_guard: { enabled: false, protected_role_ids: [], authorized_user_ids: [], authorized_role_ids: [], exempt_bot_ids: [], policy: "log_only", notify_channel_id: "" },
  role_links: [] as any[],
  pin_on_join: { enabled: false, channel_id: "", message_id: "", text_message: "" },
  nickname_protection: { enabled: false, prohibited_leading: "", action: "strip", exempt_role_ids: [] },
  bump: { ...ev(), interval_minutes: 120 },
  partnership: { announce_channel_id: "" },
});
const csv = (v: any[]) => (v || []).join(", ");
const parseCsv = (s: string) => s.split(/[,\s]+/).map((x) => x.trim()).filter(Boolean);
const colorToHex = (v: any) => {
  if (!v) return "#5865F2";
  if (typeof v === "string" && v.startsWith("#")) return v;
  const n = typeof v === "number" ? v : parseInt(String(v), 16);
  return Number.isFinite(n) ? `#${n.toString(16).padStart(6, "0")}` : "#5865F2";
};
const hexToInt = (hex: string) => parseInt(hex.replace("#", ""), 16) || 0x5865f2;

const inputCls = "mt-1.5 block w-full h-10 rounded-xl border border-white/[0.08] bg-ink-900 px-3 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60";
const labelCls = "text-[12px] font-semibold text-slate-400";

function ChannelSelect({ label, value, onChange, channels }: any) {
  return (
    <label className={labelCls}>{label}
      <select value={value || ""} onChange={(e) => onChange(e.target.value)} className={inputCls} aria-label={label}>
        <option value="">— None selected —</option>
        {channels.map((c: Chan) => <option key={c.id} value={c.id}>#{c.name}</option>)}
      </select>
    </label>
  );
}

export function AutomationForm({ guildId, initialConfig, channels, roles }: { guildId: string; initialConfig: any; channels: Chan[]; roles: Role[] }) {
  const [cfg, setCfg] = useState<any>(() => {
    const d: any = defaults();
    const src = initialConfig || {};
    for (const k of Object.keys(d)) {
      if (src[k] && typeof src[k] === "object" && !Array.isArray(src[k])) d[k] = { ...d[k], ...src[k] };
      else if (Array.isArray(src[k])) d[k] = src[k];
    }
    for (const k of ["leave", "ban", "unban", "member_update", "boost", "bump"]) {
      if (d[k].color !== undefined) d[k].color = colorToHex(d[k].color);
      d[k].channel_id = d[k].channel_id ? String(d[k].channel_id) : "";
    }
    return d;
  });
  const [saving, setSaving] = useState(false);
  const [busy, setBusy] = useState("");
  const [incidents, setIncidents] = useState<any[]>([]);
  const [starboard, setStarboard] = useState<any>({ enabled: false, channel_id: "", threshold: 3 });
  const [partnerships, setPartnerships] = useState<any[]>([]);
  const [pName, setPName] = useState(""); const [pInvite, setPInvite] = useState(""); const [pNotes, setPNotes] = useState(""); const [pVerified, setPVerified] = useState(false);

  const loadExtras = async () => {
    try {
      const [inc, sb, ps] = await Promise.all([
        api.getAutomationIncidents(guildId).catch(() => []),
        api.getStarboard(guildId).catch(() => null),
        api.listPartnerships(guildId).catch(() => []),
      ]);
      setIncidents(inc as any[]); setPartnerships(ps as any[]);
      if (sb) setStarboard({ enabled: !!sb.enabled, channel_id: sb.channel_id || "", threshold: sb.threshold || 3 });
    } catch { /* surfaced by handlers below */ }
  };
  useEffect(() => { loadExtras(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [guildId]);

  const setSec = (sec: string, field: string, value: any) =>
    setCfg((c: any) => ({ ...c, [sec]: { ...c[sec], [field]: value } }));

  const save = async () => {
    setSaving(true);
    try {
      const out = JSON.parse(JSON.stringify(cfg));
      for (const k of ["leave", "ban", "unban", "member_update", "boost", "bump"]) {
        if (out[k]) { out[k].color = hexToInt(out[k].color || "#5865F2"); if (!out[k].channel_id) out[k].channel_id = null; }
      }
      await api.updateAutomation(guildId, out);
      toast.success("Automation configuration saved — the bot applies it now.");
    } catch (e: any) { toast.error(e?.message || "Failed to save automation configuration."); }
    finally { setSaving(false); }
  };

  const test = async (kind: string) => {
    setBusy(kind);
    try { const r = await api.testAutomation(guildId, kind); toast.success(`Test ${kind} message sent (id ${r.message_id}).`); loadExtras(); }
    catch (e: any) { toast.error(e?.message || `Test ${kind} failed — configure a channel first.`); }
    finally { setBusy(""); }
  };

  const saveStarboard = async () => {
    setBusy("starboard");
    try { await api.updateStarboard(guildId, starboard.enabled ? { channel_id: starboard.channel_id, threshold: starboard.threshold, enabled: true } : { enabled: false }); toast.success("Starboard saved."); }
    catch (e: any) { toast.error(e?.message || "Starboard save failed."); }
    finally { setBusy(""); }
  };

  const createPartnership = async () => {
    if (!pName.trim() || !pInvite.trim()) { toast.error("Partner name and invite URL are required."); return; }
    setBusy("partnership");
    try { await api.createPartnership(guildId, { name: pName.trim(), invite_url: pInvite.trim(), notes: pNotes, verified: pVerified }); setPName(""); setPInvite(""); setPNotes(""); setPVerified(false); toast.success("Partnership recorded."); loadExtras(); }
    catch (e: any) { toast.error(e?.message || "Failed to record partnership."); }
    finally { setBusy(""); }
  };

  const eventEditor = (key: string, title: string, hint: string, extra?: React.ReactNode) => {
    const s = cfg[key];
    return (
      <section key={key} className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <div className="flex flex-wrap items-center gap-3 justify-between">
          <h3 className="font-display text-lg font-bold text-white">{title}</h3>
          <span className="flex items-center gap-2">
            <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
              <input type="checkbox" checked={!!s.enabled} onChange={(e) => setSec(key, "enabled", e.target.checked)} className="h-4 w-4 accent-iris-500" aria-label={`${title} enabled`} /> Enabled
            </label>
            <button onClick={() => test(key)} disabled={!!busy} className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07] disabled:opacity-50">
              <Send className="h-3.5 w-3.5" /> Test
            </button>
          </span>
        </div>
        <p className="mt-1 text-[12px] text-slate-500">{hint} Variables: {"{user}"}, {"{user_name}"}, {"{server_name}"}, {"{member_count}"}.</p>
        <div className="mt-4 grid md:grid-cols-2 gap-4">
          <ChannelSelect label="Channel" value={s.channel_id} onChange={(v: string) => setSec(key, "channel_id", v)} channels={channels} />
          <label className={labelCls}>Embed color
            <input type="color" value={s.color || "#5865F2"} onChange={(e) => setSec(key, "color", e.target.value)} className="mt-1.5 block h-10 w-24 rounded-xl border border-white/[0.08] bg-ink-900 p-1 cursor-pointer" />
          </label>
          <label className={labelCls}>Embed title
            <input value={s.title || ""} onChange={(e) => setSec(key, "title", e.target.value)} placeholder={`Default: ${title}`} className={inputCls} />
          </label>
          <label className={labelCls}>Footer
            <input value={s.footer || ""} onChange={(e) => setSec(key, "footer", e.target.value)} className={inputCls} />
          </label>
          <label className={`${labelCls} md:col-span-2`}>Description / message
            <textarea value={s.description || ""} onChange={(e) => setSec(key, "description", e.target.value)} rows={3} placeholder="Custom text with variables…" className="mt-1.5 block w-full rounded-xl border border-white/[0.08] bg-ink-900 px-3 py-2.5 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60" />
          </label>
          <label className={labelCls}>Thumbnail: &quot;avatar&quot; or image URL
            <input value={s.thumbnail || ""} onChange={(e) => setSec(key, "thumbnail", e.target.value)} className={inputCls} />
          </label>
          <label className={labelCls}>Image URL
            <input value={s.image_url || ""} onChange={(e) => setSec(key, "image_url", e.target.value)} className={inputCls} />
          </label>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={s.timestamp !== false} onChange={(e) => setSec(key, "timestamp", e.target.checked)} className="h-4 w-4 accent-iris-500" /> Timestamp
          </label>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!s.mention} onChange={(e) => setSec(key, "mention", e.target.checked)} className="h-4 w-4 accent-iris-500" /> Mention member
          </label>
        </div>
        {extra}
      </section>
    );
  };

  const roleCheckboxes = (label: string, selected: string[], onChange: (v: string[]) => void) => (
    <label className={labelCls}>{label}
      <div className="mt-1.5 max-h-36 overflow-y-auto rounded-xl border border-white/[0.06] bg-ink-900 p-2 space-y-1">
        {roles.map((r) => (
          <label key={r.id} className="flex items-center gap-2.5 rounded px-2 py-1.5 text-[13px] text-slate-300 hover:bg-white/[0.03] cursor-pointer">
            <input type="checkbox" checked={selected.includes(r.id)} onChange={(e) => onChange(e.target.checked ? [...selected, r.id] : selected.filter((x) => x !== r.id))} className="h-4 w-4 accent-iris-500" /> {r.name}
          </label>
        ))}
      </div>
    </label>
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <button onClick={save} disabled={saving} className="inline-flex items-center gap-2 h-11 px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider shadow-glow disabled:opacity-50 transition-all">
          <Save className="h-4 w-4" /> {saving ? "Saving…" : "Save automation"}
        </button>
        <p className="text-[12px] text-slate-500 max-w-xl">One Save writes the whole configuration to the bot. Test buttons send a real embed to the configured channel.</p>
      </div>

      {eventEditor("leave", "Leave messages", "Sent when a member leaves (bans are handled separately and never labelled as leaves).")}
      {eventEditor("ban", "Ban notifications", "Moderator is only shown when Discord audit logs attribute the ban reliably.")}
      {eventEditor("unban", "Unban notifications", "Sent when a member is unbanned.")}
      {eventEditor("member_update", "Member update notifications", "Nickname/username/role changes, with filters to avoid spam.", (
        <div className="mt-4 flex flex-wrap gap-5">
          {(["nickname", "username", "roles"] as const).map((f) => (
            <label key={f} className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer capitalize">
              <input type="checkbox" checked={cfg.member_update[f] !== false} onChange={(e) => setSec("member_update", f, e.target.checked)} className="h-4 w-4 accent-iris-500" /> {f} changes
            </label>
          ))}
        </div>
      ))}
      {eventEditor("boost", "Boost notifications", "Fires only on real premium_since transitions. Optionally auto-assigns a booster role.", (
        <div className="mt-4 grid md:grid-cols-2 gap-4">
          <label className={labelCls}>Booster role (optional)
            <select value={cfg.boost.booster_role_id || ""} onChange={(e) => setSec("boost", "booster_role_id", e.target.value || null)} className={inputCls} aria-label="Booster role">
              <option value="">— None —</option>
              {roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
            </select>
          </label>
          <label className="inline-flex items-end gap-2 pb-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!cfg.boost.remove_booster_role_on_loss} onChange={(e) => setSec("boost", "remove_booster_role_on_loss", e.target.checked)} className="h-4 w-4 accent-iris-500" /> Remove booster role when boost ends
          </label>
        </div>
      ))}

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <div className="flex items-center justify-between">
          <h3 className="font-display text-lg font-bold text-white flex items-center gap-2"><ShieldCheck className="h-5 w-5 text-rose-400" /> Honeypot</h3>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!cfg.honeypot.enabled} onChange={(e) => setSec("honeypot", "enabled", e.target.checked)} className="h-4 w-4 accent-iris-500" aria-label="Honeypot enabled" /> Enabled
          </label>
        </div>
        <p className="mt-1 text-[12px] text-slate-500">Any non-exempt message in the honeypot channel triggers the configured action. Ban only happens if you explicitly choose it. Test mode logs without enforcing.</p>
        <div className="mt-4 grid md:grid-cols-2 gap-4">
          <ChannelSelect label="Honeypot channel" value={cfg.honeypot.channel_id} onChange={(v: string) => setSec("honeypot", "channel_id", v)} channels={channels} />
          <ChannelSelect label="Log channel" value={cfg.honeypot.log_channel_id} onChange={(v: string) => setSec("honeypot", "log_channel_id", v)} channels={channels} />
          <label className={labelCls}>Action policy
            <select value={cfg.honeypot.action} onChange={(e) => setSec("honeypot", "action", e.target.value)} className={inputCls}>
              <option value="log_only">Log only</option><option value="delete">Delete message</option>
              <option value="delete_timeout">Delete + 5 min timeout</option><option value="delete_ban">Delete + ban (explicit)</option>
            </select>
          </label>
          <label className={labelCls}>Exempt user IDs (comma separated)
            <input value={csv(cfg.honeypot.exempt_user_ids)} onChange={(e) => setSec("honeypot", "exempt_user_ids", parseCsv(e.target.value))} className={inputCls} />
          </label>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!cfg.honeypot.test_mode} onChange={(e) => setSec("honeypot", "test_mode", e.target.checked)} className="h-4 w-4 accent-iris-500" /> Test mode (log only)
          </label>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={cfg.honeypot.staff_exempt !== false} onChange={(e) => setSec("honeypot", "staff_exempt", e.target.checked)} className="h-4 w-4 accent-iris-500" /> Exempt admins / manage-server staff
          </label>
          {roleCheckboxes("Exempt roles", cfg.honeypot.exempt_role_ids || [], (v) => setSec("honeypot", "exempt_role_ids", v))}
        </div>
      </section>

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <div className="flex items-center justify-between">
          <h3 className="font-display text-lg font-bold text-white">Role Guard &amp; Role Links</h3>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!cfg.role_guard.enabled} onChange={(e) => setSec("role_guard", "enabled", e.target.checked)} className="h-4 w-4 accent-iris-500" aria-label="Role Guard enabled" /> Guard enabled
          </label>
        </div>
        <p className="mt-1 text-[12px] text-slate-500">Only reliably audit-attributed actors are ever enforced against. Unknown actors are logged, never punished. Bot automation (auto roles, booster role, role links) is exempt automatically.</p>
        <div className="mt-4 grid md:grid-cols-2 gap-4">
          {roleCheckboxes("Protected roles", cfg.role_guard.protected_role_ids || [], (v) => setSec("role_guard", "protected_role_ids", v))}
          {roleCheckboxes("Authorized roles (may assign protected roles)", cfg.role_guard.authorized_role_ids || [], (v) => setSec("role_guard", "authorized_role_ids", v))}
          <label className={labelCls}>Authorized user IDs (comma separated)
            <input value={csv(cfg.role_guard.authorized_user_ids)} onChange={(e) => setSec("role_guard", "authorized_user_ids", parseCsv(e.target.value))} className={inputCls} />
          </label>
          <label className={labelCls}>Exempt trusted bot IDs (comma separated)
            <input value={csv(cfg.role_guard.exempt_bot_ids)} onChange={(e) => setSec("role_guard", "exempt_bot_ids", parseCsv(e.target.value))} className={inputCls} />
          </label>
          <ChannelSelect label="Notify channel" value={cfg.role_guard.notify_channel_id} onChange={(v: string) => setSec("role_guard", "notify_channel_id", v)} channels={channels} />
          <label className={labelCls}>Enforcement policy
            <select value={cfg.role_guard.policy} onChange={(e) => setSec("role_guard", "policy", e.target.value)} className={inputCls}>
              <option value="log_only">Log only</option><option value="notify">Log + notify staff</option><option value="remove">Log + notify + remove unauthorized role</option>
            </select>
          </label>
        </div>
        <h4 className="mt-6 font-semibold text-white text-sm">Role links (source → target)</h4>
        <div className="mt-3 space-y-2">
          {(cfg.role_links || []).map((link: any, i: number) => (
            <div key={i} className="flex flex-wrap items-end gap-2">
              <select value={link.source_role_id || ""} onChange={(e) => setCfg((c: any) => { const l = [...c.role_links]; l[i] = { ...l[i], source_role_id: e.target.value }; return { ...c, role_links: l }; })} className="h-10 rounded-xl border border-white/[0.08] bg-ink-900 px-2 text-sm text-white" aria-label="Source role">
                <option value="">Source…</option>{roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
              </select>
              <span className="pb-2 text-slate-500">→</span>
              <select value={link.target_role_id || ""} onChange={(e) => setCfg((c: any) => { const l = [...c.role_links]; l[i] = { ...l[i], target_role_id: e.target.value }; return { ...c, role_links: l }; })} className="h-10 rounded-xl border border-white/[0.08] bg-ink-900 px-2 text-sm text-white" aria-label="Target role">
                <option value="">Target…</option>{roles.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
              </select>
              <label className="inline-flex items-center gap-2 pb-2.5 text-[12px] font-semibold text-slate-300 cursor-pointer">
                <input type="checkbox" checked={link.on_remove !== false} onChange={(e) => setCfg((c: any) => { const l = [...c.role_links]; l[i] = { ...l[i], on_remove: e.target.checked }; return { ...c, role_links: l }; })} className="h-4 w-4 accent-iris-500" /> Remove target too
              </label>
              <button onClick={() => setCfg((c: any) => ({ ...c, role_links: c.role_links.filter((_: any, j: number) => j !== i) }))} className="pb-1 text-rose-300 hover:text-rose-200" aria-label="Remove link"><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
          <button onClick={() => setCfg((c: any) => ({ ...c, role_links: [...(c.role_links || []), { source_role_id: "", target_role_id: "", on_remove: true }] }))} className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07]">
            <Plus className="h-3.5 w-3.5" /> Add link
          </button>
        </div>
      </section>

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <h3 className="font-display text-lg font-bold text-white">Pin on Join &amp; Nickname Protection</h3>
        <div className="mt-4 grid md:grid-cols-2 gap-4">
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!cfg.pin_on_join.enabled} onChange={(e) => setSec("pin_on_join", "enabled", e.target.checked)} className="h-4 w-4 accent-iris-500" /> Pin on join enabled
          </label>
          <span />
          <ChannelSelect label="Pin channel" value={cfg.pin_on_join.channel_id} onChange={(v: string) => setSec("pin_on_join", "channel_id", v)} channels={channels} />
          <label className={labelCls}>Existing message ID to pin (optional)
            <input value={cfg.pin_on_join.message_id || ""} onChange={(e) => setSec("pin_on_join", "message_id", e.target.value)} className={inputCls} />
          </label>
          <label className={`${labelCls} md:col-span-2`}>Or text to send &amp; pin for new members {`{user}`} welcome
            <input value={cfg.pin_on_join.text_message || ""} onChange={(e) => setSec("pin_on_join", "text_message", e.target.value)} placeholder="Welcome {user} — please read the rules above!" className={inputCls} />
          </label>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
            <input type="checkbox" checked={!!cfg.nickname_protection.enabled} onChange={(e) => setSec("nickname_protection", "enabled", e.target.checked)} className="h-4 w-4 accent-iris-500" /> Nickname protection enabled
          </label>
          <span />
          <label className={labelCls}>Prohibited leading symbols (e.g. !@#$)
            <input value={cfg.nickname_protection.prohibited_leading || ""} onChange={(e) => setSec("nickname_protection", "prohibited_leading", e.target.value)} className={inputCls} />
          </label>
          <label className={labelCls}>Action
            <select value={cfg.nickname_protection.action} onChange={(e) => setSec("nickname_protection", "action", e.target.value)} className={inputCls}>
              <option value="strip">Strip prohibited leading symbols</option><option value="reset">Reset nickname to username</option>
            </select>
          </label>
          {roleCheckboxes("Nickname-exempt roles", cfg.nickname_protection.exempt_role_ids || [], (v) => setSec("nickname_protection", "exempt_role_ids", v))}
        </div>
      </section>

      {eventEditor("bump", "Bump reminder", "Scheduled only after a real successful bump is detected (Disboard). Never after a failed bump.", (
        <label className={`${labelCls} block mt-4 max-w-xs`}>Reminder interval (minutes)
          <input type="number" min={30} max={1440} value={cfg.bump.interval_minutes || 120} onChange={(e) => setSec("bump", "interval_minutes", parseInt(e.target.value || "120", 10))} className={inputCls} />
        </label>
      ))}

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <h3 className="font-display text-lg font-bold text-white flex items-center gap-2"><Star className="h-5 w-5 text-amber-400" /> Starboard</h3>
        <div className="mt-4 grid md:grid-cols-3 gap-4 items-end">
          <ChannelSelect label="Starboard channel" value={starboard.channel_id} onChange={(v: string) => setStarboard({ ...starboard, channel_id: v })} channels={channels} />
          <label className={labelCls}>Threshold (⭐ count)
            <input type="number" min={1} max={50} value={starboard.threshold} onChange={(e) => setStarboard({ ...starboard, threshold: parseInt(e.target.value || "3", 10) })} className={inputCls} />
          </label>
          <span className="flex gap-2">
            <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer pb-2">
              <input type="checkbox" checked={!!starboard.enabled} onChange={(e) => setStarboard({ ...starboard, enabled: e.target.checked })} className="h-4 w-4 accent-iris-500" /> Enabled
            </label>
            <button onClick={saveStarboard} disabled={busy === "starboard"} className="inline-flex items-center gap-1.5 h-10 px-4 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider disabled:opacity-50"><Save className="h-3.5 w-3.5" /> Save</button>
          </span>
        </div>
      </section>

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <h3 className="font-display text-lg font-bold text-white flex items-center gap-2"><Handshake className="h-5 w-5 text-emerald-400" /> Partnerships</h3>
        <p className="mt-1 text-[12px] text-slate-500">Staff-entered records only — invites are never auto-trusted. Announcements go to the channel below when set.</p>
        <div className="mt-4 grid md:grid-cols-2 gap-4">
          <ChannelSelect label="Announcement channel" value={cfg.partnership.announce_channel_id} onChange={(v: string) => setSec("partnership", "announce_channel_id", v)} channels={channels} />
          <span />
          <label className={labelCls}>Partner name<input value={pName} onChange={(e) => setPName(e.target.value)} className={inputCls} /></label>
          <label className={labelCls}>Invite URL<input value={pInvite} onChange={(e) => setPInvite(e.target.value)} placeholder="https://discord.gg/…" className={inputCls} /></label>
          <label className={labelCls}>Notes<input value={pNotes} onChange={(e) => setPNotes(e.target.value)} className={inputCls} /></label>
          <span className="flex items-end gap-3 pb-1">
            <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 cursor-pointer">
              <input type="checkbox" checked={pVerified} onChange={(e) => setPVerified(e.target.checked)} className="h-4 w-4 accent-iris-500" /> Verified by staff
            </label>
            <button onClick={createPartnership} disabled={busy === "partnership"} className="inline-flex items-center gap-1.5 h-10 px-4 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider disabled:opacity-50"><Plus className="h-3.5 w-3.5" /> Record</button>
          </span>
        </div>
        <ul className="mt-4 divide-y divide-white/[0.04]">
          {partnerships.map((p) => (
            <li key={p.id} className="flex flex-wrap items-center gap-3 py-3">
              <span className="font-semibold text-white">{p.name}</span>
              <span className="text-[12px] text-slate-400 break-all">{p.invite_url}</span>
              <span className={`text-[10px] font-bold uppercase tracking-wider rounded-full px-2 py-0.5 border ${p.verified ? "border-emerald-500/30 text-emerald-300" : "border-white/15 text-slate-400"}`}>{p.verified ? "Verified" : "Unverified"}</span>
              <button onClick={async () => { if (!window.confirm(`Delete partnership "${p.name}"?`)) return; try { await api.deletePartnership(guildId, p.id); loadExtras(); } catch { toast.error("Delete failed."); } }} className="ml-auto text-rose-300 hover:text-rose-200" aria-label={`Delete ${p.name}`}><Trash2 className="h-4 w-4" /></button>
            </li>
          ))}
          {partnerships.length === 0 && <li className="py-6 text-sm text-slate-500">No partnership records yet.</li>}
        </ul>
      </section>

      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <div className="flex items-center justify-between">
          <h3 className="font-display text-lg font-bold text-white flex items-center gap-2"><BellRing className="h-5 w-5 text-iris-300" /> Automation history (this guild)</h3>
          <button onClick={loadExtras} className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07]"><RefreshCcw className="h-3.5 w-3.5" /> Refresh</button>
        </div>
        <ul className="mt-4 divide-y divide-white/[0.04]">
          {incidents.map((i) => (
            <li key={i.id} className="py-3 text-sm">
              <span className="font-semibold text-white">{i.kind}</span>
              <span className="text-slate-500"> · {i.created_at}</span>
              {i.detail && <span className="block text-slate-400 mt-0.5">{i.detail}</span>}
              {(i.actor_id || i.target_id) && <span className="block text-[11px] text-slate-600">actor {i.actor_id || "—"} · target {i.target_id || "—"}</span>}
            </li>
          ))}
          {incidents.length === 0 && <li className="py-6 text-sm text-slate-500">No automation deliveries or incidents recorded yet. They appear here after the first real event.</li>}
        </ul>
      </section>
    </div>
  );
}
