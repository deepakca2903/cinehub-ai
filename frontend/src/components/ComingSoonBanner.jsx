import { Link } from 'react-router-dom'
import { ArrowLeft, Construction } from 'lucide-react'

function ComingSoonBanner({ title, description, plannedItems = [] }) {
  return (
    <section className="mx-auto flex max-w-3xl flex-col items-center px-4 py-24 text-center sm:px-6">
      <span className="flex h-16 w-16 items-center justify-center rounded-2xl border border-amber-400/30 bg-amber-400/10 text-amber-300">
        <Construction className="h-8 w-8" />
      </span>

      <span className="mt-6 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.2em] text-zinc-400">
        Phase 1 · Not Implemented Yet
      </span>

      <h1 className="mt-4 font-display text-3xl font-bold tracking-tight text-white sm:text-4xl">
        {title}
      </h1>
      <p className="mt-3 max-w-xl text-sm leading-relaxed text-zinc-400 sm:text-base">
        {description}
      </p>

      {plannedItems.length > 0 && (
        <div className="mt-8 w-full rounded-2xl border border-white/[0.08] bg-[#0e111a] p-5 text-left">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-amber-400">
            Planned for Future Phases
          </p>
          <ul className="mt-3 space-y-2 text-sm text-zinc-300">
            {plannedItems.map((item) => (
              <li key={item} className="flex items-start gap-2.5">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <Link
        to="/"
        className="mt-8 inline-flex items-center gap-2 rounded-full bg-amber-400 px-6 py-2.5 text-sm font-semibold text-zinc-950 transition hover:bg-amber-300"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Home
      </Link>
    </section>
  )
}

export default ComingSoonBanner
