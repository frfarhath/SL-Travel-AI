// frontend/src/pages/auth/RegisterPage.tsx

import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Compass } from "lucide-react";
import { register } from "../../api/auth";
import { useAuth } from "../../context/AuthContext";

export default function RegisterPage() {
  const { user, signIn } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");

    if (password.length < 10) {
      setError("Your password must contain at least 10 characters.");
      return;
    }

    if (password !== confirmation) {
      setError("Your passwords do not match.");
      return;
    }

    setSubmitting(true);

    try {
      await register(email, password);
      await signIn(email, password);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create account.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-visual">
        <div className="auth-visual-content">
          <div className="auth-brand"><Compass size={26} /> IslandPath</div>
          <div className="auth-story">
            <span className="eyebrow light">YOUR ISLAND ADVENTURE</span>
            <h1>Find your own way through Sri Lanka.</h1>
            <p>Create your travel space and let intelligent planning bring your journey together.</p>
          </div>
          <span className="auth-image-credit">One island. A thousand experiences.</span>
        </div>
      </section>

      <section className="auth-form-section">
        <form className="auth-form" onSubmit={handleSubmit}>
          <div className="auth-mobile-brand"><Compass /> IslandPath</div>
          <span className="eyebrow">GET STARTED</span>
          <h2>Create your account</h2>
          <p className="muted">Start planning your next adventure.</p>

          {error && <div className="form-error">{error}</div>}

          <label>Email address</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            required
            autoComplete="email"
          />

          <label>Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="At least 10 characters"
            minLength={10}
            required
            autoComplete="new-password"
          />

          <label>Confirm password</label>
          <input
            type="password"
            value={confirmation}
            onChange={(e) => setConfirmation(e.target.value)}
            placeholder="Enter your password again"
            required
            autoComplete="new-password"
          />

          <button className="primary-button full-button" disabled={submitting}>
            {submitting ? "Creating account..." : "Create account"}
          </button>

          <p className="auth-switch">
            Already have an account? <Link to="/login">Sign in</Link>
          </p>
        </form>
      </section>
    </main>
  );
}