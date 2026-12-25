import { ArrowRight, Film, MessageSquareText, Sparkles, Ticket, TrendingUp } from 'lucide-react'
import { Link } from 'react-router-dom'
import FeaturedSpotlight from '../components/FeaturedSpotlight'
import { SAMPLE_MOVIES } from '../data/sampleMovies'
import { movieDetailPath } from '../data/movieDetails'

const picks = ['Kirik Party', 'Eega', 'Super Deluxe', 'Manjummel Boys', 'Interstellar'].map((title) => SAMPLE_MOVIES.find((movie) => movie.title === title)).filter(Boolean)

const features = [
  { title: 'Explore Movies', description: 'Browse movie collections by language and genre.', to: '/movies', icon: Film },
  { title: 'AI Assistant', description: 'Discover films and ask questions about cinema.', to: '/ai-assistant', icon: Sparkles },
  { title: 'Movie Reviews', description: 'Read and share audience opinions.', to: '/reviews', icon: MessageSquareText },
  { title: 'My Bookings', description: 'View your tickets and seat bookings.', to: '/bookings', icon: Ticket },
]

function HomePage() {
  return (
    <>
      <FeaturedSpotlight />
      <section className="mx-auto max-w-7xl px-4 pt-12 sm:px-6 lg:px-8">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-amber-400"><TrendingUp className="h-4 w-4" /> Curated picks</p>
            <h2 className="mt-2 font-display text-3xl font-bold text-white">Across the cinema map</h2>
          </div>
          <Link to="/movies" className="inline-flex items-center gap-2 text-sm font-semibold text-amber-300 hover:text-amber-200">View catalog <ArrowRight className="h-4 w-4" /></Link>
        </div>
        <div className="mt-5 flex snap-x gap-4 overflow-x-auto pb-3">
          {picks.map((movie) => (
            <Link key={movie.id} to={movieDetailPath(movie)} className="group w-36 shrink-0 snap-start sm:w-44">
              <img src={movie.poster_url} alt="" loading="lazy" className="aspect-[2/3] w-full rounded-xl border border-white/10 object-cover transition group-hover:border-amber-400/60" />
              <h3 className="mt-2 font-semibold text-white">{movie.title}</h3>
              <p className="text-xs text-zinc-400">{movie.language} · {movie.year}</p>
            </Link>
          ))}
        </div>
      </section>
      <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">Discover CineHub</p>
        <h2 className="mt-2 font-display text-3xl font-bold text-white">Explore the hub</h2>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {features.map(({ title, description, to, icon: Icon }) => (
            <Link key={to} to={to} className="group rounded-2xl border border-white/10 bg-[#10131e] p-5 transition hover:border-amber-400/40 hover:bg-[#171a25]">
              <Icon className="h-6 w-6 text-amber-400" />
              <h3 className="mt-4 font-display text-lg font-semibold text-white">{title}</h3>
              <p className="mt-2 text-sm text-zinc-400">{description}</p>
              <span className="mt-4 inline-flex items-center gap-2 text-sm font-medium text-amber-300">
                Open <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
              </span>
            </Link>
          ))}
        </div>
      </section>
    </>
  )
}

export default HomePage
