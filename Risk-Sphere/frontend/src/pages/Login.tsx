import { useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, LockKeyhole, ShieldCheck, Sparkles } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const destination =
    (location.state as { from?: string } | null)?.from || "/";

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      await login(username, password);
      navigate(destination, { replace: true });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Login failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-page">
      <section className="login-brand">
        <div className="brand login-brand-row">
          <div className="brand-mark">RS</div>
          <div>
            <strong>RiskSphere</strong>
            <span>Enterprise GRC</span>
          </div>
        </div>
        <div className="login-brand-copy">
          <div className="eyebrow">Assurance operating system</div>
          <h1>Governance that stays ahead of risk.</h1>
          <p>
            Connect risk registers, frameworks, audits, policies, vendors, incidents, and
            corrective actions in one governed workspace.
          </p>
          <div className="login-features">
            <div><ShieldCheck size={18} /><span>Strict tenant isolation and role-based access</span></div>
            <div><Sparkles size={18} /><span>Premium executive analytics and heatmaps</span></div>
            <div><LockKeyhole size={18} /><span>Private document storage with full audit logs</span></div>
          </div>
        </div>
        <p className="login-disclaimer">
          RiskSphere supports compliance monitoring and does not certify compliance.
        </p>
      </section>

      <section className="login-panel">
        <form className="login-form" onSubmit={submit}>
          <div className="eyebrow">Secure sign in</div>
          <h2>Welcome back</h2>
          <p>Sign in to access your organization workspace.</p>
          {error ? <div className="notice error">{error}</div> : null}
          <label className="field">
            <span>Username</span>
            <input
              type="text"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
            />
          </label>
          <label className="field">
            <span>Password</span>
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
          <button className="button primary full" type="submit" disabled={submitting}>
            {submitting ? "Signing in..." : "Sign in"}
            <ArrowRight size={16} />
          </button>
          <div className="login-footnote">
            Access is provisioned by your organization administrator.
          </div>
        </form>
      </section>
    </div>
  );
}
