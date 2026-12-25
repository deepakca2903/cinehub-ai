import { useRef, useState } from 'react'
import {
  Brain,
  Clapperboard,
  Film,
  Lock,
  MessageSquareText,
  Search,
  SlidersHorizontal,
  Sparkles,
  User,
  Zap,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import AIChat from '../components/AIChat'
import MoodRecommendations from '../components/MoodRecommendations'
import MovieRecommendations from '../components/MovieRecommendations'
import NaturalMovieSearch from '../components/NaturalMovieSearch'
import PersonalizedRecommendations from '../components/PersonalizedRecommendations'
import { useAuth } from '../context/AuthContext'

const SUGGESTED_QUESTIONS = [
  'Explain the themes of RRR without major spoilers.',
  'How does 3 Idiots explore pressure in the education system?',
  'Compare the storytelling in Kantara and Baahubali 2.',
  'What makes Drishyam an effective Malayalam thriller?',
  'Tell me about the real events behind Jai Bhim.',
  'Why is Dangal an inspiring sports drama?',
]

const FEATURES = [
  {
    icon: Zap,
    title: 'Real-Time Groq AI',
    description: 'Powered directly by your FastAPI Groq integration with live responses.',
  },
  {
    icon: Film,
    title: 'DB-Grounded Picks',
    description: 'Recommendations & searches validate strictly against real MySQL movie records.',
  },
  {
    icon: Lock,
    title: 'Protected & Private',
    description: 'API keys stay on the server; profiles and history are isolated per user.',
  },
]

const DASHBOARD_TABS = [
  { id: 'chat', label: 'AI Movie Chat', icon: MessageSquareText },
  { id: 'personalized', label: 'For You', icon: Sparkles },
  { id: 'smart', label: 'Smart Picks', icon: SlidersHorizontal },
  { id: 'mood', label: 'Mood Match', icon: Brain },
  { id: 'search', label: 'Natural Search', icon: Search },
]

function AIAssistantPage() {
  const { user } = useAuth()
  const chatRef = useRef(null)
  const [activeTab, setActiveTab] = useState('chat')

  const handleSuggestedClick = (question) => {
    setActiveTab('chat')
    chatRef.current?.sendPrompt(question)
  }

  return (
    <div className="relative min-h-[calc(100vh-140px)] overflow-hidden bg-[#07080d]">
      {/* Dark purple cinematic ambient backdrop */}
      <div className="pointer-events-none absolute inset-0" aria-hidden="true">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_left,_rgba(168,85,247,0.18)_0%,_rgba(88,28,135,0.10)_30%,_rgba(7,8,13,0.95)_68%,_#07080d_100%)]" />
        <div className="absolute -right-24 top-32 h-96 w-96 rounded-full bg-violet-600/12 blur-3xl" />
        <div className="cinema-grain absolute inset-0 opacity-20" />
      </div>

      <section className="relative mx-auto max-w-7xl px-4 py-10 sm:px-6 sm:py-12 lg:px-8">
        {/* Page header */}
        <div className="mb-7 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3.5 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-purple-200">
              <Sparkles className="h-3.5 w-3.5 text-purple-400" />
              CineHub AI Studio
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold tracking-tight text-white sm:text-4xl lg:text-5xl">
              Your Unified{' '}
              <span className="bg-gradient-to-r from-purple-300 via-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
                AI Cinema Hub
              </span>
            </h1>
            <p className="mt-2.5 max-w-2xl text-sm leading-relaxed text-zinc-400 sm:text-base">
              Welcome{user?.name ? `, ${user.name}` : ''}. Switch seamlessly between movie chat, personalized recommendations, smart filters, mood detection, and natural-language search.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="inline-flex items-center gap-2 rounded-2xl border border-purple-500/20 bg-[#101320]/80 px-4 py-2.5 text-xs text-zinc-300 backdrop-blur-md">
              <Clapperboard className="h-4 w-4 text-purple-400" />
              <span>5 AI Tools · Groq + MySQL</span>
            </div>
            <Link
              to="/profile"
              className="inline-flex items-center gap-1.5 rounded-2xl border border-white/10 bg-[#101320]/80 px-4 py-2.5 text-xs font-medium text-zinc-300 transition hover:border-purple-400/45 hover:text-white"
            >
              <User className="h-3.5 w-3.5 text-purple-300" />
              My Profile
            </Link>
          </div>
        </div>

        {/* Unified 5-tab navigation (state preserved across tabs) */}
        <div
          role="tablist"
          aria-label="CineHub AI Assistant tools"
          className="mb-7 flex flex-wrap gap-1.5 rounded-2xl border border-white/[0.08] bg-[#0e111b]/90 p-1.5 backdrop-blur-xl"
        >
          {DASHBOARD_TABS.map((tab) => {
            const Icon = tab.icon
            const active = activeTab === tab.id
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex flex-1 items-center justify-center gap-2 whitespace-nowrap rounded-xl px-4 py-2.5 text-xs font-medium transition sm:flex-initial sm:text-sm ${
                  active
                    ? 'bg-gradient-to-r from-purple-500 to-violet-600 text-white shadow-md shadow-purple-700/30'
                    : 'text-zinc-400 hover:bg-white/[0.05] hover:text-white'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{tab.label}</span>
              </button>
            )
          })}
        </div>

        {/* Tab 1: AI Movie Chat */}
        <div className={activeTab === 'chat' ? 'block' : 'hidden'}>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="lg:col-span-8">
              <AIChat ref={chatRef} />
            </div>

            <aside className="flex flex-col gap-5 lg:col-span-4">
              <div className="rounded-3xl border border-white/[0.08] bg-[#0e111b]/90 p-5 shadow-xl shadow-black/40 backdrop-blur-xl">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.18em] text-purple-300">
                  <MessageSquareText className="h-4 w-4 text-purple-400" />
                  Suggested Questions
                </div>
                <p className="mt-1.5 text-xs text-zinc-400">
                  Click any prompt below to ask CineHub AI right away.
                </p>

                <div className="mt-4 flex flex-col gap-2">
                  {SUGGESTED_QUESTIONS.map((question) => (
                    <button
                      key={question}
                      type="button"
                      onClick={() => handleSuggestedClick(question)}
                      className="group rounded-2xl border border-white/[0.07] bg-[#141724] px-3.5 py-2.5 text-left text-xs leading-relaxed text-zinc-300 transition hover:border-purple-500/45 hover:bg-purple-500/10 hover:text-white active:scale-[0.99]"
                    >
                      <span className="inline-flex items-start gap-2">
                        <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-purple-400/80 transition group-hover:text-purple-300" />
                        <span>{question}</span>
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="rounded-3xl border border-white/[0.08] bg-[#0e111b]/90 p-5 shadow-xl shadow-black/40 backdrop-blur-xl">
                <h2 className="font-display text-sm font-semibold text-white">
                  Powered by Your CineHub Stack
                </h2>
                <div className="mt-4 space-y-3">
                  {FEATURES.map((feature) => {
                    const Icon = feature.icon
                    return (
                      <div
                        key={feature.title}
                        className="flex items-start gap-3 rounded-2xl border border-white/[0.06] bg-[#141724]/80 p-3"
                      >
                        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-purple-500/25 bg-purple-500/10 text-purple-300">
                          <Icon className="h-4 w-4" />
                        </span>
                        <div>
                          <h3 className="text-xs font-semibold text-white">
                            {feature.title}
                          </h3>
                          <p className="mt-0.5 text-[11px] leading-relaxed text-zinc-400">
                            {feature.description}
                          </p>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            </aside>
          </div>
        </div>

        {/* Tab 2: Personalized For You (Phase 3.6) */}
        <div className={activeTab === 'personalized' ? 'block' : 'hidden'}>
          <PersonalizedRecommendations />
        </div>

        {/* Tab 3: Smart Preference Recommendations (Phase 3.3) */}
        <div className={activeTab === 'smart' ? 'block' : 'hidden'}>
          <MovieRecommendations />
        </div>

        {/* Tab 4: Mood-Based Recommendations (Phase 3.4) */}
        <div className={activeTab === 'mood' ? 'block' : 'hidden'}>
          <MoodRecommendations />
        </div>

        {/* Tab 5: Natural-Language Search (Phase 3.5) */}
        <div className={activeTab === 'search' ? 'block' : 'hidden'}>
          <NaturalMovieSearch />
        </div>
      </section>
    </div>
  )
}

export default AIAssistantPage
