"use client";

import React from "react";
import type { EmbedData } from "@/types/api";

/** Minimal safe markdown: **bold**, *italic*, `code`, [text](https://...) links. */
function renderRich(text: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|\*[^*\n]+\*|`[^`\n]+`|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))/g;
  let last = 0;
  let key = 0;
  let m: RegExpExecArray | null;
  while ((m = pattern.exec(text)) !== null) {
    if (m.index > last) nodes.push(text.slice(last, m.index));
    const token = m[1];
    if (token.startsWith("**")) {
      nodes.push(<strong key={key++}>{token.slice(2, -2)}</strong>);
    } else if (token.startsWith("`")) {
      nodes.push(
        <code key={key++} className="bg-black/40 rounded px-1 py-0.5 text-[0.85em]">
          {token.slice(1, -1)}
        </code>,
      );
    } else if (token.startsWith("[")) {
      nodes.push(
        <a key={key++} href={m[3]} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline">
          {m[2]}
        </a>,
      );
    } else {
      nodes.push(<em key={key++}>{token.slice(1, -1)}</em>);
    }
    last = m.index + token.length;
  }
  if (last < text.length) nodes.push(text.slice(last));
  return nodes;
}

function colorCss(color: EmbedData["color"]): string {
  if (typeof color === "number" && color > 0) return `#${color.toString(16).padStart(6, "0")}`;
  if (typeof color === "string" && /^#?[0-9a-fA-F]{6}$/.test(color.trim()))
    return color.startsWith("#") ? color : `#${color}`;
  return "#5865F2";
}

/** Discord-like live preview of an embed payload. Purely presentational. */
export function EmbedPreview({ embed }: { embed: EmbedData }) {
  const fields = embed.fields ?? [];
  const border = colorCss(embed.color);
  return (
    <div className="rounded-lg bg-[#313338] p-4 max-w-[520px]">
      <div
        className="rounded-md bg-[#2B2D31] px-4 py-3 border-l-4"
        style={{ borderLeftColor: border }}
      >
        {embed.author?.name ? (
          <div className="flex items-center gap-2 mb-1.5">
            {embed.author.icon_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={embed.author.icon_url} alt="" className="h-6 w-6 rounded-full object-cover" />
            ) : null}
            <span className="text-sm text-white">{renderRich(embed.author.name)}</span>
          </div>
        ) : null}

        <div className="flex gap-3">
          <div className="min-w-0 flex-1">
            {embed.title ? (
              <div className="font-bold text-white text-[15px] leading-snug">{renderRich(embed.title)}</div>
            ) : null}
            {embed.description ? (
              <div className="text-[14px] text-slate-200 whitespace-pre-wrap leading-snug mt-1">
                {renderRich(embed.description)}
              </div>
            ) : null}
          </div>
          {embed.thumbnail ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={embed.thumbnail} alt="" className="h-20 w-20 rounded object-cover shrink-0" />
          ) : null}
        </div>

        {fields.length > 0 ? (
          <div className="grid grid-cols-3 gap-x-4 gap-y-2 mt-3">
            {fields.map((f, i) => (
              <div key={i} className={f.inline ? "col-span-1" : "col-span-3"}>
                <div className="text-[13px] font-bold text-white">{renderRich(f.name)}</div>
                <div className="text-[13px] text-slate-300 whitespace-pre-wrap">{renderRich(f.value)}</div>
              </div>
            ))}
          </div>
        ) : null}

        {embed.image ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={embed.image} alt="" className="mt-3 max-h-72 w-full rounded object-cover" />
        ) : null}

        {embed.footer?.text || embed.timestamp ? (
          <div className="flex items-center gap-1.5 mt-3 text-[11px] text-slate-400">
            {embed.footer?.icon_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={embed.footer.icon_url} alt="" className="h-4 w-4 rounded-full object-cover" />
            ) : null}
            <span>{embed.footer?.text ?? ""}</span>
            {embed.timestamp ? <span>· today at {new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span> : null}
          </div>
        ) : null}

        {!embed.title && !embed.description && fields.length === 0 ? (
          <p className="text-sm text-slate-500 italic">Nothing to preview yet — add a title or description.</p>
        ) : null}
      </div>
    </div>
  );
}
