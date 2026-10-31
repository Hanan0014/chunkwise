import { useEffect, useState } from "react";

import { API_URL, loadToken, request, saveToken } from "./api";
import Welcome from "./AuthPanel";
import Library from "./Library";

type ServerState = "checking" | "waking" | "ok" | "down";

// Free hosting sleeps when idle: say so only while it is slow or unreachable.
function useServerState(): [ServerState, () => void] {
  const [state, setState] = useState<ServerState>("checking");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    setState("checking");
    const slow = setTimeout(() => setState((s) => (s === "checking" ? "waking" : s)), 2000);
    fetch(`${API_URL}/health`)
      .then((response) => setState(response.ok ? "ok" : "down"))
      .catch(() => setState("down"))
      .finally(() => clearTimeout(slow));
    return () => clearTimeout(slow);
  }, [attempt]);

  return [state, () => setAttempt((n) => n + 1)];
}

export default function App() {
  const [token, setToken] = useState<string | null>(loadToken);
  const [email, setEmail] = useState<string | null>(null);
  const [server, retry] = useServerState();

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

  return (
    <div className="app">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true">
              ✦
            </span>
            Chunkwise
          </div>
          {token && (
            <div className="row">
              {email && <span className="topbar-email">{email}</span>}
              <button className="btn btn-secondary" type="button" onClick={logOut}>
                Log out
              </button>
            </div>
          )}
        </div>
      </header>

      {server === "waking" && (
        <div className="banner" role="status">
          <p className="message message-info">
            <span className="spinner" aria-hidden="true" />
            Waking up the server. The first visit after a quiet spell can take up to a minute.
          </p>
        </div>
      )}
      {server === "down" && (
        <div className="banner" role="alert">
          <div className="message message-error spread">
            <span>Can't reach the server. Check your connection, then try again.</span>
            <button className="btn btn-secondary" type="button" onClick={retry}>
              Try again
            </button>
          </div>
        </div>
      )}

      <main className="container">
        {token ? <Library token={token} onUnauthorised={logOut} /> : <Welcome onToken={logIn} />}
      </main>
      <footer className="footer">Chunkwise · practice quizzes from your own lecture slides</footer>
    </div>
  );
}
