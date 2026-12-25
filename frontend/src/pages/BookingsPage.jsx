import { useCallback, useEffect, useMemo, useState } from 'react'
import { CalendarDays, CheckCircle2, Clapperboard, LoaderCircle, MapPin, Ticket } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { createTicketBooking, extractErrorMessage, fetchMyBookings, fetchShowtimeSeats, fetchShowtimes, fetchTheaters } from '../services/api'

const money = (value, currency = 'USD') => new Intl.NumberFormat(undefined, { style: 'currency', currency }).format(Number(value))
const dateTime = (value) => new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })

function BookingsPage() {
  const { isAuthenticated } = useAuth()
  const [theaters, setTheaters] = useState([])
  const [showtimes, setShowtimes] = useState([])
  const [bookings, setBookings] = useState([])
  const [selectedTheater, setSelectedTheater] = useState('')
  const [selectedShowtime, setSelectedShowtime] = useState(null)
  const [seats, setSeats] = useState([])
  const [selectedSeats, setSelectedSeats] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [confirmation, setConfirmation] = useState(null)

  const load = useCallback(async () => {
    setBusy(true); setError('')
    try {
      const [venueRows, showRows] = await Promise.all([fetchTheaters(), fetchShowtimes()])
      setTheaters(venueRows); setShowtimes(showRows)
      if (isAuthenticated) setBookings(await fetchMyBookings())
    } catch (err) { setError(extractErrorMessage(err, 'Could not load booking information.')) }
    finally { setBusy(false) }
  }, [isAuthenticated])

  useEffect(() => {
    let cancelled = false
    queueMicrotask(() => { if (!cancelled) void load() })
    return () => { cancelled = true }
  }, [load])

  const visibleShowtimes = useMemo(() => showtimes.filter((item) => !selectedTheater || String(item.theater_id) === selectedTheater), [showtimes, selectedTheater])

  async function chooseShowtime(item) {
    setError(''); setConfirmation(null); setSelectedShowtime(item); setSelectedSeats([]); setSeats([]); setBusy(true)
    try { setSeats(await fetchShowtimeSeats(item.id)) }
    catch (err) { setError(extractErrorMessage(err, 'Could not load this seat map.')) }
    finally { setBusy(false) }
  }

  function toggleSeat(seat) {
    if (seat.booked) return
    setSelectedSeats((current) => current.includes(seat.id) ? current.filter((id) => id !== seat.id) : current.length < 10 ? [...current, seat.id] : current)
  }

  async function bookSeats() {
    setError(''); setBusy(true)
    try {
      const result = await createTicketBooking({ showtimeId: selectedShowtime.id, seatIds: selectedSeats })
      setConfirmation(result); setSelectedSeats([]); setSeats(await fetchShowtimeSeats(selectedShowtime.id)); setBookings(await fetchMyBookings())
    } catch (err) {
      setError(err?.response?.status === 409 ? 'A selected seat was just taken. The seat map has been refreshed; please choose again.' : extractErrorMessage(err, 'Booking failed.'))
      if (err?.response?.status === 409) setSeats(await fetchShowtimeSeats(selectedShowtime.id))
    } finally { setBusy(false) }
  }

  return <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div><p className="text-xs font-semibold uppercase tracking-[.22em] text-amber-400">CineHub tickets</p><h1 className="mt-2 font-display text-3xl font-bold text-white sm:text-4xl">Book your movie night</h1><p className="mt-2 text-sm text-zinc-400">Choose a real listed showtime, then reserve up to 10 seats.</p></div>
      {theaters.length > 0 && <label className="text-xs text-zinc-400">Filter by theater<select value={selectedTheater} onChange={(event) => { setSelectedTheater(event.target.value); setSelectedShowtime(null); setSeats([]) }} className="mt-2 block min-w-52 rounded-xl border border-white/10 bg-[#11131c] px-3 py-2.5 text-sm text-white"><option value="">All theaters</option>{theaters.map((t) => <option key={t.id} value={t.id}>{t.name} · {t.city}</option>)}</select></label>}
    </div>
    {error && <div role="alert" className="mb-5 rounded-xl border border-rose-400/25 bg-rose-400/10 p-4 text-sm text-rose-200">{error}</div>}
    {confirmation && <div className="mb-6 flex gap-3 rounded-2xl border border-emerald-400/25 bg-emerald-400/10 p-5 text-emerald-100"><CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0"/><div><p className="font-semibold">Booking confirmed · {confirmation.reference}</p><p className="mt-1 text-sm text-emerald-100/75">{confirmation.movie_title} · seats {confirmation.seat_labels.join(', ')} · {money(confirmation.total_amount, confirmation.currency)}</p></div></div>}
    {busy && !selectedShowtime && <p className="py-8 text-sm text-zinc-400"><LoaderCircle className="mr-2 inline h-4 w-4 animate-spin"/>Loading showtimes…</p>}
    {!busy && visibleShowtimes.length === 0 && <div className="rounded-2xl border border-white/10 bg-[#0e111a] p-8 text-center"><Clapperboard className="mx-auto h-9 w-9 text-amber-400"/><h2 className="mt-4 text-lg font-semibold text-white">No showtimes listed yet</h2><p className="mx-auto mt-2 max-w-xl text-sm leading-6 text-zinc-400">The booking system is ready, but your database has no theater/showtime inventory. Add your own theater, screen, seat, and showtime records before users can book. The app won’t display invented listings as real.</p></div>}
    {visibleShowtimes.length > 0 && <div className="grid gap-3 lg:grid-cols-2">{visibleShowtimes.map((item) => <button key={item.id} onClick={() => chooseShowtime(item)} className={`rounded-2xl border p-4 text-left transition ${selectedShowtime?.id === item.id ? 'border-amber-300/50 bg-amber-300/[.07]' : 'border-white/[.08] bg-[#0e111a] hover:border-white/20'}`}><div className="flex gap-4">{item.poster_url ? <img src={item.poster_url} alt="" className="h-24 w-16 rounded-lg object-cover"/> : <div className="flex h-24 w-16 items-center justify-center rounded-lg bg-white/5"><Clapperboard className="h-6 w-6 text-zinc-500"/></div>}<div className="min-w-0 flex-1"><h2 className="font-semibold text-white">{item.movie_title}</h2><p className="mt-2 flex items-center gap-1.5 text-sm text-zinc-400"><MapPin className="h-3.5 w-3.5"/>{item.theater_name} · {item.city} · {item.screen_name}</p><p className="mt-1 flex items-center gap-1.5 text-sm text-zinc-400"><CalendarDays className="h-3.5 w-3.5"/>{dateTime(item.starts_at)}</p><p className="mt-2 text-sm font-semibold text-amber-300">{money(item.price, item.currency)} per seat</p></div></div></button>)}</div>}
    {selectedShowtime && <section className="mt-8 rounded-2xl border border-white/[.08] bg-[#0e111a] p-5 sm:p-7"><div className="flex flex-wrap items-center justify-between gap-3"><div><p className="text-xs uppercase tracking-widest text-zinc-500">Seat selection</p><h2 className="mt-1 text-xl font-semibold text-white">{selectedShowtime.movie_title}</h2></div><p className="text-sm text-zinc-400">Select up to 10 seats</p></div><div className="mx-auto mt-7 h-1 max-w-xl rounded-full bg-gradient-to-r from-transparent via-amber-200/60 to-transparent"/><p className="mt-2 text-center text-[10px] uppercase tracking-[.25em] text-zinc-500">Screen</p>
      <div className="mx-auto mt-7 max-w-2xl space-y-2">{Object.entries(seats.reduce((rows, seat) => { (rows[seat.row] ||= []).push(seat); return rows }, {})).map(([row, rowSeats]) => <div className="flex items-center justify-center gap-2" key={row}><span className="w-5 text-xs text-zinc-600">{row}</span>{rowSeats.map((seat) => <button key={seat.id} aria-label={`Seat ${seat.row}${seat.number}${seat.booked ? ', booked' : ''}`} disabled={seat.booked} onClick={() => toggleSeat(seat)} className={`h-9 w-9 rounded-t-xl border text-xs transition ${seat.booked ? 'cursor-not-allowed border-zinc-800 bg-zinc-800/70 text-zinc-600' : selectedSeats.includes(seat.id) ? 'border-amber-200 bg-amber-300 text-zinc-950' : 'border-white/10 bg-white/[.04] text-zinc-300 hover:border-amber-300/50'}`}>{seat.number}</button>)}</div>)}</div>
      {seats.length === 0 && !busy && <p className="py-5 text-center text-sm text-zinc-500">No seats are configured for this screen.</p>}
      <div className="mt-7 flex flex-wrap items-center justify-between gap-4 border-t border-white/[.08] pt-5"><p className="text-sm text-zinc-400">{selectedSeats.length} selected · <strong className="text-white">{money(Number(selectedShowtime.price) * selectedSeats.length, selectedShowtime.currency)}</strong></p>{isAuthenticated ? <button disabled={!selectedSeats.length || busy} onClick={bookSeats} className="rounded-xl bg-amber-300 px-5 py-3 text-sm font-semibold text-zinc-950 disabled:cursor-not-allowed disabled:opacity-40">{busy ? 'Booking…' : 'Confirm booking'}</button> : <Link to="/login" className="rounded-xl bg-amber-300 px-5 py-3 text-sm font-semibold text-zinc-950">Log in to book</Link>}</div>
    </section>}
    <section className="mt-12"><h2 className="flex items-center gap-2 text-xl font-semibold text-white"><Ticket className="h-5 w-5 text-amber-300"/>My bookings</h2>{!isAuthenticated ? <p className="mt-2 text-sm text-zinc-500">Log in to see your booking history.</p> : bookings.length === 0 ? <p className="mt-3 text-sm text-zinc-500">Your confirmed bookings will appear here.</p> : <div className="mt-4 grid gap-3 md:grid-cols-2">{bookings.map((b) => <article key={b.id} className="rounded-xl border border-white/[.08] bg-[#0e111a] p-4"><div className="flex justify-between gap-3"><h3 className="font-semibold text-white">{b.movie_title}</h3><span className="text-xs text-emerald-300">{b.status}</span></div><p className="mt-2 text-sm text-zinc-400">{b.theater_name} · {b.screen_name}</p><p className="mt-1 text-sm text-zinc-400">{dateTime(b.starts_at)} · {b.seat_labels.join(', ')}</p><p className="mt-3 text-xs text-zinc-500">{b.reference} · {money(b.total_amount, b.currency)}</p></article>)}</div>}</section>
  </section>
}

export default BookingsPage
