"use client";

/**
 * Role Management Center for one guild.
 * Create/edit/delete go through the bot API, which enforces bot
 * Manage Roles + role hierarchy server-side before touching Discord.
 * Backups snapshot every non-managed role; restore only creates
 * missing roles (existing roles are skipped, never overwritten).
 */

import React, { use, useEffect, useState } from "react";
import { Users, Plus, Trash2, Pencil, Save, Archive, RotateCcw, AlertTriangle } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { DiscordRole } from "@/types/api";

interface BackupRow { id: number; created_by: string | null; created_at: string | null; role_count: number }

const hexToInt = (hex: string) => {
  const m = hex.replace("#", "");
  const v = parseInt(m.length === 3 ? m.split("").map((c) => c + c).join("") : m, 16);
  return Number.isFinite(v) ? v : 0;
};
const intToHex = (n: number) => `#${n.toString(16).padStart(6, "0").slice(-6)}`;

export default function RolesPage({ params }: { params: Promise<{ guildId: string }> }) {
  const { guildId } = use(params);
  const [roles, setRoles] = useState<DiscordRole[]>([]);
  const [backups, setBackups] = useState<BackupRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  // create form
  const [newName, setNewName] = useState("");
  const [newColor, setNewColor] = useState("#7c6cff");
  const [newHoist, setNewHoist] = useState(false);
  const [newMentionable, setNewMentionable] = useState(false);

  // inline edit
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editColor, setEditColor] = useState("#7c6cff");
  const [editPosition, setEditPosition] = useState(0);

  const load = async () => {
    setLoading(true);
    try {
      const [roleList, backupList] = await Promise.all([
        api.getRoles(guildId),
        api.listRoleBackups(guildId).catch(() => ({ backups: [] as BackupRow[] })),
      ]);
      setRoles(roleList as DiscordRole[]);
      setBackups(backupList.backups);
    } catch {
      toast.error("Failed to load roles from the bot API.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [guildId]);

  const createRole = async () => {
    if (!newName.trim()) { toast.error("Role name is required."); return; }
    setBusy(true);
    try {
      const created = await api.createRole(guildId, {
        name: newName.trim(), color: hexToInt(newColor), hoist: newHoist, mentionable: newMentionable,
      });
      toast.success(`Role created: ${created.name}`);
      setNewName("");
      await load();
    } catch (e: any) {
      toast.error(e?.message || "Role creation failed (check bot Manage Roles + hierarchy).");
    } finally { setBusy(false); }
  };

  const saveEdit = async (role: DiscordRole) => {
    setBusy(true);
    try {
      await api.updateRole(guildId, String(role.id), { name: editName.trim() || role.name, color: hexToInt(editColor) });
      if (editPosition && editPosition !== role.position) {
        if (!window.confirm(`Move role "${role.name}" to position ${editPosition}? (Must stay below the bot's highest role.)`)) {
          toast.success(`Role updated: ${editName.trim() || role.name} (position unchanged)`);
          setEditingId(null); await load(); return;
        }
        const moved = await api.moveRolePosition(guildId, String(role.id), editPosition);
        toast.success(`Role moved: ${moved.name} is now at position ${moved.position}`);
      } else {
        toast.success(`Role updated: ${editName.trim() || role.name}`);
      }
      setEditingId(null);
      await load();
    } catch (e: any) {
      toast.error(e?.message || "Role update failed (hierarchy/permission).");
    } finally { setBusy(false); }
  };

  const removeRole = async (role: DiscordRole) => {
    if (!window.confirm(`Delete role "${role.name}"? Members will lose it immediately. This cannot be undone from the dashboard (a backup can recreate the role, without member assignments).`)) return;
    setBusy(true);
    try {
      await api.deleteRole(guildId, String(role.id));
      toast.success(`Role deleted: ${role.name}`);
      await load();
    } catch (e: any) {
      toast.error(e?.message || "Role deletion failed (hierarchy/permission).");
    } finally { setBusy(false); }
  };

  const createBackup = async () => {
    setBusy(true);
    try {
      const res = await api.createRoleBackup(guildId);
      toast.success(`Backup #${res.id} created (${res.role_count} roles).`);
      await load();
    } catch (e: any) {
      toast.error(e?.message || "Backup creation failed.");
    } finally { setBusy(false); }
  };

  const restoreBackup = async (backup: BackupRow) => {
    if (!window.confirm(`Restore missing roles from backup #${backup.id} (${backup.role_count} roles)? Existing roles are skipped — nothing is overwritten.`)) return;
    setBusy(true);
    try {
      const res = await api.restoreRoleBackup(guildId, backup.id);
      toast.success(`Restore complete: ${res.created.length} created, ${res.skipped_existing.length} skipped (already exist), ${res.failed.length} failed.`);
      await load();
    } catch (e: any) {
      toast.error(e?.message || "Restore failed.");
    } finally { setBusy(false); }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      <div>
        <h1 className="font-display text-3xl font-bold text-white flex items-center gap-3">
          <Users className="h-7 w-7 text-iris-400" /> Role Management
        </h1>
        <p className="mt-2 text-slate-400 max-w-3xl leading-relaxed">
          Create, rename, recolor and delete roles through the bot. The API verifies the bot&apos;s
          Manage Roles permission and role hierarchy on every action — roles at or above the
          bot&apos;s highest role cannot be touched. Deletions require confirmation and are audit-logged.
        </p>
      </div>

      {/* Create role */}
      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
          <Plus className="h-5 w-5 text-iris-300" /> Create role
        </h2>
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <label className="text-[12px] font-semibold text-slate-400">
            Role name
            <input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="e.g. Support Team" maxLength={100}
              className="mt-1.5 block h-11 w-56 rounded-xl border border-white/[0.08] bg-ink-900 px-3.5 text-sm text-white placeholder:text-slate-600 focus:outline-none focus:border-iris-500/60" />
          </label>
          <label className="text-[12px] font-semibold text-slate-400">
            Color
            <input type="color" value={newColor} onChange={(e) => setNewColor(e.target.value)}
              className="mt-1.5 block h-11 w-16 rounded-xl border border-white/[0.08] bg-ink-900 p-1 cursor-pointer" />
          </label>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 pb-3 cursor-pointer">
            <input type="checkbox" checked={newHoist} onChange={(e) => setNewHoist(e.target.checked)} className="h-4 w-4 accent-iris-500" /> Display separately
          </label>
          <label className="inline-flex items-center gap-2 text-[13px] font-semibold text-slate-300 pb-3 cursor-pointer">
            <input type="checkbox" checked={newMentionable} onChange={(e) => setNewMentionable(e.target.checked)} className="h-4 w-4 accent-iris-500" /> Mentionable
          </label>
          <button onClick={createRole} disabled={busy || !newName.trim()} className="inline-flex items-center gap-2 h-11 px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider shadow-glow disabled:opacity-50 transition-all">
            <Plus className="h-4 w-4" /> Create role
          </button>
        </div>
        <p className="mt-3 text-[11px] text-slate-600">New roles are created without permissions by default — grant permissions in Discord&apos;s role settings, or extend this form later. Positions start at the bottom of the hierarchy.</p>
      </section>

      {/* Role list */}
      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 overflow-hidden">
        <div className="px-6 py-5 border-b border-white/[0.05] flex items-center justify-between">
          <h2 className="font-display text-lg font-bold text-white">Roles in this server</h2>
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{roles.length} total</span>
        </div>
        {loading ? (
          <div className="p-6 space-y-3">{Array.from({ length: 5 }).map((_, i) => <div key={i} className="skeleton h-12" />)}</div>
        ) : roles.length === 0 ? (
          <p className="px-6 py-10 text-sm text-slate-500 text-center">No roles returned by the API for this guild.</p>
        ) : (
          <ul className="divide-y divide-white/[0.04]">
            {roles.map((role) => (
              <li key={String(role.id)} className="flex flex-wrap items-center gap-3 px-6 py-3.5">
                <span className="h-4 w-4 rounded-full border border-white/20 shrink-0" style={{ background: intToHex(role.color || 0) }} />
                {editingId === String(role.id) ? (
                  <>
                    <input value={editName} onChange={(e) => setEditName(e.target.value)} maxLength={100}
                      className="h-10 rounded-xl border border-white/[0.08] bg-ink-900 px-3 text-sm text-white focus:outline-none focus:border-iris-500/60" aria-label="Role name" />
                    <input type="color" value={editColor} onChange={(e) => setEditColor(e.target.value)} className="h-10 w-12 rounded-xl border border-white/[0.08] bg-ink-900 p-1 cursor-pointer" aria-label="Role color" />
                    <label className="text-[11px] font-semibold text-slate-500">Position
                      <input type="number" min={1} value={editPosition} onChange={(e) => setEditPosition(parseInt(e.target.value || "0", 10))} className="mt-0.5 block h-10 w-20 rounded-xl border border-white/[0.08] bg-ink-900 px-2.5 text-sm text-white focus:outline-none focus:border-iris-500/60" aria-label="Role position" />
                    </label>
                    <button onClick={() => saveEdit(role)} disabled={busy} className="inline-flex items-center gap-1.5 rounded-lg bg-iris-600 hover:bg-iris-500 px-3.5 py-2 text-[11px] font-bold uppercase tracking-wider text-white disabled:opacity-50 transition-colors">
                      <Save className="h-3.5 w-3.5" /> Save
                    </button>
                    <button onClick={() => setEditingId(null)} className="rounded-lg border border-white/10 px-3.5 py-2 text-[11px] font-bold uppercase tracking-wider text-slate-300 hover:bg-white/[0.05] transition-colors">Cancel</button>
                  </>
                ) : (
                  <>
                    <span className="font-semibold text-white">{role.name}</span>
                    <span className="text-[11px] text-slate-600">position {role.position} · id {String(role.id)}</span>
                    <span className="ml-auto flex items-center gap-2">
                      <button
                        onClick={() => { setEditingId(String(role.id)); setEditName(role.name); setEditColor(intToHex(role.color || 0)); setEditPosition(role.position || 0); }}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-200 hover:bg-white/[0.07] transition-colors"
                      >
                        <Pencil className="h-3.5 w-3.5" /> Edit
                      </button>
                      <button
                        onClick={() => removeRole(role)}
                        disabled={busy}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-rose-300 hover:bg-rose-500/20 disabled:opacity-50 transition-colors"
                      >
                        <Trash2 className="h-3.5 w-3.5" /> Delete
                      </button>
                    </span>
                  </>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Backup / restore */}
      <section className="rounded-3xl border border-white/[0.07] bg-ink-850 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-display text-lg font-bold text-white flex items-center gap-2">
            <Archive className="h-5 w-5 text-iris-300" /> Role backups
          </h2>
          <button onClick={createBackup} disabled={busy} className="inline-flex items-center gap-2 h-10 px-5 rounded-xl bg-iris-600 hover:bg-iris-500 text-white text-xs font-bold uppercase tracking-wider shadow-glow disabled:opacity-50 transition-all">
            <Archive className="h-4 w-4" /> Create backup now
          </button>
        </div>
        <p className="mt-2.5 text-[13px] text-slate-500 leading-relaxed">
          A backup snapshots every non-managed role (name, color, permissions, display and mentionable flags).
          Restore recreates only roles whose names no longer exist — existing roles are skipped and never overwritten.
        </p>
        {backups.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500 flex items-center gap-2"><AlertTriangle className="h-4 w-4 text-amber-400" /> No backups yet for this guild.</p>
        ) : (
          <ul className="mt-4 space-y-2">
            {backups.map((b) => (
              <li key={b.id} className="flex flex-wrap items-center gap-3 rounded-2xl border border-white/[0.06] bg-white/[0.015] px-4 py-3 text-sm">
                <span className="font-bold text-white">Backup #{b.id}</span>
                <span className="text-slate-400">{b.role_count} roles</span>
                <span className="text-[12px] text-slate-600">{b.created_at || ""} · by {b.created_by || "server"}</span>
                <button onClick={() => restoreBackup(b)} disabled={busy} className="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-iris-500/30 bg-iris-500/10 px-3.5 py-2 text-[11px] font-bold uppercase tracking-wider text-iris-200 hover:bg-iris-500/20 disabled:opacity-50 transition-colors">
                  <RotateCcw className="h-3.5 w-3.5" /> Restore missing
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className={cn("mt-4 flex items-start gap-2 rounded-xl border border-white/[0.06] bg-black/20 px-4 py-3 text-[12px] text-slate-500")}>
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400 mt-0.5" />
          <span>Restore cannot recreate member assignments or role positions exactly — Discord assigns new positions at creation. Managed/integration roles (e.g. bot roles) are excluded from backups.</span>
        </div>
      </section>
    </div>
  );
}
