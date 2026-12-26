"use client";

/**
 * Animated guild strip for the dashboard overview.
 * Data is real (bot guilds the signed-in user can manage), passed in from
 * the server component. The track renders the list twice for a seamless
 * loop; clones are aria-hidden and the animation pauses on hover/focus
 * and is disabled under prefers-reduced-motion (see globals.css).
 */

export interface StripGuild {
  id: string;
  name: string;
  iconUrl: string | null;
  members: number;
}

function GuildCard({ guild, clone = false }: { guild: StripGuild; clone?: boolean }) {
  return (
    <a
      href={`/dashboard/guild/${guild.id}`}
      data-guild-clone={clone || undefined}
      aria-hidden={clone || undefined}
      tabIndex={clone ? -1 : undefined}
      className="group/card flex shrink-0 items-center gap-3 rounded-2xl border border-white/[0.07] bg-ink-850 px-4 py-3 transition-colors hover:border-iris-500/50 focus-visible:border-iris-500/60"
    >
      {guild.iconUrl ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={guild.iconUrl} alt="" loading="lazy" className="h-10 w-10 rounded-xl object-cover border border-white/10" />
      ) : (
        <span className="h-10 w-10 rounded-xl bg-iris-500/15 border border-iris-500/25 flex items-center justify-center font-display font-bold text-iris-200">
          {guild.name.charAt(0).toUpperCase()}
        </span>
      )}
      <span className="min-w-0 max-w-[180px]">
        <span className="block truncate text-sm font-bold text-white group-hover/card:text-iris-200 transition-colors">
          {guild.name}
        </span>
        <span className="block text-[11px] font-semibold text-slate-500">
          {guild.members.toLocaleString()} members
        </span>
      </span>
    </a>
  );
}

export function GuildStrip({ guilds }: { guilds: StripGuild[] }) {
  const visible = guilds.slice(0, 12);
  if (visible.length === 0) return null;

  const animated = visible.length >= 2;
  return (
    <section aria-label="Your managed servers" className="guild-marquee relative overflow-hidden rounded-3xl border border-white/[0.06] bg-ink-900/60 py-4 [mask-image:linear-gradient(to_right,transparent,black_6%,black_94%,transparent)]">
      <div
        className={
          animated
            ? "guild-marquee-track flex w-max gap-3 px-3"
            : "flex gap-3 overflow-x-auto no-scrollbar px-3"
        }
      >
        {visible.map((g) => (
          <GuildCard key={g.id} guild={g} />
        ))}
        {animated &&
          visible.map((g) => (
            <GuildCard key={`${g.id}-clone`} guild={g} clone />
          ))}
      </div>
    </section>
  );
}
