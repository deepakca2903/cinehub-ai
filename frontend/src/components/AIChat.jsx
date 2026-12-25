import { forwardRef, useCallback, useEffect, useImperativeHandle, useRef, useState } from 'react'
import {
  AlertCircle,
  Bot,
  Cpu,
  RotateCcw,
  Send,
  Sparkles,
  Trash2,
  User,
} from 'lucide-react'
import { extractErrorMessage, sendAIChatMessage } from '../services/api'

const MAX_MESSAGE_LENGTH = 1000
const MIN_MESSAGE_LENGTH = 2

const WELCOME_MESSAGE = {
  id: 'welcome',
  role: 'assistant',
  content:
    "Hi! I'm CineHub AI, your cinema assistant powered by Groq. Ask me anything about movies — plot explanations, endings, filmmaking techniques, directors, cast trivia, genres, or awards history.",
  model: null,
  usage: null,
  timestamp: new Date().toISOString(),
  isWelcome: true,
}

function formatTime(isoString) {
  if (!isoString) return ''
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

function MessageBubble({ message }) {
  const isUser = message.role === 'user'

  return (
    <div
      className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}
    >
      {/* Avatar */}
      <div
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border ${
          isUser
            ? 'border-purple-400/40 bg-gradient-to-br from-purple-500 to-violet-700 text-white shadow-md shadow-purple-900/40'
            : 'border-purple-500/30 bg-[#151828] text-purple-300 shadow-md shadow-black/40'
        }`}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      {/* Bubble */}
      <div
        className={`flex max-w-[85%] flex-col gap-1.5 sm:max-w-[78%] ${
          isUser ? 'items-end' : 'items-start'
        }`}
      >
        <div
          className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap break-words ${
            isUser
              ? 'rounded-tr-sm bg-gradient-to-br from-purple-600 to-violet-700 text-white shadow-lg shadow-purple-950/50'
              : 'rounded-tl-sm border border-white/[0.08] bg-[#141724] text-zinc-100 shadow-lg shadow-black/30'
          }`}
        >
          {message.content}
        </div>

        {/* Metadata row */}
        <div className="flex flex-wrap items-center gap-2 px-1 text-[11px] text-zinc-500">
          <span>{isUser ? 'You' : 'CineHub AI'}</span>
          {message.timestamp && <span>· {formatTime(message.timestamp)}</span>}
          {!isUser && message.model && (
            <span className="inline-flex items-center gap-1 rounded-md border border-purple-500/25 bg-purple-500/10 px-1.5 py-0.5 text-[10px] text-purple-300">
              <Cpu className="h-2.5 w-2.5" />
              {message.model}
            </span>
          )}
          {!isUser && message.usage?.total_tokens != null && (
            <span className="rounded-md bg-white/[0.04] px-1.5 py-0.5 text-[10px] text-zinc-400">
              {message.usage.total_tokens} tokens
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

const AIChat = forwardRef(function AIChat(_props, ref) {
  const [messages, setMessages] = useState([WELCOME_MESSAGE])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [errorInfo, setErrorInfo] = useState(null) // { message, status, lastPrompt }

  const scrollContainerRef = useRef(null)
  const textareaRef = useRef(null)

  const scrollToBottom = useCallback(() => {
    const container = scrollContainerRef.current
    if (container) {
      container.scrollTo({
        top: container.scrollHeight,
        behavior: 'smooth',
      })
    }
  }, [])

  useEffect(() => {
    scrollToBottom()
  }, [messages, isLoading, errorInfo, scrollToBottom])

  const submitMessage = useCallback(
    async (rawText) => {
      if (isLoading) return

      const trimmed = rawText.trim()
      if (!trimmed) {
        setErrorInfo({
          message: 'Please enter a movie-related question before sending.',
          status: null,
          lastPrompt: null,
        })
        return
      }
      if (trimmed.length < MIN_MESSAGE_LENGTH) {
        setErrorInfo({
          message: `Please enter at least ${MIN_MESSAGE_LENGTH} characters.`,
          status: null,
          lastPrompt: null,
        })
        return
      }
      if (trimmed.length > MAX_MESSAGE_LENGTH) {
        setErrorInfo({
          message: `Message must be ${MAX_MESSAGE_LENGTH} characters or fewer.`,
          status: null,
          lastPrompt: null,
        })
        return
      }

      const userMessage = {
        id: `user-${Date.now()}`,
        role: 'user',
        content: trimmed,
        timestamp: new Date().toISOString(),
      }

      setErrorInfo(null)
      setInput('')
      setMessages((prev) => [...prev, userMessage])
      setIsLoading(true)

      try {
        // Calls POST /api/ai/chat via shared Axios client
        const data = await sendAIChatMessage({ message: trimmed })

        const aiReply = typeof data?.reply === 'string' ? data.reply.trim() : ''
        if (!aiReply) {
          throw new Error('Empty response received from the AI backend.')
        }

        const assistantMessage = {
          id: `assistant-${Date.now()}`,
          role: 'assistant',
          content: aiReply,
          model: data.model || null,
          usage: data.usage || null,
          timestamp: new Date().toISOString(),
        }
        setMessages((prev) => [...prev, assistantMessage])
      } catch (err) {
        const status = err?.response?.status ?? null
        const friendly = extractErrorMessage(
          err,
          'Unable to get a response from the AI assistant. Please try again.'
        )
        setErrorInfo({
          message: friendly,
          status,
          lastPrompt: trimmed,
        })
      } finally {
        setIsLoading(false)
        textareaRef.current?.focus()
      }
    },
    [isLoading]
  )

  // Expose sendPrompt(text) cleanly for suggested question buttons without effect-driven state updates
  useImperativeHandle(
    ref,
    () => ({
      sendPrompt: (text) => {
        submitMessage(text)
      },
    }),
    [submitMessage]
  )

  const handleFormSubmit = (event) => {
    event.preventDefault()
    submitMessage(input)
  }

  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submitMessage(input)
    }
  }

  const handleClearChat = () => {
    if (isLoading) return
    setMessages([
      {
        ...WELCOME_MESSAGE,
        id: `welcome-${Date.now()}`,
        timestamp: new Date().toISOString(),
      },
    ])
    setErrorInfo(null)
    setInput('')
    textareaRef.current?.focus()
  }

  const handleRetry = () => {
    if (errorInfo?.lastPrompt && !isLoading) {
      submitMessage(errorInfo.lastPrompt)
    }
  }

  const trimmedLength = input.trim().length
  const canClear = messages.length > 1 || Boolean(errorInfo)
  const isOverLimit = input.length > MAX_MESSAGE_LENGTH

  return (
    <div className="flex h-[620px] flex-col overflow-hidden rounded-3xl border border-purple-500/20 bg-[#0d1019]/95 shadow-2xl shadow-purple-950/25 backdrop-blur-xl sm:h-[660px]">
      {/* Chat header */}
      <div className="flex items-center justify-between gap-3 border-b border-white/[0.07] bg-[#111422]/90 px-4 py-3.5 sm:px-6">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-purple-500 to-fuchsia-600 p-[1px] shadow-md shadow-purple-700/30">
            <span className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#0e101c]">
              <Sparkles className="h-4 w-4 text-purple-300" />
            </span>
          </span>
          <div>
            <h2 className="font-display text-sm font-semibold text-white sm:text-base">
              CineHub AI Chat
            </h2>
            <p className="flex items-center gap-1.5 text-[11px] text-zinc-400">
              <span className="inline-block h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Connected to Groq AI Backend
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleClearChat}
          disabled={!canClear || isLoading}
          className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs font-medium text-zinc-300 transition hover:border-purple-400/40 hover:bg-purple-500/10 hover:text-purple-200 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <Trash2 className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Clear Chat</span>
        </button>
      </div>

      {/* Scrollable messages viewport */}
      <div
        ref={scrollContainerRef}
        className="flex-1 space-y-5 overflow-y-auto px-4 py-5 sm:px-6"
        aria-live="polite"
      >
        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}

        {/* Typing / loading indicator */}
        {isLoading && (
          <div className="flex items-start gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-purple-500/30 bg-[#151828] text-purple-300">
              <Bot className="h-4 w-4" />
            </div>
            <div className="rounded-2xl rounded-tl-sm border border-purple-500/20 bg-[#141724] px-4 py-3 text-sm text-purple-200">
              <div className="flex items-center gap-2.5">
                <span className="flex items-center gap-1" aria-hidden="true">
                  <span className="h-2 w-2 animate-bounce rounded-full bg-purple-400 [animation-delay:-0.25s]" />
                  <span className="h-2 w-2 animate-bounce rounded-full bg-purple-400 [animation-delay:-0.12s]" />
                  <span className="h-2 w-2 animate-bounce rounded-full bg-purple-400" />
                </span>
                <span className="text-xs text-zinc-300">
                  CineHub AI is thinking…
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Inline error feedback */}
        {errorInfo && (
          <div
            role="alert"
            className="flex flex-col gap-2 rounded-2xl border border-rose-500/35 bg-rose-500/10 p-3.5 text-sm text-rose-200 sm:flex-row sm:items-center sm:justify-between"
          >
            <div className="flex items-start gap-2.5">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <div>
                <p className="leading-snug">{errorInfo.message}</p>
                {errorInfo.status && (
                  <p className="mt-0.5 text-[11px] text-rose-300/80">
                    HTTP {errorInfo.status}
                  </p>
                )}
              </div>
            </div>

            {errorInfo.lastPrompt && (
              <button
                type="button"
                onClick={handleRetry}
                disabled={isLoading}
                className="inline-flex w-fit shrink-0 items-center gap-1.5 rounded-full border border-rose-400/40 bg-rose-500/15 px-3 py-1.5 text-xs font-medium text-rose-100 transition hover:bg-rose-500/25 disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Retry
              </button>
            )}
          </div>
        )}
      </div>

      {/* Input composer */}
      <form
        onSubmit={handleFormSubmit}
        className="border-t border-white/[0.07] bg-[#101320]/95 p-3.5 sm:p-4"
      >
        <div className="flex items-end gap-2.5 rounded-2xl border border-white/10 bg-[#080a11] p-2 transition focus-within:border-purple-500/60 focus-within:ring-2 focus-within:ring-purple-500/20">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(event) => {
              setInput(event.target.value)
              if (errorInfo && !errorInfo.status) {
                setErrorInfo(null)
              }
            }}
            onKeyDown={handleKeyDown}
            disabled={isLoading}
            placeholder="Ask about a movie plot, ending, director, genre, or film history…"
            aria-label="Message CineHub AI"
            className="max-h-32 min-h-[42px] flex-1 resize-none bg-transparent px-2.5 py-2 text-sm text-white placeholder-zinc-500 focus:outline-none disabled:opacity-60"
          />

          <button
            type="submit"
            disabled={isLoading || trimmedLength === 0 || isOverLimit}
            aria-label="Send message"
            className="inline-flex h-10 shrink-0 items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-purple-500 to-violet-600 px-4 text-sm font-semibold text-white shadow-lg shadow-purple-700/30 transition hover:brightness-110 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </div>

        <div className="mt-1 flex items-center justify-between px-1 text-[11px] text-zinc-500">
          <span>
            Press <kbd className="rounded border border-white/10 bg-white/[0.05] px-1.5 py-0.5 text-[10px] text-zinc-300">Enter</kbd> to send ·{' '}
            <kbd className="rounded border border-white/10 bg-white/[0.05] px-1.5 py-0.5 text-[10px] text-zinc-300">Shift + Enter</kbd> for new line
          </span>
          <span className={isOverLimit ? 'font-medium text-rose-400' : ''}>
            {input.length}/{MAX_MESSAGE_LENGTH}
          </span>
        </div>
      </form>
    </div>
  )
})

export default AIChat
