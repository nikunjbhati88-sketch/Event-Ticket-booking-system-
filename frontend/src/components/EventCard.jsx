export default function EventCard({ event, onBook }) {
  const date = new Date(event.event_date);
  return (
    <article className="overflow-hidden rounded-3xl border-2 border-green-100 bg-white shadow-soft transition hover:-translate-y-1 hover:border-green-300">
      <div className="flex h-40 items-center justify-center bg-gradient-to-br from-[#0b3d20] via-[#16833a] to-[#84cc16]">
        <span className="text-7xl text-white/90" aria-hidden="true">✦</span>
      </div>
      <div className="p-5">
        <p className="text-xs font-bold uppercase tracking-widest text-leaf">{event.category}</p>
        <h3 className="mt-2 text-xl font-extrabold text-slate-900">{event.name}</h3>
        <p className="mt-2 text-sm text-slate-500">{event.venue}</p>
        <p className="mt-1 text-sm text-slate-500">{date.toLocaleString()}</p>
        <div className="mt-5 flex items-center justify-between border-t border-green-50 pt-4">
          <div><p className="text-xs text-slate-500">Ticket price</p><p className="text-xl font-extrabold text-forest">₹{Number(event.ticket_price).toFixed(2)}</p></div>
          <button
            type="button"
            disabled={event.available_seats < 1}
            onClick={() => onBook(event)}
            className="rounded-xl bg-mint px-3 py-2 text-sm font-bold text-forest disabled:cursor-not-allowed disabled:opacity-50"
          >
            {event.available_seats > 0 ? 'Book ticket' : 'Sold out'}
          </button>
        </div>
      </div>
    </article>
  );
}
