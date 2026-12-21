// frontend/src/pages/trips/TripsPage.tsx

import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CalendarDays, MapPin, Plus, Wallet, X } from "lucide-react";
import { createTrip, getTrips } from "../../api/trips";
import { EmptyState, ErrorState, LoadingState } from "../../components/common/PageState";
import type { Trip, TripCreate } from "../../types";

const initialForm: TripCreate = {
  title: "",
  destination: "",
  start_date: "",
  end_date: "",
  budget_usd: null,
  travelers: 1,
  notes: "",
};

export default function TripsPage() {
  const navigate = useNavigate();
  const [trips, setTrips] = useState<Trip[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<TripCreate>(initialForm);
  const [saving, setSaving] = useState(false);

  async function loadTrips() {
    setLoading(true);
    try {
      setTrips(await getTrips());
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load trips.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadTrips();
  }, []);

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");

    try {
      const trip = await createTrip({
        ...form,
        start_date: form.start_date || null,
        end_date: form.end_date || null,
        budget_usd: form.budget_usd || null,
      });
      navigate(`/trips/${trip.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create trip.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="page-stack">
      <section className="page-title-row">
        <div>
          <span className="eyebrow">YOUR TRAVEL COLLECTION</span>
          <h1>My trips</h1>
          <p className="muted">Every journey starts with a destination.</p>
        </div>
        <button className="primary-button" onClick={() => setShowForm(true)}>
          <Plus size={17} /> Create a trip
        </button>
      </section>

      {error && <ErrorState message={error} />}

      {showForm && (
        <div className="modal-backdrop" onMouseDown={(e) => {
          if (e.target === e.currentTarget) setShowForm(false);
        }}>
          <form className="modal-card" onSubmit={handleCreate}>
            <div className="modal-heading">
              <div><span className="eyebrow">NEW ADVENTURE</span><h2>Create a trip</h2></div>
              <button type="button" className="icon-button" onClick={() => setShowForm(false)}><X /></button>
            </div>

            <label>Trip name</label>
            <input required minLength={2} maxLength={160} value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g. Our island escape" />

            <label>Destination</label>
            <input required minLength={2} maxLength={160} value={form.destination}
              onChange={(e) => setForm({ ...form, destination: e.target.value })}
              placeholder="e.g. Sri Lanka, Kandy, Ella..." />

            <div className="form-grid">
              <div><label>Start date</label><input type="date" value={form.start_date ?? ""}
                onChange={(e) => setForm({ ...form, start_date: e.target.value })} /></div>
              <div><label>End date</label><input type="date" min={form.start_date || undefined}
                value={form.end_date ?? ""}
                onChange={(e) => setForm({ ...form, end_date: e.target.value })} /></div>
            </div>

            <div className="form-grid">
              <div><label>Budget (USD)</label><input type="number" min="1" step="0.01"
                value={form.budget_usd ?? ""}
                onChange={(e) => setForm({ ...form, budget_usd: e.target.value ? Number(e.target.value) : null })}
                placeholder="e.g. 1200" /></div>
              <div><label>Travellers</label><input type="number" min="1" max="50"
                value={form.travelers}
                onChange={(e) => setForm({ ...form, travelers: Number(e.target.value) })}
                required /></div>
            </div>

            <label>Notes (optional)</label>
            <textarea rows={3} maxLength={5000} value={form.notes ?? ""}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="Anything you'd like to remember about this trip..." />

            <div className="modal-actions">
              <button type="button" className="secondary-button" onClick={() => setShowForm(false)}>Cancel</button>
              <button className="primary-button" disabled={saving}>{saving ? "Creating..." : "Create trip"}</button>
            </div>
          </form>
        </div>
      )}

      {loading ? <LoadingState message="Loading your journeys..." /> :
        trips.length === 0 ? (
          <EmptyState title="No trips yet" description="Create a trip to start exploring and planning your Sri Lankan adventure." />
        ) : (
          <div className="trip-grid trip-grid-large">
            {trips.map((trip) => (
              <Link to={`/trips/${trip.id}`} className="trip-card" key={trip.id}>
                <div className="trip-card-art">
                  <span className="trip-art-icon">🌴</span>
                  <span className={`status-pill ${trip.status}`}>{trip.status}</span>
                </div>
                <div className="trip-card-content">
                  <span className="trip-destination"><MapPin size={14} /> {trip.destination}</span>
                  <h3>{trip.title}</h3>
                  <div className="trip-card-meta">
                    <span><CalendarDays size={14} /> {trip.start_date ?? "Dates not set"}</span>
                    <span><Wallet size={14} /> {trip.budget_usd ? `$${trip.budget_usd}` : "No budget"}</span>
                  </div>
                  <span className="trip-travellers">{trip.travelers} traveller{trip.travelers === 1 ? "" : "s"}</span>
                </div>
              </Link>
            ))}
          </div>
        )}
    </div>
  );
}