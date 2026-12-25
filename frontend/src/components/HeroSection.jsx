import { ArrowRight, Search, Sparkles, X } from 'lucide-react'

const QUICK_TAGS = ['Hindi', 'Telugu', 'Tamil', 'Kannada', 'Malayalam']

function HeroSection({ searchQuery, onSearchChange, onSearchSubmit, onQuickSearch }) {
  return (
    <section className="relative overflow-hidden border-b border-white/[0.06] bg-[#07080d]">
      {/* Cinematic layered backdrop (projector beam, ambient glow & subtle grain) */}
      <div className="pointer-events-none absolute inset-0" aria-hidden="true">
        {/* Deep auditorium base gradient */}
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_rgba(245,184,65,0.18)_0%,_rgba(225,29,72,0.10)_28%,_rgba(12,15,26,0.92)_62%,_#07080d_100%)]" />
        {/* Warm projector light cone from top-right */}
        <div
          className="absolute -right-24 -top-24 h-[520px] w-[680px] rotate-[-16deg] opacity-40 blur-3xl"
          style={{
            background:
              'conic-gradient(from 195deg at 75% 15%, rgba(245,184,65,0.42), rgba(225,29,72,0.18), transparent 42%)',
          }}
        />
        {/* Secondary soft crimson backlight */}
        <div className="absolute -left-24 bottom-0 h-80 w-80 rounded-full bg-rose-600/12 blur-3xl" />
        {/* Subtle film reel arc artwork on the right */}
        <svg
          viewBox="0 0 600 600"
          className="absolute -right-28 top-1/2 hidden h-[580px] w-[580px] -translate-y-1/2 opacity-[0.14] lg:block"
        >
          <circle cx="300" cy="300" r="260" stroke="#f5b841" strokeWidth="1" fill="none" strokeDasharray="6 10" />
          <circle cx="300" cy="300" r="205" stroke="#ffffff" strokeWidth="1" fill="none" strokeOpacity="0.5" />
          <circle cx="300" cy="300" r="145" stroke="#fb7185" strokeWidth="1.5" fill="none" strokeDasharray="18 14" />
          <circle cx="300" cy="300" r="88" stroke="#f5b841" strokeWidth="1" fill="none" />
          <circle cx="300" cy="300" r="14" fill="#f5b841" fillOpacity="0.6" />
        </svg>
        {/* Fine texture */}
        <div className="cinema-grain absolute inset-0 opacity-25" />
        {/* Bottom vignette into page surface */}
        <div className="absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#07080d] to-transparent" />
      </div>

      {/* Foreground hero content */}
      <div className="relative mx-auto max-w-7xl px-4 pb-20 pt-20 sm:px-6 sm:pb-24 sm:pt-24 lg:px-8 lg:pb-28 lg:pt-28">
        <div className="max-w-3xl">
          {/* Eyebrow pill */}
          <div className="inline-flex items-center gap-2 rounded-full border border-amber-400/25 bg-amber-400/10 px-3.5 py-1.5 text-xs font-medium text-amber-200 backdrop-blur-md">
            <Sparkles className="h-3.5 w-3.5 text-amber-400" />
            Indian Cinema · Discover Across Languages
          </div>

          {/* Primary headline */}
          <h1 className="mt-6 font-display text-4xl font-extrabold leading-[1.08] tracking-tight text-white sm:text-5xl lg:text-6xl">
            Every Great Story Starts With the{' '}
            <span className="bg-gradient-to-r from-amber-300 via-amber-400 to-rose-400 bg-clip-text text-transparent">
              Right Screen
            </span>
          </h1>

          {/* Supporting subtitle */}
          <p className="mt-5 max-w-2xl text-base leading-relaxed text-zinc-300 sm:text-lg">
            Welcome to CineHub AI — explore standout stories from Hindi, Telugu, Tamil, Kannada, and Malayalam cinema.
          </p>

          {/* Search bar */}
          <form
            onSubmit={onSearchSubmit}
            className="mt-8 flex max-w-2xl flex-col gap-3 sm:flex-row"
            role="search"
            aria-label="Search Indian movies"
          >
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-zinc-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(event) => onSearchChange(event.target.value)}
                placeholder="Search Indian movies by title, genre, language, or year…"
                aria-label="Search Indian movies"
                className="w-full rounded-2xl border border-white/12 bg-[#0d1019]/85 py-3.5 pl-12 pr-11 text-sm text-white placeholder-zinc-500 shadow-xl shadow-black/40 backdrop-blur-md transition focus:border-amber-400/60 focus:outline-none focus:ring-2 focus:ring-amber-400/20"
              />
              {searchQuery && (
                <button
                  type="button"
                  onClick={() => onSearchChange('')}
                  aria-label="Clear search"
                  className="absolute right-3 top-1/2 -translate-y-1/2 rounded-full p-1 text-zinc-400 transition hover:bg-white/10 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>

            <button
              type="submit"
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-amber-400 to-rose-500 px-6 py-3.5 text-sm font-semibold text-zinc-950 shadow-lg shadow-amber-500/20 transition hover:brightness-110 active:scale-[0.98]"
            >
              {searchQuery.trim() ? 'Search' : 'Explore movies'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          {/* Quick search suggestion chips */}
          <div className="mt-5 flex flex-wrap items-center gap-2 text-xs text-zinc-400">
            <span className="mr-1 text-zinc-500">Try:</span>
            {QUICK_TAGS.map((tag) => (
              <button
                key={tag}
                type="button"
                onClick={() => onQuickSearch ? onQuickSearch(tag) : onSearchChange(tag)}
                className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-zinc-300 transition hover:border-amber-400/40 hover:bg-amber-400/10 hover:text-amber-200"
              >
                {tag}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}

export default HeroSection
