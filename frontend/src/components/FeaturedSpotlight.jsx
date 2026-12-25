import { useState } from 'react'
import { ArrowLeft, ArrowRight, Compass, Star } from 'lucide-react'
import { Link } from 'react-router-dom'
import { SAMPLE_MOVIES } from '../data/sampleMovies'
import { movieDetailPath } from '../data/movieDetails'

const featuredTitles = ['Kantara', '12th Fail', 'Rangasthalam', '96', 'Premam', 'Interstellar']
const featured = featuredTitles.map((title) => SAMPLE_MOVIES.find((movie) => movie.title === title)).filter(Boolean)

function FeaturedSpotlight() {
  const [index, setIndex] = useState(0)
  const movie = featured[index]
  const move = (step) => setIndex((current) => (current + step + featured.length) % featured.length)

  return (
    <section aria-label="Featured movies" className="relative isolate overflow-hidden border-b border-white/10 bg-[#0a0b13]">
      <div aria-hidden="true" className="absolute inset-0 -z-10 overflow-hidden">
        <div className="absolute inset-0 scale-110 bg-cover bg-center opacity-25 blur-2xl" style={{ backgroundImage: `url(${movie.poster_url})` }} />
        <div className="absolute inset-0 bg-gradient-to-r from-[#090a13] via-[#090a13]/85 to-[#090a13]/30" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#090a13] via-transparent to-[#090a13]/30" />
      </div>
      <div className="mx-auto grid max-w-7xl items-center gap-8 px-4 py-10 sm:px-6 md:grid-cols-[1.2fr_0.8fr] md:py-16 lg:px-8">
        <div>
          <p className="inline-flex items-center gap-2 rounded-full border border-amber-400/25 bg-amber-400/10 px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-amber-300">
            <Compass className="h-4 w-4" /> Featured spotlight
          </p>
          <div aria-live="polite">
            <h1 className="mt-5 font-display text-5xl font-extrabold tracking-tight text-white sm:text-6xl lg:text-7xl">{movie.title}</h1>
            <div className="mt-4 flex flex-wrap items-center gap-2 text-sm text-zinc-300">
              <span className="inline-flex items-center gap-1 font-semibold text-amber-300"><Star className="h-4 w-4 fill-amber-400" /> {movie.rating}</span>
              {[movie.year, movie.genre, movie.language].map((value) => <span key={value} className="rounded-full border border-white/15 bg-white/5 px-3 py-1">{value}</span>)}
            </div>
          </div>
          <p className="mt-5 max-w-xl text-base leading-relaxed text-zinc-300 sm:text-lg">
            Discover standout cinema from across India and beyond. Explore curated collections, from Kannada classics to international favorites.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-3">
            <Link to={movieDetailPath(movie)} className="inline-flex items-center gap-2 rounded-xl bg-amber-400 px-5 py-3 font-semibold text-zinc-950 transition hover:bg-amber-300">
              Explore this movie <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/movies" className="rounded-xl border border-white/20 bg-white/5 px-5 py-3 font-semibold text-white transition hover:bg-white/10">Browse catalog</Link>
          </div>
          <div className="mt-8 flex items-center gap-3">
            <button type="button" onClick={() => move(-1)} aria-label="Previous featured movie" className="rounded-full border border-white/20 p-2 text-white hover:bg-white/10"><ArrowLeft className="h-4 w-4" /></button>
            <div className="flex items-center gap-2">
              {featured.map((item, position) => <button key={item.id} type="button" onClick={() => setIndex(position)} aria-label={`Feature ${item.title}`} aria-pressed={position === index} className={`h-2 rounded-full transition-all ${position === index ? 'w-7 bg-amber-400' : 'w-2 bg-zinc-500 hover:bg-zinc-300'}`} />)}
            </div>
            <button type="button" onClick={() => move(1)} aria-label="Next featured movie" className="rounded-full border border-white/20 p-2 text-white hover:bg-white/10"><ArrowRight className="h-4 w-4" /></button>
          </div>
        </div>
        <div className="mx-auto w-full max-w-[240px] md:max-w-[320px]">
          <img src={movie.poster_url} alt={`${movie.title} poster`} className="aspect-[2/3] w-full rounded-2xl border border-white/15 object-cover shadow-[0_20px_70px_rgba(0,0,0,0.65)]" />
        </div>
      </div>
    </section>
  )
}

export default FeaturedSpotlight
