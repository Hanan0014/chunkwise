import { FormEvent, useEffect, useState } from "react";

import { loadToken, request, saveToken } from "./api";
import Library from "./Library";
import Notice from "./Notice";

type Mode = "login" | "signup";

export default function AuthPanel() {
  const [token, setToken] = useState<string | null>(loadToken);
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    request<{ email: string }>("/me", { token }).then((result) => {
      if (result.ok) setEmail(result.data.email);
      else if (result.status === 401) logOut(); // expired or invalid token
    });
  }, [token]);

  function logIn(newToken: string) {
    saveToken(newToken);
    setToken(newToken);
  }

  function logOut() {
    saveToken(null);
    setToken(null);
    setEmail(null);
  }

  if (token) {
    return (
      <div className="auth">
        <p className="auth-signed-in">
          {email ? (
            <>
              Signed in as <strong>{email}</strong>
            </>
          ) : (
            "Checking your session…"
          )}
        </p>
        <button className="auth-button secondary" type="button" onClick={logOut}>
          Log out
        </button>
        <Library token={token} onUnauthorised={logOut} />
      </div>
    );
  }
  return <AuthForm onToken={logIn} />;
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
    <form className="auth" onSubmit={submit}>
      <div className="auth-tabs" role="tablist">
        <button type="button" role="tab" aria-selected={mode === "login"} onClick={() => switchTo("login")}>
          Log in
        </button>
        <button type="button" role="tab" aria-selected={mode === "signup"} onClick={() => switchTo("signup")}>
          Sign up
        </button>
      </div>
      {mode === "signup" && (
        <label className="auth-field">
          Invite code
          <input value={inviteCode} onChange={(e) => setInviteCode(e.target.value)} required autoComplete="off" />
        </label>
      )}
      <label className="auth-field">
        Email
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
      </label>
      <label className="auth-field">
        Password
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={mode === "signup" ? 8 : undefined}
          autoComplete={mode === "signup" ? "new-password" : "current-password"}
        />
      </label>
      {error && (
        <p className="error-message" role="alert">
          {error}
        </p>
      )}
      {mode === "signup" && <Notice />}
      <button className="auth-button" type="submit" disabled={busy}>
        {busy ? "Please wait…" : mode === "signup" ? "Create account" : "Log in"}
      </button>
    </form>
  );
}
