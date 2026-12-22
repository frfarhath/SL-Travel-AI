// frontend/src/pages/trips/TripDetailsPage.tsx

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft, CalendarDays, MapPin, Sparkles, Wallet, Users,
  Clock, CheckCircle2, AlertTriangle, RefreshCw,
} from "lucide-react";
import { getTrip, deleteTrip } from "../../api/trips";
import { generateTravelPlan, getTravelPlans } from "../../api/planning";
import { EmptyState, ErrorState, LoadingState } from "../../components/common/PageState";
import TravelMap, { type MapPlace } from "../../components/maps/TravelMap";
import type { PlanRequest, TravelPlan, Trip } from "../../types";

const defaultRequest: PlanRequest = {
  interests: [],
  pace: "moderate",
  dietary_requirements: [],
};

const interestOptions = [
  "Nature & wildlife", "Beaches", "Culture & history", "Adventure",
  "Food & local experiences", "Photography", "Temples", "Hiking",
];

function extractActivities(plan: TravelPlan | null): any[] {
  const itinerary = plan?.itinerary ?? plan?.final_plan?.itinerary;
  if (!itinerary || !Array.isArray(itinerary.days)) return [];

  return itinerary.days.flatMap((day: any) =>
    (day.activities ?? []).map((activity: any) => ({
      ...activity,
      day_number: day.day_number,
    })),
  );
}

function extractMapPlaces(plan: TravelPlan | null): MapPlace[] {
  return extractActivities(plan).flatMap((activity: any) => {
    const latitude = Number(activity.latitude ?? activity.lat);
    const longitude = Number(activity.longitude ?? activity.lon ?? activity.lng);

    if (
      !Number.isFinite(latitude) ||
      !Number.isFinite(longitude) ||
      Math.abs(latitude) > 90 ||
      Math.abs(longitude) > 180
    ) return [];

    return [{
      name: activity.location || activity.title || "Travel stop",
      latitude,
      longitude,
      description: activity.description,
    }];
  });
}

export default function TripDetailsPage() {
  const { tripId = "" } = useParams();

  const [trip, setTrip] = useState<Trip | null>(null);
  const [plans, setPlans] = useState<TravelPlan[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<TravelPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [showPlanner, setShowPlanner] = useState(false);
  const [error, setError] = useState("");
  const [request, setRequest] = useState<PlanRequest>(defaultRequest);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [tripData, planData] = await Promise.all([
        getTrip(tripId),
        getTravelPlans(tripId),
      ]);
      setTrip(tripData);
      setPlans(planData);
      setSelectedPlan(planData.find((p) => p.status === "completed") ?? planData[0] ?? null);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load trip.");
    } finally {
      setLoading(false);
    }
  }, [tripId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  // Poll persisted backend workflow progress while the POST request is running.
  useEffect(() => {
    if (!generating || !tripId) {
      return;
    }

    let active = true;

    const refreshProgress = async () => {
      try {
        const planData = await getTravelPlans(tripId);

        if (!active) {
          return;
        }

        setPlans(planData);

        const latestPlan = planData[0] ?? null;
        if (latestPlan) {
          setSelectedPlan(latestPlan);
        }
      } catch {
        // A temporary polling failure must not interrupt plan generation.
      }
    };

    void refreshProgress();

    const intervalId = window.setInterval(() => {
      void refreshProgress();
    }, 1500);

    return () => {
      active = false;
      window.clearInterval(intervalId);
    };
  }, [generating, tripId]);

  const activities = useMemo(() => extractActivities(selectedPlan), [selectedPlan]);
  const mapPlaces = useMemo(() => extractMapPlaces(selectedPlan), [selectedPlan]);

  function toggleInterest(value: string) {
    setRequest((current) => ({
      ...current,
      interests: current.interests.includes(value)
        ? current.interests.filter((item) => item !== value)
        : [...current.interests, value],
    }));
  }

  async function handleGenerate(event: FormEvent) {
    event.preventDefault();
    setGenerating(true);
    setError("");

    try {
      const result = await generateTravelPlan(tripId, request);
      setPlans((current) => [result, ...current]);
      setSelectedPlan(result);
      setShowPlanner(false);
    } catch (err) {
      const errorMessage = err instanceof Error
        ? err.message
        : "Unable to generate the itinerary.";

      setError(errorMessage);

      // The backend persists failed plans even when generation returns an error.
      // Refresh history so the user can see the failed attempt immediately.
      try {
        const refreshedPlans = await getTravelPlans(tripId);
        setPlans(refreshedPlans);

        const latestPlan = refreshedPlans[0] ?? null;
        if (latestPlan) {
          setSelectedPlan(latestPlan);
        }
      } catch {
        // Preserve the original generation error if refreshing history fails.
      }
    } finally {
      setGenerating(false);
    }
  }

  async function handleDelete() {
    if (!window.confirm("Are you sure you want to delete this trip? This cannot be undone.")) return;

    try {
      await deleteTrip(tripId);
      window.location.href = "/trips";
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete trip.");
    }
  }

  if (loading) return <LoadingState message="Preparing your trip..." />;
  if (error && !trip) return <ErrorState message={error} />;
  if (!trip) return <EmptyState title="Trip not found" description="This trip may no longer be available." />;

  const research = selectedPlan?.destination_research;
  const budget = selectedPlan?.budget_analysis;
  const itinerary = selectedPlan?.itinerary ?? selectedPlan?.final_plan?.itinerary;
  const validation = selectedPlan?.validation;

  const progress = selectedPlan?.request_data?.progress as
    | {
        percent?: number;
        stage?: string;
        message?: string;
        completed_stages?: string[];
      }
    | undefined;

  const progressPercent = Math.max(
    0,
    Math.min(100, Number(progress?.percent ?? 0)),
  );

  const completedStages = Array.isArray(progress?.completed_stages)
    ? progress.completed_stages
    : [];

  const progressStages = [
    "Destination research",
    "Budget analysis",
    "Itinerary generation",
    "Plan validation",
  ];

  return (
    <div className="page-stack">
      <Link to="/trips" className="back-link"><ArrowLeft size={16} /> Back to my trips</Link>

      <section className="trip-detail-hero">
        <div>
          <span className="eyebrow light">YOUR NEXT ADVENTURE</span>
          <span className="detail-destination"><MapPin size={15} /> {trip.destination}</span>
          <h1>{trip.title}</h1>
          <p>{trip.notes || "Your journey is taking shape. Build an itinerary that fits the way you love to travel."}</p>
        </div>
        <div className="detail-hero-symbol">🏝️</div>
      </section>

      <section className="detail-facts">
        <div><CalendarDays /><span><small>Travel dates</small><strong>{trip.start_date || "Not set"}{trip.end_date ? ` – ${trip.end_date}` : ""}</strong></span></div>
        <div><Wallet /><span><small>Trip budget</small><strong>{trip.budget_usd ? `$${trip.budget_usd.toLocaleString()} USD` : "Not set"}</strong></span></div>
        <div><Users /><span><small>Travellers</small><strong>{trip.travelers}</strong></span></div>
        <div><CheckCircle2 /><span><small>Trip status</small><strong>{trip.status}</strong></span></div>
      </section>

      {error && <ErrorState message={error} />}

      <section className="planner-callout">
        <div className="planner-callout-icon"><Sparkles size={23} /></div>
        <div className="planner-callout-copy">
          <span className="eyebrow">YOUR AI TRAVEL TEAM</span>
          <h2>Build your personal itinerary</h2>
          <p>Destination research, budget estimates, itinerary planning and validation work together to create your travel plan.</p>
        </div>
        <button className="primary-button" onClick={() => setShowPlanner(true)}>
          <Sparkles size={17} /> {plans.length ? "Generate another plan" : "Create my itinerary"}
        </button>
      </section>

      {showPlanner && (
        <form className="planner-form" onSubmit={handleGenerate}>
          <div className="section-heading">
            <div><span className="eyebrow">TRAVEL PREFERENCES</span><h2>What does your ideal trip look like?</h2></div>
            <button type="button" className="text-link" onClick={() => setShowPlanner(false)}>Close</button>
          </div>

          <label>What are you interested in?</label>
          <div className="interest-grid">
            {interestOptions.map((interest) => (
              <button type="button" key={interest}
                className={request.interests.includes(interest) ? "interest-chip selected" : "interest-chip"}
                onClick={() => toggleInterest(interest)}>
                {request.interests.includes(interest) ? "✓ " : "+ "}{interest}
              </button>
            ))}
          </div>

          <div className="form-grid">
            <div>
              <label>Travel pace</label>
              <select value={request.pace} onChange={(e) => setRequest({ ...request, pace: e.target.value as PlanRequest["pace"] })}>
                <option value="relaxed">Relaxed</option>
                <option value="moderate">Moderate</option>
                <option value="packed">Packed</option>
              </select>
            </div>
            <div>
              <label>Travel style</label>
              <select value={request.travel_style ?? ""} onChange={(e) => setRequest({ ...request, travel_style: e.target.value || undefined })}>
                <option value="">Choose a style</option>
                <option value="budget">Budget</option>
                <option value="mid-range">Mid-range</option>
                <option value="luxury">Luxury</option>
                <option value="family">Family</option>
                <option value="adventure">Adventure</option>
                <option value="cultural">Cultural</option>
              </select>
            </div>
            <div>
              <label>Accommodation preference</label>
              <input value={request.accommodation_preference ?? ""}
                onChange={(e) => setRequest({ ...request, accommodation_preference: e.target.value || undefined })}
                placeholder="e.g. Guesthouses, hotels..." />
            </div>
            <div>
              <label>Transport preference</label>
              <input value={request.transport_preference ?? ""}
                onChange={(e) => setRequest({ ...request, transport_preference: e.target.value || undefined })}
                placeholder="e.g. Train, private car..." />
            </div>
          </div>

          <label>Dietary requirements</label>
          <input value={request.dietary_requirements.join(", ")}
            onChange={(e) => setRequest({ ...request, dietary_requirements: e.target.value.split(",").map((v) => v.trim()).filter(Boolean) })}
            placeholder="e.g. Vegetarian, vegan (separate with commas)" />

          <label>Accessibility requirements</label>
          <input value={request.accessibility_requirements ?? ""}
            onChange={(e) => setRequest({ ...request, accessibility_requirements: e.target.value || undefined })}
            placeholder="Any accessibility needs?" />

          <label>Anything else? (optional)</label>
          <textarea rows={3} value={request.special_requests ?? ""}
            onChange={(e) => setRequest({ ...request, special_requests: e.target.value || undefined })}
            placeholder="Tell your travel team what matters most..." />

          <div className="planner-form-footer">
            <span className="muted">Your plan is generated using your trip details and selected preferences.</span>
            <button className="primary-button" disabled={generating}>
              <Sparkles size={17} /> {generating ? "Creating your itinerary..." : "Generate my itinerary"}
            </button>
          </div>
        </form>
      )}

      {plans.length > 0 && (
        <section className="plan-history">
          <div className="section-heading">
            <div><span className="eyebrow">YOUR PLANNING HISTORY</span><h2>Travel plans</h2></div>
            <button className="secondary-button small-button" onClick={() => void loadData()}>
              <RefreshCw size={15} /> Refresh
            </button>
          </div>
          <div className="plan-tabs">
            {plans.map((plan, index) => (
              <button key={plan.id}
                className={selectedPlan?.id === plan.id ? "plan-tab active" : "plan-tab"}
                onClick={() => setSelectedPlan(plan)}>
                Plan {plans.length - index}
                <span className={`status-pill ${plan.status}`}>{plan.status}</span>
              </button>
            ))}
          </div>
        </section>
      )}

      {selectedPlan?.status === "failed" && (
        <ErrorState message={selectedPlan.error_message || "This travel plan could not be completed."} />
      )}

      {(generating || selectedPlan?.status === "running") && (
        <section
          className="planner-progress"
          aria-live="polite"
          style={{
            padding: "20px",
            border: "1px solid var(--border-color, #e5e7eb)",
            borderRadius: "12px",
            marginBottom: "20px",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "12px",
              marginBottom: "12px",
            }}
          >
            <strong>Building your travel itinerary</strong>
            <strong>{progressPercent}%</strong>
          </div>

          <div
            role="progressbar"
            aria-label="Travel planning progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progressPercent}
            aria-valuetext={`${progressPercent}% complete`}
            style={{
              height: "10px",
              width: "100%",
              background: "var(--border-color, #e5e7eb)",
              borderRadius: "999px",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                height: "100%",
                width: `${progressPercent}%`,
                background: "var(--primary-color, #2563eb)",
                borderRadius: "999px",
                transition: "width 300ms ease",
              }}
            />
          </div>

          <p style={{ margin: "12px 0" }}>
            {progress?.message || "Waiting for the planning workflow to start..."}
          </p>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "8px",
            }}
          >
            {progressStages.map((stage) => {
              const complete = completedStages.includes(stage);

              return (
                <span
                  key={stage}
                  style={{
                    padding: "6px 10px",
                    borderRadius: "999px",
                    fontSize: "0.85rem",
                    border: "1px solid var(--border-color, #e5e7eb)",
                    opacity: complete ? 1 : 0.65,
                  }}
                >
                  {complete ? "✓ " : "○ "}
                  {stage}
                </span>
              );
            })}
          </div>
        </section>
      )}

      {selectedPlan?.status === "completed" && (
        <>
          <section className="section-heading">
            <div><span className="eyebrow">YOUR PERSONALISED JOURNEY</span><h2>{itinerary?.title ?? "Your itinerary"}</h2></div>
            <span className="completed-label"><CheckCircle2 size={16} /> Plan completed</span>
          </section>

          {itinerary?.summary && <p className="plan-summary">{itinerary.summary}</p>}

          {budget && (
            <section className="budget-section">
              <div className="section-heading">
                <div><span className="eyebrow">BUDGET OVERVIEW</span><h2>Trip cost estimate</h2></div>
                <strong className="budget-total">${Number(budget.estimated_total_usd ?? 0).toLocaleString()} <small>USD</small></strong>
              </div>
              <div className="budget-grid">
                <div><small>Estimated total</small><strong>${Number(budget.estimated_total_usd ?? 0).toLocaleString()}</strong></div>
                <div><small>Your budget</small><strong>{budget.budget_usd == null ? "Not set" : `$${Number(budget.budget_usd).toLocaleString()}`}</strong></div>
                <div><small>Remaining</small><strong>{budget.remaining_budget_usd == null ? "—" : `$${Number(budget.remaining_budget_usd).toLocaleString()}`}</strong></div>
                <div><small>Per traveller</small><strong>${Number(budget.estimated_cost_per_traveller_usd ?? 0).toLocaleString()}</strong></div>
              </div>
              {Array.isArray(budget.items) && (
                <div className="budget-table">
                  {budget.items.map((item: any, index: number) => (
                    <div className="budget-row" key={index}>
                      <span><strong>{item.category}</strong><small>{item.description}</small></span>
                      <strong>${Number(item.estimated_cost_usd ?? 0).toLocaleString()}</strong>
                    </div>
                  ))}
                </div>
              )}
              {Array.isArray(budget.assumptions) && budget.assumptions.length > 0 && (
                <div className="notice-box"><strong>Budget assumptions</strong><ul>{budget.assumptions.map((item: string, i: number) => <li key={i}>{item}</li>)}</ul></div>
              )}
            </section>
          )}

          {Array.isArray(itinerary?.days) && (
            <section className="itinerary-section">
              <div className="section-heading">
                <div><span className="eyebrow">DAY BY DAY</span><h2>Your journey</h2></div>
                <span className="muted">{itinerary.days.length} days</span>
              </div>
              <div className="day-list">
                {itinerary.days.map((day: any, index: number) => (
                  <article className="day-card" key={day.day_number ?? index}>
                    <div className="day-marker">DAY {day.day_number ?? index + 1}</div>
                    <div className="day-content">
                      <h3>{day.title}</h3>
                      {day.theme && <span className="day-theme">{day.theme}</span>}
                      {Array.isArray(day.activities) && day.activities.map((activity: any, i: number) => (
                        <div className="activity-row" key={i}>
                          <div className="activity-time"><Clock size={14} /> {activity.time_of_day || "Activity"}</div>
                          <div className="activity-details">
                            <strong>{activity.title}</strong>
                            {activity.location && <span className="activity-location"><MapPin size={13} /> {activity.location}</span>}
                            {activity.description && <p>{activity.description}</p>}
                            {activity.travel_note && <small>{activity.travel_note}</small>}
                          </div>
                          {activity.estimated_cost_usd != null && <span className="activity-cost">${Number(activity.estimated_cost_usd).toLocaleString()}</span>}
                        </div>
                      ))}
                      {day.daily_estimated_cost_usd != null && (
                        <div className="daily-total">
                          <strong>Daily activity estimate: ${Number(day.daily_estimated_cost_usd).toLocaleString()}</strong>
                          <small>For the whole travelling group. Activity costs are included in this daily total. Accommodation, meals and other trip-wide costs are shown separately in the budget overview.</small>
                        </div>
                      )}
                      {Array.isArray(day.notes) && day.notes.map((note: string, i: number) => <p className="day-note" key={i}>{note}</p>)}
                    </div>
                  </article>
                ))}
              </div>
            </section>
          )}

          <section className="map-section">
            <div className="section-heading">
              <div><span className="eyebrow">EXPLORE THE ISLAND</span><h2>Your travel map</h2></div>
            </div>
            <TravelMap places={mapPlaces} />
            <p className="map-caption">
              {mapPlaces.length
                ? "Showing itinerary activities for which the plan supplied geographic coordinates."
                : "Explore Sri Lanka on the map. Location pins will appear when geographic coordinates are available in your itinerary."}
            </p>
          </section>

          {research && (
            <section className="research-section">
              <div className="section-heading">
                <div><span className="eyebrow">DESTINATION INTELLIGENCE</span><h2>Discover your destination</h2></div>
              </div>
              {research.overview && <p className="plan-summary">{research.overview}</p>}
              {Array.isArray(research.highlights) && (
                <div className="highlight-grid">
                  {research.highlights.map((highlight: any, index: number) => (
                    <article className="highlight-card" key={index}>
                      <span>{highlight.category || "Experience"}</span>
                      <h3>{highlight.name}</h3>
                      <p>{highlight.reason_to_visit}</p>
                      {highlight.suggested_duration_hours != null && <small>{highlight.suggested_duration_hours} hours suggested</small>}
                    </article>
                  ))}
                </div>
              )}
              {Array.isArray(research.limitations) && research.limitations.length > 0 && (
                <div className="notice-box"><strong>Information limitations</strong><ul>{research.limitations.map((item: string, i: number) => <li key={i}>{item}</li>)}</ul></div>
              )}
            </section>
          )}

          {validation && (
            <section className="validation-card">
              {validation.is_valid
                ? <CheckCircle2 size={20} />
                : <AlertTriangle size={20} />}
              <div>
                <strong>Plan review</strong>
                <p>{validation.review_summary || "Your itinerary has been reviewed by the travel planning team."}</p>
                {Array.isArray(validation.issues) && validation.issues.length > 0 && (
                  <ul>{validation.issues.map((issue: string, i: number) => <li key={i}>{issue}</li>)}</ul>
                )}
                {Array.isArray(validation.recommendations) && validation.recommendations.length > 0 && (
                  <ul>{validation.recommendations.map((item: string, i: number) => <li key={i}>{item}</li>)}</ul>
                )}
              </div>
            </section>
          )}

          {Array.isArray(itinerary?.practical_tips) && itinerary.practical_tips.length > 0 && (
            <section className="tips-section">
              <span className="eyebrow">BEFORE YOU GO</span>
              <h2>Practical travel tips</h2>
              <ul>{itinerary.practical_tips.map((tip: string, i: number) => <li key={i}>{tip}</li>)}</ul>
            </section>
          )}
        </>
      )}

      {!selectedPlan && plans.length === 0 && (
        <EmptyState
          title="Your itinerary is waiting"
          description="Tell your travel team what you enjoy, and it will build a personalised journey for you."
        />
      )}

      <div className="danger-zone">
        <div><strong>Manage this trip</strong><p>Deleting a trip permanently removes it from your account.</p></div>
        <button className="danger-button" onClick={handleDelete}>Delete trip</button>
      </div>
    </div>
  );
}