import { useState, type FormEvent } from "react";
import { CheckCircle2, KeyRound, UserRound } from "lucide-react";
import { patch } from "../api/client";
import { updateProfile, useAuth } from "../contexts/AuthContext";

export function ProfilePage() {
  const { user, organization, role, changePassword, refresh } = useAuth();
  const [firstName, setFirstName] = useState(user?.first_name || "");
  const [lastName, setLastName] = useState(user?.last_name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const saveProfile = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      await updateProfile({ first_name: firstName, last_name: lastName, email });
      await refresh();
      setMessage("Profile updated.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to update profile.");
    }
  };

  const savePassword = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      await changePassword(currentPassword, newPassword);
      setCurrentPassword("");
      setNewPassword("");
      setMessage("Password updated. Use your new password next time you sign in.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to update password.");
    }
  };

  return (
    <div className="profile-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">Account</div>
          <h1>Profile & security</h1>
          <p>Manage your identity and password for the RiskSphere workspace.</p>
        </div>
      </div>
      {message ? <div className="notice success"><CheckCircle2 size={16} /> {message}</div> : null}
      {error ? <div className="notice error">{error}</div> : null}

      <section className="profile-grid">
        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Identity</h2>
              <p>Your user account details</p>
            </div>
            <UserRound size={20} />
          </header>
          <div className="profile-summary">
            <div className="profile-avatar">{user?.full_name?.slice(0, 1) || "U"}</div>
            <div>
              <strong>{user?.full_name}</strong>
              <span>{user?.username}</span>
            </div>
          </div>
          <div className="detail-grid">
            <div className="detail-item"><span>Organization</span><strong>{organization?.name || "—"}</strong></div>
            <div className="detail-item"><span>Role</span><strong>{role?.replaceAll("_", " ") || "—"}</strong></div>
            <div className="detail-item"><span>Email</span><strong>{user?.email || "—"}</strong></div>
            <div className="detail-item"><span>Account status</span><strong>{user?.is_active ? "Active" : "Inactive"}</strong></div>
          </div>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Edit profile</h2>
              <p>Update your personal information</p>
            </div>
          </header>
          <form className="form-stack" onSubmit={saveProfile}>
            <label className="field">
              <span>First name</span>
              <input value={firstName} onChange={(event) => setFirstName(event.target.value)} />
            </label>
            <label className="field">
              <span>Last name</span>
              <input value={lastName} onChange={(event) => setLastName(event.target.value)} />
            </label>
            <label className="field">
              <span>Email</span>
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
            </label>
            <button className="button primary" type="submit">Save profile</button>
          </form>
        </article>

        <article className="panel">
          <header className="panel-header">
            <div>
              <h2>Change password</h2>
              <p>Use at least 10 characters and avoid common passwords</p>
            </div>
            <KeyRound size={20} />
          </header>
          <form className="form-stack" onSubmit={savePassword}>
            <label className="field">
              <span>Current password</span>
              <input
                type="password"
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
                required
              />
            </label>
            <label className="field">
              <span>New password</span>
              <input
                type="password"
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
                minLength={10}
                required
              />
            </label>
            <button className="button primary" type="submit">Update password</button>
          </form>
        </article>
      </section>

      <div className="profile-footer">
        <code>{user ? `id: ${user.id}` : ""}</code>
        <span>{organization ? `${organization.name} · ${organization.slug}` : ""}</span>
      </div>
    </div>
  );
}
