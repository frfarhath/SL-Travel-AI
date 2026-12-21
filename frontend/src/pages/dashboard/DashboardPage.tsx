// frontend/src/pages/dashboard/DashboardPage.tsx

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CalendarDays, MapPin, Plus, Wallet } from "lucide-react";
import { getTrips } from "../../api/trips";
import { useAuth } from "../../context/AuthContext";
import { EmptyState, ErrorState, LoadingState } from "../../components/common/PageState";
import type { Trip } from "../../types";

export default function DashboardPage() {
  const { user } = useAuth();
  const [trips, setTrips] = useState<Trip[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getTrips()
      .then(setTrips)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const upcoming = trips.filter((trip) => trip.status !== "cancelled");
  const totalBudget = trips.reduce((sum, trip) => sum + (trip.budget_usd ?? 0), 0);

  return (
    <div className="page-stack">
      <section className="welcome-banner">
        <div className="welcome-copy">
          <span className="eyebrow light">AYUBOWAN · WELCOME</span>
          <h1>Your next adventure<br />starts with a plan.</h1>
          <p>Explore Sri Lanka, discover new experiences and bring your journey to life.</p>
          <Link to="/trips/new" className="banner-button">
            <Plus size={17} /> Plan a trip
          </Link>
        </div>
        <div className="welcome-decoration">
          <span className="sun-disc" />
          <span className="palm-symbol">🌴</span>
          <span className="welcome-decoration-label">THE ISLAND OF SERENDIPITY</span>
        </div>
      </section>

      <section className="stats-grid">
        <article className="stat-card">
          <div className="stat-icon green"><MapPin size={20} /></div>
          <span>My trips</span>
          <strong>{loading ? "—" : trips.length}</strong>
          <small>All your journeys</small>
        </article>
        <article className="stat-card">
          <div className="stat-icon blue"><CalendarDays size={20} /></div>
          <span>Active plans</span>
          <strong>{loading ? "—" : upcoming.length}</strong>
          <small>Trips in your workspace</small>
        </article>
        <article className="stat-card">
          <div className="stat-icon gold"><Wallet size={20} /></div>
          <span>Combined budgets</span>
          <strong>{loading ? "—" : `$${totalBudget.toLocaleString()}`}</strong>
          <small>Planned trip budgets</small>
        </article>
      </section>

      <section className="section-heading">
        <div>
          <span className="eyebrow">YOUR JOURNEYS</span>
          <h2>Recent trips</h2>
        </div>
        <Link to="/trips" className="text-link">View all <ArrowRight size={16} /></Link>
      </section>

      {error && <ErrorState message={error} />}
      {loading ? (
        <LoadingState message="Loading your trips..." />
      ) : trips.length === 0 ? (
        <EmptyState
          title="Your journey begins here"
          description="Create your first trip and let IslandPath help you plan an unforgettable Sri Lankan experience."
        />
      ) : (
        <div className="trip-grid">
          {trips.slice(0, 3).map((trip) => (
            <Link to={`/trips/${trip.id}`} className="trip-card" key={trip.id}>
              <div className="trip-card-art">
                <span className="trip-art-icon">🏝️</span>
                <span className={`status-pill ${trip.status}`}>{trip.status}</span>
              </div>
              <div className="trip-card-content">
                <span className="trip-destination"><MapPin size={14} /> {trip.destination}</span>
                <h3>{trip.title}</h3>
                <div className="trip-card-meta">
                  <span><CalendarDays size={14} /> {trip.start_date ?? "Dates not set"}</span>
                  <span><Wallet size={14} /> {trip.budget_usd ? `$${trip.budget_usd}` : "No budget"}</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}

      <section className="island-tip">
        <div className="tip-icon">✦</div>
        <div>
          <strong>A little inspiration</strong>
          <p>{user ? "Your travel preferences and plans are ready whenever you are." : "Discover somewhere wonderful."} From misty highlands to golden beaches, Sri Lanka has a journey for every traveller.</p>
        </div>
      </section>
    </div>
  );
}