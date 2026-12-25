import { useEffect, useRef } from 'react'
import { Heart, Star, X } from 'lucide-react'

function MovieDetailsDialog({ movie, saved, onSave, onClose }) {
  const dialog = useRef(null)

  useEffect(() => {
    const element = dialog.current
    if (!element.open) element.showModal()
  }, [])

  return (
    <dialog ref={dialog} onCancel={(event) => { event.preventDefault(); onClose() }} onClick={(event) => { if (event.target === event.currentTarget) onClose() }}
      className="m-auto max-h-[90vh] w-[min(92vw,640px)] overflow-auto rounded-2xl border border-white/15 bg-[#121520] p-0 text-white shadow-2xl backdrop:bg-black/75">
      <div className="relative grid gap-5 p-5 sm:grid-cols-[180px_1fr] sm:p-6">
        <button type="button" onClick={onClose} aria-label="Close movie details" className="absolute right-3 top-3 rounded-full bg-black/50 p-2 text-white hover:bg-white/15"><X className="h-5 w-5" /></button>
        {movie.poster_url && <img src={movie.poster_url} alt="" className="mx-auto aspect-[2/3] w-36 rounded-xl object-cover sm:w-full" />}
        <div className="self-center pr-5">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-amber-400">Movie details</p>
          <h2 className="mt-2 font-display text-3xl font-bold">{movie.title}</h2>
          <div className="mt-3 flex flex-wrap gap-2 text-xs text-zinc-300">
            {[movie.year ?? movie.release_year, movie.genre, movie.language].filter(Boolean).map((value) => <span key={value} className="rounded-full border border-white/15 px-3 py-1">{value}</span>)}
          </div>
          {movie.rating && <p className="mt-4 inline-flex items-center gap-1 text-sm text-amber-300"><Star className="h-4 w-4 fill-amber-400" /> {movie.rating}</p>}
          {(movie.tagline || movie.description) && <p className="mt-3 text-sm leading-relaxed text-zinc-300">{movie.tagline || movie.description}</p>}
          <button type="button" onClick={() => onSave(movie)} aria-pressed={saved} className="mt-5 inline-flex items-center gap-2 rounded-xl bg-amber-400 px-4 py-2.5 text-sm font-semibold text-zinc-950 hover:bg-amber-300">
            <Heart className={`h-4 w-4 ${saved ? 'fill-current' : ''}`} /> {saved ? 'Remove from saved' : 'Save movie'}
          </button>
        </div>
      </div>
    </dialog>
  )
}

export default MovieDetailsDialog
