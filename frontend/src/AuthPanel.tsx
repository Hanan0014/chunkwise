import { FormEvent, useState } from "react";

import { request } from "./api";
import Notice from "./Notice";

type Mode = "login" | "signup";

// Signed-out screen: what the app does, in three steps, next to the log-in / sign-up form.
export default function Welcome({ onToken }: { onToken: (token: string) => void }) {
  return (
    <div className="welcome">
      <section>
        <h1 className="hero-title">
          Turn your lecture slides into <span>practice quizzes</span>.
        </h1>
        <p className="hero-lead">
          Upload a lecture PDF and Chunkwise writes multiple-choice questions from it, each with the
          answer, an explanation and the slide it came from.
        </p>
        <ol className="steps">
          <li>
            <span className="step-number">1</span>
            <span>
              <strong>Upload</strong> a text-based lecture PDF, or group a module's lectures together.
            </span>
          </li>
          <li>
            <span className="step-number">2</span>
            <span>
              <strong>Pick a level</strong>: Easy to recall facts, Medium to apply ideas, Hard to
              analyse.
            </span>
          </li>
          <li>
            <span className="step-number">3</span>
            <span>
              <strong>Quiz and review</strong>: see your score, why each answer is right, and where to
              reread.
            </span>
          </li>
        </ol>
      </section>
      <AuthForm onToken={onToken} />
    </div>
  );
}

function AuthForm({ onToken }: { onToken: (token: string) => void }) {
  const [mode, setMode] = useState<Mode>("login");
  const [inviteCode, setInviteCode] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const result =
      mode === "signup"
        ? await request<{ access_token: string }>("/auth/signup", {
            method: "POST",
            body: { invite_code: inviteCode.trim(), email, password },
          })
        : await request<{ access_token: string }>("/auth/login", {
            method: "POST",
            body: { email, password },
          });
    setBusy(false);
    if (result.ok) onToken(result.data.access_token);
    else setError(result.message);
  }

  function switchTo(next: Mode) {
    setMode(next);
    setError(null);
  }

  return (
    <form className="card stack" onSubmit={submit} aria-labelledby="auth-title">
      <h2 id="auth-title" className="card-title">
        {mode === "signup" ? "Create your account" : "Welcome back"}
      </h2>
      <div className="tabs" role="tablist">
        <button type="button" role="tab" aria-selected={mode === "login"} onClick={() => switchTo("login")}>
          Log in
        </button>
        <button type="button" role="tab" aria-selected={mode === "signup"} onClick={() => switchTo("signup")}>
          Sign up
        </button>
      </div>
      {mode === "signup" && (
        <label className="field">
          Invite code
          <input
            className="input"
            value={inviteCode}
            onChange={(e) => setInviteCode(e.target.value)}
            required
            autoComplete="off"
          />
        </label>
      )}
      <label className="field">
        Email
        <input
          className="input"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoComplete="email"
        />
      </label>
      <label className="field">
        Password
        <input
          className="input"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={mode === "signup" ? 8 : undefined}
          autoComplete={mode === "signup" ? "new-password" : "current-password"}
        />
        {mode === "signup" && <span className="muted small">At least 8 characters.</span>}
      </label>
      {mode === "signup" && <Notice />}
      {error && (
        <p className="message message-error" role="alert">
          {error}
        </p>
      )}
      <button className="btn btn-primary btn-block" type="submit" disabled={busy}>
        {busy && <span className="spinner" aria-hidden="true" />}
        {busy ? "Please wait…" : mode === "signup" ? "Create account" : "Log in"}
      </button>
    </form>
  );
}
