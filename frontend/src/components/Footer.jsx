import { Link } from 'react-router-dom'
import { Clapperboard } from 'lucide-react'

function Footer() {
  return (
    <footer className="mt-auto border-t border-white/[0.07] bg-[#06070c]">
      <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 py-8 text-xs text-zinc-500 sm:flex-row sm:px-6 lg:px-8">
        <div className="flex items-center gap-2 text-zinc-300">
          <Clapperboard className="h-4 w-4 text-amber-400" />
          <span className="font-display font-semibold">CineHub AI</span>
          <span className="text-zinc-600">·</span>
          <span className="text-zinc-500">Phase 6 · Deployment Setup</span>
        </div>

        <div className="flex flex-wrap items-center gap-5">
          <Link to="/" className="transition hover:text-zinc-200">
            Home
          </Link>
          <Link to="/movies" className="transition hover:text-zinc-200">
            Movies
          </Link>
          <Link to="/ai-assistant" className="transition hover:text-zinc-200">
            AI Assistant
          </Link>
          <Link to="/bookings" className="transition hover:text-zinc-200">
            My Bookings
          </Link>
          <Link to="/login" className="transition hover:text-zinc-200">
            Login
          </Link>
        </div>

        <p>Built with React, Vite, Tailwind CSS, FastAPI &amp; MySQL.</p>
      </div>
    </footer>
  )
}

export default Footer
