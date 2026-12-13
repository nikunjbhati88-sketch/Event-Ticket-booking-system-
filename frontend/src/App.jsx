import { useEffect, useMemo, useState } from 'react';
import {
  bookEvent,
  cancelBooking,
  createEvent,
  getEvents,
  getMyBookings,
  login,
  register,
} from './api';
import EventCard from './components/EventCard';

const categories = ['all', 'concert', 'conference', 'sports', 'theatre'];

export default function App() {
  const [events, setEvents] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [status, setStatus] = useState('Loading events from the API...');
  const [authMode, setAuthMode] = useState('');
  const [panel, setPanel] = useState('');
  const [authError, setAuthError] = useState('');
  const [notice, setNotice] = useState('');
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('evently_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      localStorage.removeItem('evently_user');
      return null;
    }
  });

  const loadEvents = () => {
    setStatus('Loading events from the API...');
    getEvents()
      .then((data) => {
        setEvents(data);
        setStatus(data.length ? '' : 'No upcoming events yet.');
      })
      .catch(() => setStatus('Could not connect to the backend. Start MongoDB and the API server.'));
  };

  useEffect(loadEvents, []);

  const filtered = useMemo(() => events.filter((event) => {
    const term = search.toLowerCase();
    const matchesText = [event.name, event.venue, event.category]
      .some((value) => String(value || '').toLowerCase().includes(term));
    return matchesText && (category === 'all' || String(event.category || '').toLowerCase() === category);
  }), [events, search, category]);

  const handleAuth = async (event) => {
    event.preventDefault();
    setAuthError('');
    const form = new FormData(event.currentTarget);
    try {
      if (authMode === 'register') {
        await register(form.get('name'), form.get('email'), form.get('password'));
      }
      const response = await login(form.get('email'), form.get('password'));
      localStorage.setItem('evently_token', response.token);
      localStorage.setItem('evently_user', JSON.stringify(response.user));
      setUser(response.user);
      setAuthMode('');
    } catch (error) {
      setAuthError(error.message);
    }
  };

  const logout = () => {
    localStorage.removeItem('evently_token');
    localStorage.removeItem('evently_user');
    setUser(null);
    setBookings([]);
    setPanel('');
  };

  const openBookings = async () => {
    setPanel(panel === 'bookings' ? '' : 'bookings');
    try {
      setBookings(await getMyBookings());
    } catch (error) {
      setNotice(error.message);
    }
  };

  const handleBook = async (event) => {
    if (!user) {
      setAuthMode('login');
      return;
    }
    const rawTickets = window.prompt(`How many tickets? (1-${event.available_seats})`, '1');
    if (!rawTickets) return;
    const tickets = Number(rawTickets);
    if (!Number.isInteger(tickets) || tickets < 1 || tickets > event.available_seats) {
      setNotice(`Enter a whole number from 1 to ${event.available_seats}.`);
      return;
    }
    try {
      await bookEvent(event.id, tickets);
      setNotice('Booking confirmed.');
      loadEvents();
    } catch (error) {
      setNotice(error.message);
    }
  };

  const handleCancel = async (bookingId) => {
    try {
      await cancelBooking(bookingId);
      setBookings(await getMyBookings());
      setNotice('Booking cancelled and seats restored.');
      loadEvents();
    } catch (error) {
      setNotice(error.message);
    }
  };

  const handleCreateEvent = async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    try {
      await createEvent({
        event_code: form.get('event_code'),
        name: form.get('name'),
        venue: form.get('venue'),
        category: form.get('category'),
        event_date: new Date(form.get('event_date')).toISOString(),
        ticket_price: Number(form.get('ticket_price')),
        seats_available: Number(form.get('seats_available')),
        description: form.get('description'),
      });
      formElement.reset();
      setNotice('Event created.');
      loadEvents();
    } catch (error) {
      setNotice(error.message);
    }
  };

  return (
    <div className="min-h-screen bg-cream">
      <header className="border-b-2 border-green-200 bg-white/95 shadow-sm">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5 lg:px-8">
          <a href="#" className="flex items-center gap-3">
            <span className="grid h-11 w-11 place-items-center rounded-2xl bg-forest text-2xl text-white">✦</span>
            <span className="text-xl font-black text-forest">evergreen<span className="text-leaf">.</span></span>
          </a>
          <div className="flex items-center gap-3">
            {user ? (
              <>
                {user.role === 'admin' && <button onClick={() => setPanel(panel === 'admin' ? '' : 'admin')} className="text-sm font-bold text-forest">Admin</button>}
                <button onClick={openBookings} className="text-sm font-bold text-forest">My bookings</button>
                <button onClick={logout} className="rounded-lg border border-green-200 px-3 py-2 text-sm font-bold text-forest">Logout</button>
              </>
            ) : (
              <>
                <button onClick={() => setAuthMode('login')} className="text-sm font-bold text-forest">Login</button>
                <button onClick={() => setAuthMode('register')} className="rounded-lg bg-forest px-3 py-2 text-sm font-bold text-white">Register</button>
              </>
            )}
          </div>
        </nav>
      </header>

      <section className="relative overflow-hidden bg-forest text-white">
        <div className="absolute -right-20 -top-32 h-96 w-96 rounded-full bg-green-400/20 blur-3xl" />
        <div className="relative mx-auto max-w-7xl px-5 py-20 lg:px-8 lg:py-28">
          <span className="rounded-full border border-white/20 bg-white/10 px-4 py-2 text-xs font-bold uppercase tracking-[.2em] text-green-100">Make time for moments</span>
          <h1 className="mt-7 max-w-3xl text-5xl font-black leading-tight tracking-tight sm:text-6xl">Find your next <span className="text-lime-300">great experience.</span></h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-green-100">Discover concerts, sports, theatre and ideas worth sharing.</p>
          <a href="#events" className="mt-8 inline-flex rounded-xl bg-lime-300 px-6 py-3.5 font-extrabold text-forest">Explore events →</a>
        </div>
      </section>

      <main id="events" className="mx-auto max-w-7xl px-5 py-16 lg:px-8">
        {notice && <p className="mb-6 rounded-xl border border-green-200 bg-white p-4 text-center text-forest">{notice}</p>}

        {authMode && (
          <form onSubmit={handleAuth} className="mb-8 grid gap-3 rounded-2xl border border-green-100 bg-white p-5 md:grid-cols-5">
            {authMode === 'register' && <input name="name" required minLength="2" placeholder="Full name" className="rounded-lg border px-3 py-2" />}
            <input name="email" type="email" required placeholder="Email" className="rounded-lg border px-3 py-2" />
            <input name="password" type="password" required minLength="8" placeholder="Password" className="rounded-lg border px-3 py-2" />
            <button className="rounded-lg bg-forest px-4 py-2 font-bold text-white">{authMode === 'register' ? 'Create account' : 'Login'}</button>
            <button type="button" onClick={() => setAuthMode('')} className="rounded-lg border px-4 py-2">Close</button>
            {authError && <p className="text-red-600 md:col-span-5">{authError}</p>}
          </form>
        )}

        {panel === 'bookings' && (
          <section className="mb-8 rounded-2xl border border-green-100 bg-white p-5">
            <h2 className="text-xl font-black text-forest">My bookings</h2>
            {bookings.length === 0 ? <p className="mt-3 text-slate-500">No bookings yet.</p> : (
              <div className="mt-4 grid gap-3">
                {bookings.map((booking) => (
                  <div key={booking.id} className="flex items-center justify-between rounded-xl border p-4">
                    <div><strong>{booking.event_name}</strong><p className="text-sm text-slate-500">{booking.tickets} ticket(s) • ₹{booking.total_price} • {booking.status}</p></div>
                    {booking.status === 'CONFIRMED' && <button onClick={() => handleCancel(booking.id)} className="rounded-lg border border-red-200 px-3 py-2 text-sm text-red-700">Cancel</button>}
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {panel === 'admin' && user?.role === 'admin' && (
          <form onSubmit={handleCreateEvent} className="mb-8 grid gap-3 rounded-2xl border border-green-100 bg-white p-5 sm:grid-cols-2 lg:grid-cols-4">
            <h2 className="text-xl font-black text-forest lg:col-span-4">Create event</h2>
            <input name="event_code" required placeholder="Event code" className="rounded-lg border px-3 py-2" />
            <input name="name" required placeholder="Event name" className="rounded-lg border px-3 py-2" />
            <input name="venue" required placeholder="Venue" className="rounded-lg border px-3 py-2" />
            <input name="category" required placeholder="Category" className="rounded-lg border px-3 py-2" />
            <input name="event_date" type="datetime-local" required className="rounded-lg border px-3 py-2" />
            <input name="ticket_price" type="number" min="0" step="0.01" required placeholder="Ticket price" className="rounded-lg border px-3 py-2" />
            <input name="seats_available" type="number" min="0" required placeholder="Seats" className="rounded-lg border px-3 py-2" />
            <input name="description" placeholder="Description" className="rounded-lg border px-3 py-2" />
            <button className="rounded-lg bg-forest px-4 py-2 font-bold text-white lg:col-span-4">Create event</button>
          </form>
        )}

        <div className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
          <div><p className="text-sm font-extrabold uppercase tracking-[.2em] text-leaf">Handpicked for you</p><h2 className="mt-2 text-3xl font-black text-slate-900 sm:text-4xl">Upcoming events</h2></div>
          <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search events or venues..." className="w-full rounded-xl border border-green-200 bg-white px-4 py-3 outline-none md:max-w-sm" />
        </div>
        <div className="mt-8 flex flex-wrap gap-2">
          {categories.map((item) => <button key={item} onClick={() => setCategory(item)} className={`rounded-full px-4 py-2 text-sm font-bold capitalize ${category === item ? 'bg-forest text-white' : 'border border-green-100 bg-white text-slate-600'}`}>{item === 'all' ? 'All events' : item}</button>)}
        </div>
        {status && <p className="mt-8 rounded-2xl border border-green-100 bg-white p-6 text-center text-slate-600">{status}</p>}
        <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((event) => <EventCard key={event.id} event={event} onBook={handleBook} />)}
        </div>
        {!status && filtered.length === 0 && <p className="mt-8 text-center text-slate-500">No matching events found.</p>}
      </main>
      <footer className="bg-[#103f25] px-5 py-8 text-center text-sm text-green-100"><strong>evergreen.</strong><p className="mt-2 text-green-200/70">Discover moments. Make memories.</p></footer>
    </div>
  );
}
