import { useState } from 'react'
import { ArrowRight, Film, MessageSquareText, Sparkles, Ticket } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import HeroSection from '../components/HeroSection'

const features = [
  { title: 'Explore Movies', description: 'Browse movie collections by language and genre.', to: '/movies', icon: Film },
  { title: 'AI Assistant', description: 'Discover films and ask questions about cinema.', to: '/ai-assistant', icon: Sparkles },
  { title: 'Movie Reviews', description: 'Read and share audience opinions.', to: '/reviews', icon: MessageSquareText },
  { title: 'My Bookings', description: 'View your tickets and seat bookings.', to: '/bookings', icon: Ticket },
]

function HomePage() {
  const [searchQuery, setSearchQuery] = useState('')
  const navigate = useNavigate()

  const handleSearchSubmit = (event) => {
    event.preventDefault()
    const query = searchQuery.trim()
    navigate(query ? `/movies?q=${encodeURIComponent(query)}` : '/movies')
  }

  return (
    <>
      <HeroSection
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        onSearchSubmit={handleSearchSubmit}
        onQuickSearch={(tag) => navigate(`/movies?q=${encodeURIComponent(tag)}`)}
      />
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
