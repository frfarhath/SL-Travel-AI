// frontend/src/pages/profile/ProfilePage.tsx

import { useEffect, useState, type FormEvent } from "react";
import { getProfile, updateProfile } from "../../api/profile";
import { useAuth } from "../../context/AuthContext";
import { ErrorState, LoadingState } from "../../components/common/PageState";
import type { UserProfile } from "../../types";

const emptyProfile: UserProfile = {
  full_name: "",
  phone: "",
  home_city: "",
  travel_style: "",
  preferred_currency: "USD",
};

export default function ProfilePage() {
  const { user } = useAuth();
  const [profile, setProfile] = useState<UserProfile>(emptyProfile);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    getProfile()
      .then((data) => setProfile(data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  async function handleSave(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");

    try {
      const updated = await updateProfile(profile);
      setProfile(updated);
      setMessage("Your profile has been updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update profile.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <LoadingState message="Loading your profile..." />;

  return (
    <div className="page-stack profile-page">
      <section className="page-title-row">
        <div><span className="eyebrow">YOUR ACCOUNT</span><h1>My profile</h1><p className="muted">Manage your details and travel preferences.</p></div>
      </section>

      {error && <ErrorState message={error} />}
      {message && <div className="success-message">{message}</div>}

      <form className="profile-card" onSubmit={handleSave}>
        <div className="profile-card-heading">
          <div className="profile-avatar-large">{(user?.email?.[0] ?? "T").toUpperCase()}</div>
          <div><h2>Personal information</h2><p className="muted">{user?.email}</p></div>
        </div>

        <div className="profile-form-grid">
          <div><label>Full name</label><input value={profile.full_name ?? ""}
            onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} placeholder="Your name" /></div>
          <div><label>Phone number</label><input value={profile.phone ?? ""}
            onChange={(e) => setProfile({ ...profile, phone: e.target.value })} placeholder="Your phone number" /></div>
          <div><label>Home city</label><input value={profile.home_city ?? ""}
            onChange={(e) => setProfile({ ...profile, home_city: e.target.value })} placeholder="Where are you based?" /></div>
          <div><label>Preferred travel style</label>
            <select value={profile.travel_style ?? ""} onChange={(e) => setProfile({ ...profile, travel_style: e.target.value })}>
              <option value="">Choose your style</option>
              <option value="budget">Budget</option>
              <option value="mid-range">Mid-range</option>
              <option value="luxury">Luxury</option>
              <option value="adventure">Adventure</option>
              <option value="cultural">Cultural</option>
              <option value="family">Family</option>
            </select>
          </div>
          <div><label>Preferred currency</label>
            <select value={profile.preferred_currency ?? "USD"}
              onChange={(e) => setProfile({ ...profile, preferred_currency: e.target.value })}>
              <option value="USD">USD — US Dollar</option>
              <option value="LKR">LKR — Sri Lankan Rupee</option>
              <option value="EUR">EUR — Euro</option>
              <option value="GBP">GBP — British Pound</option>
              <option value="AUD">AUD — Australian Dollar</option>
              <option value="INR">INR — Indian Rupee</option>
            </select>
          </div>
        </div>

        <div className="profile-footer">
          <span className="muted">Your account email cannot be changed here.</span>
          <button className="primary-button" disabled={saving}>{saving ? "Saving..." : "Save changes"}</button>
        </div>
      </form>
    </div>
  );
}