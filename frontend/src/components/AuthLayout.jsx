import { Clapperboard } from 'lucide-react'
import { Link } from 'react-router-dom'

function AuthLayout({ title, subtitle, eyebrow, children, footer }) {
  return (
    <section className="relative flex min-h-[calc(100vh-140px)] items-center justify-center overflow-hidden px-4 py-14 sm:px-6">
      {/* Subtle cinematic ambient background */}
      <div className="pointer-events-none absolute inset-0" aria-hidden="true">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(245,184,65,0.12)_0%,_rgba(225,29,72,0.07)_30%,_transparent_70%)]" />
        <div className="cinema-grain absolute inset-0 opacity-20" />
      </div>

      <div className="relative w-full max-w-md">
        <div className="rounded-3xl border border-white/[0.09] bg-[#0e111b]/90 p-6 shadow-2xl shadow-black/60 backdrop-blur-xl sm:p-8">
          <div className="flex flex-col items-center text-center">
            <Link
              to="/"
              className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-amber-400 to-rose-600 p-[1px] shadow-lg shadow-amber-500/20"
              aria-label="CineHub AI Home"
            >
              <span className="flex h-full w-full items-center justify-center rounded-[15px] bg-[#0c0e16]">
                <Clapperboard className="h-5 w-5 text-amber-400" />
              </span>
            </Link>

            {eyebrow && (
              <span className="mt-4 rounded-full border border-amber-400/25 bg-amber-400/10 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-amber-200">
                {eyebrow}
              </span>
            )}

            <h1 className="mt-3 font-display text-2xl font-bold tracking-tight text-white sm:text-3xl">
              {title}
            </h1>
            {subtitle && (
              <p className="mt-2 text-sm leading-relaxed text-zinc-400">{subtitle}</p>
            )}
          </div>

          <div className="mt-7">{children}</div>

          {footer && (
            <div className="mt-6 border-t border-white/[0.07] pt-5 text-center text-sm text-zinc-400">
              {footer}
            </div>
          )}
        </div>
      </div>
    </section>
  )
}

export default AuthLayout
