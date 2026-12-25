import { Film, Globe2, Heart } from 'lucide-react'
import { Link } from 'react-router-dom'

function getInitials(name = '') {
  return name
    .replace(/\./g, '')
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || '')
    .join('')
}

function DirectorCard({ director, onToggleFavorite, busyFavorite = false }) {
  const isIndian = director.region === 'indian'

  return (
    <article className="group flex flex-col overflow-hidden rounded-2xl border border-white/[0.08] bg-[#10131e] transition duration-300 hover:-translate-y-1 hover:border-purple-400/45 hover:shadow-2xl hover:shadow-purple-950/30">
      <Link to={`/directors/${director.id}`} className="relative block aspect-[4/3] overflow-hidden bg-gradient-to-br from-[#161229] via-[#0e111d] to-[#080a11]">
        {director.profile_image_url ? (
          <img
            src={director.profile_image_url}
            alt={director.name}
            className="h-full w-full object-cover object-top transition duration-500 group-hover:scale-105"
            loading="lazy"
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center bg-[radial-gradient(ellipse_at_top,_rgba(168,85,247,0.22)_0%,_rgba(16,19,30,0.95)_70%)]">
            <span className="flex h-16 w-16 items-center justify-center rounded-2xl border border-purple-400/35 bg-purple-500/15 font-display text-xl font-bold text-purple-200 shadow-lg shadow-purple-950/50">
              {getInitials(director.name)}
            </span>
            <span className="mt-2.5 text-[10px] uppercase tracking-[0.18em] text-zinc-500">
              {director.tmdb_synced ? 'No Photo' : 'Awaiting TMDB Sync'}
            </span>
          </div>
        )}

        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-1/2 bg-gradient-to-t from-[#090b12] via-[#090b12]/60 to-transparent" />

        <div className="absolute left-3 top-3 flex items-center gap-1.5">
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider backdrop-blur-md ${
              isIndian
                ? 'border-fuchsia-400/35 bg-fuchsia-950/60 text-fuchsia-200'
                : 'border-purple-400/35 bg-purple-950/60 text-purple-200'
            }`}
          >
            <Globe2 className="h-3 w-3" />
            {isIndian ? 'Indian' : 'International'}
          </span>
        </div>

        <div className="absolute bottom-3 left-3 right-3 flex items-end justify-between gap-2">
          <div>
            <h3 className="font-display text-lg font-bold leading-tight text-white">
              {director.name}
            </h3>
            <p className="mt-0.5 inline-flex items-center gap-1 text-[11px] text-purple-200/90">
              <Film className="h-3 w-3" />
              {director.movie_count} {director.movie_count === 1 ? 'movie' : 'movies'} in catalog
            </p>
          </div>
        </div>
      </Link>

      <div className="flex flex-1 flex-col justify-between gap-3 p-4">
        <div className="space-y-2.5">
          <p className="line-clamp-2 text-xs leading-relaxed text-zinc-400">
            {director.biography ||
              'Biography will load automatically when synced with TMDB. Explore style metadata and catalog movies inside.'}
          </p>

          {director.known_genres?.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {director.known_genres.slice(0, 3).map((genre) => (
                <span
                  key={genre}
                  className="rounded-md border border-white/[0.07] bg-white/[0.04] px-2 py-0.5 text-[10px] text-zinc-300"
                >
                  {genre}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="flex items-center justify-between gap-2 border-t border-white/[0.06] pt-3">
          <span className="truncate text-[11px] text-zinc-500">
            {(director.supported_languages || []).slice(0, 3).join(' · ') || '—'}
          </span>

          <div className="flex items-center gap-1.5">
            {onToggleFavorite && (
              <button
                type="button"
                disabled={busyFavorite}
                onClick={(event) => {
                  event.preventDefault()
                  onToggleFavorite(director)
                }}
                aria-label={director.is_favorite ? `Unfollow ${director.name}` : `Follow ${director.name}`}
                className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border transition disabled:opacity-50 ${
                  director.is_favorite
                    ? 'border-pink-400/45 bg-pink-500/20 text-pink-300'
                    : 'border-white/10 bg-white/[0.04] text-zinc-400 hover:border-pink-400/40 hover:text-pink-200'
                }`}
              >
                <Heart className={`h-3.5 w-3.5 ${director.is_favorite ? 'fill-pink-400' : ''}`} />
              </button>
            )}

            <Link
              to={`/directors/${director.id}`}
              className="rounded-lg border border-purple-500/30 bg-purple-500/15 px-3 py-1.5 text-[11px] font-semibold text-purple-200 transition hover:bg-purple-500/25 hover:text-white"
            >
              View Profile
            </Link>
          </div>
        </div>
      </div>
    </article>
  )
}

export default DirectorCard
