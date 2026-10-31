import { useState } from "react";

type Theme = "light" | "dark";

// index.html applies the saved theme before the first paint; this button switches and saves it.
export default function ThemeToggle({ className = "btn btn-secondary" }: { className?: string }) {
  const [theme, setTheme] = useState<Theme>(
    document.documentElement.dataset.theme === "dark" ? "dark" : "light",
  );

  function toggle() {
    const next: Theme = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("chunkwise-theme", next);
    } catch {
      // Storage blocked (private window): the choice lasts until the page closes.
    }
    setTheme(next);
  }

  return (
    <button className={className} type="button" onClick={toggle}>
      <span aria-hidden="true">{theme === "dark" ? "☀" : "☾"}</span> {theme === "dark" ? "Light mode" : "Dark mode"}
    </button>
  );
}
