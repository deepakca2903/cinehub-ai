import { useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import {
  Clapperboard,
  Film,
  Home,
  LogIn,
  LogOut,
  Menu,
  MessageSquareText,
  Sparkles,
  Ticket,
  User,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const NAV_ITEMS = [
  { label: 'Home', to: '/', icon: Home, type: 'route' },
  { label: 'Movies', to: '/#movies', icon: Film, type: 'hash' },
  { label: 'AI Assistant', to: '/ai-assistant', icon: Sparkles, type: 'route' },
  { label: 'Reviews', to: '/reviews', icon: MessageSquareText, type: 'route' },
  { label: 'My Bookings', to: '/bookings', icon: Ticket, type: 'route' },
]

function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const { isAuthenticated, user, logout } = useAuth()

  const handleMoviesClick = (event) => {
    setMobileOpen(false)
    if (location.pathname === '/') {
      event.preventDefault()
      const el = document.getElementById('movies')
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
    }
  }

  const handleLogout = () => {
    setMobileOpen(false)
    logout()
    navigate('/login')
  }

  return (
    <header className="sticky top-0 z-50 border-b border-white/[0.07] bg-[#07080d]/80 backdrop-blur-xl">
      <nav
        aria-label="Primary navigation"
        className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8"
      >
        {/* Brand logo */}
        <Link
          to="/"
          onClick={() => setMobileOpen(false)}
          className="group flex items-center gap-2.5 text-white transition"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-400 to-rose-600 p-[1px] shadow-lg shadow-amber-500/15">
            <span className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#0c0e16]">
              <Clapperboard className="h-5 w-5 text-amber-400 transition group-hover:scale-105" />
            </span>
          </span>
          <div className="flex flex-col leading-none">
            <span className="font-display text-lg font-bold tracking-tight text-white">
              CineHub <span className="text-amber-400">AI</span>
            </span>
            <span className="mt-0.5 text-[10px] font-medium uppercase tracking-[0.2em] text-zinc-400">
              Cinema Hub
            </span>
          </div>
        </Link>

        {/* Desktop links */}
        <div className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            if (item.type === 'hash') {
              return (
                <a
                  key={item.label}
                  href={item.to}
                  onClick={handleMoviesClick}
                  className="flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium text-zinc-300 transition hover:bg-white/[0.06] hover:text-white"
                >
                  <Icon className="h-4 w-4 text-zinc-400" />
                  {item.label}
                </a>
              )
            }

            return (
              <NavLink
                key={item.label}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                    isActive
                      ? item.to === '/ai-assistant'
                        ? 'bg-purple-500/15 text-purple-300'
                        : 'bg-white/[0.09] text-amber-300'
                      : 'text-zinc-300 hover:bg-white/[0.06] hover:text-white'
                  }`
                }
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </NavLink>
            )
          })}
        </div>

        {/* Desktop auth actions */}
        <div className="hidden items-center gap-2.5 md:flex">
          {isAuthenticated ? (
            <>
              <NavLink
                to="/profile"
                className={({ isActive }) =>
                  `inline-flex items-center gap-2 rounded-full border px-3.5 py-2 text-sm font-medium transition ${
                    isActive
                      ? 'border-amber-400/50 bg-amber-400/15 text-amber-200'
                      : 'border-white/12 bg-white/[0.05] text-zinc-200 hover:border-amber-400/40 hover:text-white'
                  }`
                }
              >
                <User className="h-4 w-4 text-amber-400" />
                <span className="max-w-[120px] truncate">{user?.name}</span>
              </NavLink>
              <button
                type="button"
                onClick={handleLogout}
                title="Log out"
                aria-label="Log out"
                className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-white/[0.04] text-zinc-400 transition hover:border-rose-500/40 hover:bg-rose-500/15 hover:text-rose-200"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </>
          ) : (
            <>
              <Link
                to="/register"
                className="rounded-lg px-3 py-2 text-sm font-medium text-zinc-300 transition hover:text-white"
              >
                Register
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-full border border-amber-400/35 bg-gradient-to-r from-amber-400/15 to-rose-500/15 px-4 py-2 text-sm font-semibold text-amber-200 transition hover:border-amber-300/60 hover:from-amber-400/25 hover:to-rose-500/25 hover:text-white"
              >
                <LogIn className="h-4 w-4" />
                Login
              </Link>
            </>
          )}
        </div>

        {/* Mobile menu toggle */}
        <button
          type="button"
          aria-label="Toggle navigation menu"
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((open) => !open)}
          className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-white/10 bg-white/[0.04] text-zinc-200 transition hover:bg-white/[0.08] md:hidden"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </nav>

      {/* Mobile menu panel */}
      {mobileOpen && (
        <div className="border-t border-white/[0.07] bg-[#0a0c13]/95 px-4 pb-5 pt-3 backdrop-blur-xl md:hidden">
          <div className="flex flex-col gap-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon
              if (item.type === 'hash') {
                return (
                  <a
                    key={item.label}
                    href={item.to}
                    onClick={handleMoviesClick}
                    className="flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium text-zinc-300 hover:bg-white/[0.06] hover:text-white"
                  >
                    <Icon className="h-4 w-4 text-zinc-400" />
                    {item.label}
                  </a>
                )
              }

              return (
                <NavLink
                  key={item.label}
                  to={item.to}
                  end={item.to === '/'}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium ${
                      isActive
                        ? item.to === '/ai-assistant'
                          ? 'bg-purple-500/15 text-purple-300'
                          : 'bg-white/[0.08] text-amber-300'
                        : 'text-zinc-300 hover:bg-white/[0.06] hover:text-white'
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </NavLink>
              )
            })}

            {isAuthenticated ? (
              <>
                <Link
                  to="/profile"
                  onClick={() => setMobileOpen(false)}
                  className="mt-2 flex items-center gap-2.5 rounded-lg border border-white/10 bg-white/[0.05] px-3 py-2.5 text-sm font-medium text-amber-200"
                >
                  <User className="h-4 w-4" />
                  Profile ({user?.name})
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="mt-1 flex items-center justify-center gap-2 rounded-lg border border-rose-500/35 bg-rose-500/15 px-4 py-2.5 text-sm font-semibold text-rose-200"
                >
                  <LogOut className="h-4 w-4" />
                  Log Out
                </button>
              </>
            ) : (
              <div className="mt-2 flex flex-col gap-2">
                <Link
                  to="/login"
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-amber-400 to-rose-500 px-4 py-2.5 text-sm font-semibold text-zinc-950"
                >
                  <LogIn className="h-4 w-4" />
                  Login
                </Link>
                <Link
                  to="/register"
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center justify-center rounded-lg border border-white/12 bg-white/[0.04] px-4 py-2.5 text-sm font-medium text-zinc-200"
                >
                  Create Account
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  )
}

export default Navbar
