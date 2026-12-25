import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Clock, Heart, Info, Sparkles, Star } from 'lucide-react'

const DEFAULT_PALETTE = {
  from: '#0d0c1d',
  via: '#22153b',
  to: '#6d28d9',
  accent: '#c084fc',
  glow: 'rgba(168, 85, 247, 0.32)',
}

/**
 * Decorative vector motif drawn inside poster cards
 * so the grid looks cinematic without relying on external image URLs.
 */
function PosterMotif({ motif, accent }) {
  switch (motif) {
    case 'eclipse':
      return (
        <svg viewBox="0 0 240 160" className="h-full w-full opacity-70" aria-hidden="true">
          <circle cx="128" cy="76" r="46" fill={accent} fillOpacity="0.18" />
          <circle cx="128" cy="76" r="38" stroke={accent} strokeWidth="2" strokeOpacity="0.7" fill="#090c14" />
          <circle cx="140" cy="70" r="32" fill="#090c14" />
        </svg>
      )
    case 'orbit':
      return (
        <svg viewBox="0 0 240 160" className="h-full w-full opacity-75" aria-hidden="true">
          <ellipse cx="120" cy="82" rx="84" ry="26" transform="rotate(-18 120 82)" stroke={accent} strokeWidth="1.5" fill="none" strokeOpacity="0.65" />
          <ellipse cx="120" cy="82" rx="58" ry="18" transform="rotate(14 120 82)" stroke="#ffffff" strokeWidth="1" fill="none" strokeOpacity="0.25" />
          <circle cx="120" cy="82" r="14" fill={accent} fillOpacity="0.85" />
        </svg>
      )
    case 'moon':
      return (
        <svg viewBox="0 0 240 160" className="h-full w-full opacity-75" aria-hidden="true">
          <circle cx="150" cy="64" r="34" fill={accent} fillOpacity="0.22" />
          <circle cx="150" cy="64" r="24" fill={accent} fillOpacity="0.5" />
          <path d="M0 132 Q70 96 140 124 T240 112 L240 160 L0 160 Z" fill="#07080d" fillOpacity="0.65" />
        </svg>
      )
    case 'reel':
      return (
        <svg viewBox="0 0 240 160" className="h-full w-full opacity-65" aria-hidden="true">
          <circle cx="120" cy="78" r="44" stroke={accent} strokeWidth="2" fill="none" strokeOpacity="0.6" />
          <circle cx="120" cy="78" r="10" fill={accent} fillOpacity="0.8" />
          <circle cx="120" cy="52" r="9" fill="#07080d" stroke={accent} strokeWidth="1.5" />
          <circle cx="146" cy="78" r="9" fill="#07080d" stroke={accent} strokeWidth="1.5" />
          <circle cx="120" cy="104" r="9" fill="#07080d" stroke={accent} strokeWidth="1.5" />
          <circle cx="94" cy="78" r="9" fill="#07080d" stroke={accent} strokeWidth="1.5" />
        </svg>
      )
    case 'curtain':
      return (
        <svg viewBox="0 0 240 160" className="h-full w-full opacity-65" aria-hidden="true">
          <path d="M0 0 Q55 60 22 160 L0 160 Z" fill={accent} fillOpacity="0.22" />
          <path d="M240 0 Q185 60 218 160 L240 160 Z" fill={accent} fillOpacity="0.22" />
          <circle cx="120" cy="74" r="26" fill={accent} fillOpacity="0.12" />
        </svg>
      )
    case 'horizon':
      return (
        <svg viewBox="0 0 240 160" className="h-full w-full opacity-70" aria-hidden="true">
          <line x1="20" y1="92" x2="220" y2="92" stroke={accent} strokeWidth="1.5" strokeOpacity="0.7" />
          <circle cx="120" cy="92" r="24" fill={accent} fillOpacity="0.22" />
          <line x1="56" y1="106" x2="184" y2="106" stroke={accent} strokeWidth="1" strokeOpacity="0.35" />
          <line x1="84" y1="118" x2="156" y2="118" stroke={accent} strokeWidth="1" strokeOpacity="0.2" />
        </svg>
      )
    default:
      return (
        <svg viewBox="0 0 240 160" className="h-full w-full opacity-70" aria-hidden="true">
          <line x1="0" y1="130" x2="170" y2="10" stroke={accent} strokeWidth="2" strokeOpacity="0.45" />
          <line x1="60" y1="150" x2="240" y2="25" stroke={accent} strokeWidth="1.5" strokeOpacity="0.3" />
          <line x1="110" y1="160" x2="240" y2="70" stroke="#ffffff" strokeWidth="1" strokeOpacity="0.2" />
        </svg>
      )
  }
}

function formatDuration(movie) {
  if (movie.duration) return movie.duration
  if (typeof movie.duration_minutes === 'number' && movie.duration_minutes > 0) {
    const hrs = Math.floor(movie.duration_minutes / 60)
    const mins = movie.duration_minutes % 60
    return hrs > 0 ? `${hrs}h ${mins}m` : `${mins}m`
  }
  return 'Runtime N/A'
}

/**
 * Reusable MovieCard supporting both:
 * - Phase 1 sample catalog items (tagline, year, duration, palette, motif, badge)
 * - Phase 3.3 MySQL movie records (description, release_year, duration_minutes, optional rating/genre/reason)
 */
function MovieCard({
  movie,
  aiReason = null,
  aiReasonTitle = 'Why CineHub AI Picked This',
  accentVariant = 'amber',
  onOpen,
  detailPath,
  onSave,
  saved = false,
}) {
  const [failedPosterUrl, setFailedPosterUrl] = useState(null)
  const posterFailed = Boolean(movie.poster_url && failedPosterUrl === movie.poster_url)
  const palette = movie.palette || DEFAULT_PALETTE
  const displayGenre = movie.genre || 'Genre not listed'
  const displayYear = movie.year ?? movie.release_year ?? null
  const displayDescription = movie.tagline || movie.description || ''
  const hasRating = movie.rating !== null && movie.rating !== undefined && movie.rating !== ''
  const displayBadge = movie.badge || (aiReason ? 'AI Pick' : 'Catalog')
  const hoverBorderClass =
    accentVariant === 'purple'
      ? 'hover:border-purple-400/45'
      : 'hover:border-amber-400/35'

  return (
    <article
      className={`group flex flex-col overflow-hidden rounded-2xl border border-white/[0.08] bg-[#10131e] transition duration-300 hover:-translate-y-1 ${hoverBorderClass} hover:shadow-2xl hover:shadow-black/60`}
    >
      {/* Poster area */}
      <div
        className="relative aspect-[3/4] w-full overflow-hidden p-4"
        style={{
          backgroundImage: `linear-gradient(155deg, ${palette.from} 0%, ${palette.via} 55%, ${palette.to} 100%)`,
        }}
      >
        {movie.poster_url && !posterFailed ? (
          <img
            src={movie.poster_url}
            alt={movie.title}
            className="absolute inset-0 h-full w-full object-cover transition duration-500 group-hover:scale-105"
            loading="lazy"
            onError={() => setFailedPosterUrl(movie.poster_url)}
          />
        ) : (
          <>
            {/* Ambient spotlight glow */}
            <div
              className="pointer-events-none absolute -right-8 -top-8 h-40 w-40 rounded-full blur-3xl transition duration-500 group-hover:scale-125"
              style={{ backgroundColor: palette.glow }}
            />
            {/* Decorative motif */}
            <div className="absolute inset-0 flex items-center justify-center">
              <PosterMotif motif={movie.motif || 'orbit'} accent={palette.accent} />
            </div>
          </>
        )}

        {/* Dark bottom fade for crisp typography */}
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-2/3 bg-gradient-to-t from-[#090b12] via-[#090b12]/65 to-transparent" />

        {/* Top badges */}
        <div className="relative z-10 flex items-center justify-between gap-2">
          <span className="rounded-full border border-white/15 bg-black/45 px-2.5 py-1 text-[11px] font-medium tracking-wide text-zinc-100 backdrop-blur-md">
            {displayBadge}
          </span>
          {hasRating && (
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/30 bg-black/55 px-2 py-1 text-xs font-semibold text-amber-300 backdrop-blur-md">
              <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
              {typeof movie.rating === 'number' ? movie.rating.toFixed(1) : movie.rating}
            </span>
          )}
        </div>

        {/* Poster bottom title overlay */}
        <div className="absolute inset-x-4 bottom-4 z-10">
          <p
            className="text-[11px] font-semibold uppercase tracking-[0.18em]"
            style={{ color: palette.accent }}
          >
            {displayGenre}
            {displayYear ? ` · ${displayYear}` : ''}
          </p>
          <h3 className="mt-1 font-display text-xl font-bold leading-tight text-white">
            {movie.title}
          </h3>
        </div>
        {detailPath && <Link to={detailPath} aria-label={`Open ${movie.title} details`} className="absolute inset-0 z-20 rounded-t-2xl focus-visible:outline-2 focus-visible:outline-amber-400" />}
      </div>

      {/* Card metadata footer */}
      <div className="flex flex-1 flex-col justify-between gap-3 p-4">
        <div className="space-y-3">
          {displayDescription && (
            <p className="line-clamp-3 text-xs leading-relaxed text-zinc-400">
              {displayDescription}
            </p>
          )}

          {aiReason && (
            <div className="rounded-xl border border-purple-500/25 bg-purple-500/10 p-2.5 text-xs leading-relaxed text-purple-100">
              <div className="mb-1 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-purple-300">
                <Sparkles className="h-3 w-3" />
                {aiReasonTitle}
              </div>
              <p>{aiReason}</p>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-white/[0.06] pt-3 text-xs text-zinc-400">
          {movie.duration || movie.duration_minutes ? (
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3.5 w-3.5 text-zinc-500" />
              {formatDuration(movie)}
            </span>
          ) : <span className="text-zinc-500">{movie.collection || 'Indian Cinema'}</span>}
          <span className="rounded-md bg-white/[0.05] px-2 py-0.5 text-[11px] text-zinc-300">
            {movie.language || 'Language N/A'}
          </span>
        </div>
        {(onOpen || detailPath) && (
          <div className="flex gap-2">
            {detailPath ? (
              <Link to={detailPath} className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg border border-white/10 py-2 text-xs font-semibold text-zinc-200 hover:bg-white/10">
                <Info className="h-4 w-4" /> Details
              </Link>
            ) : (
              <button type="button" onClick={() => onOpen(movie)} className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg border border-white/10 py-2 text-xs font-semibold text-zinc-200 hover:bg-white/10"><Info className="h-4 w-4" /> Details</button>
            )}
            {onSave && (
              <button type="button" onClick={() => onSave(movie)} aria-label={saved ? `Remove ${movie.title} from saved movies` : `Save ${movie.title}`} aria-pressed={saved} className={`rounded-lg border px-3 py-2 ${saved ? 'border-rose-400/40 bg-rose-400/10 text-rose-300' : 'border-white/10 text-zinc-400 hover:text-rose-300'}`}>
                <Heart className={`h-4 w-4 ${saved ? 'fill-current' : ''}`} />
              </button>
            )}
          </div>
        )}
      </div>
    </article>
  )
}

export default MovieCard
