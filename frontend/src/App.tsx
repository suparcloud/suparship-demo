import { useEffect, useState } from "react";

interface Note {
  id: number;
  text: string;
  createdAt: string;
  wordCount?: number | null;
}

export default function App() {
  const [notes, setNotes] = useState<Note[]>([]);
  const [text, setText] = useState("");
  const [version, setVersion] = useState("…");
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const res = await fetch("/api/notes");
      if (!res.ok) throw new Error(`API ${res.status}`);
      setNotes(await res.json());
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "failed to load notes");
    }
  }

  useEffect(() => {
    refresh();
    fetch("/api/version")
      .then((r) => r.json())
      .then((v) => setVersion(v.version))
      .catch(() => setVersion("unknown"));
  }, []);

  useEffect(() => {
    if (!notes.some((note) => note.wordCount === null)) return;
    const timer = window.setInterval(refresh, 2500);
    return () => window.clearInterval(timer);
  }, [notes]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim()) return;
    const res = await fetch("/api/notes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text.trim() }),
    });
    if (res.ok) {
      setText("");
      refresh();
    } else {
      setError(`API ${res.status}`);
    }
  }

  return (
    <main style={{ maxWidth: 560, margin: "3rem auto", fontFamily: "system-ui, sans-serif", padding: "0 1rem" }}>
      <h1 style={{ fontSize: "1.6rem" }}>📝 Shipnotes</h1>
      <p style={{ color: "#666" }}>
        React + FastAPI + worker + Postgres, shipped by{" "}
        <a href="https://github.com/suparcloud/suparship">suparship</a>. Leave a
        note; it lives in the env&apos;s own database.
      </p>

      <form onSubmit={submit} style={{ display: "flex", gap: 8, margin: "1.5rem 0" }}>
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Write a note…"
          maxLength={500}
          style={{ flex: 1, padding: "0.6rem 0.8rem", borderRadius: 8, border: "1px solid #ccc" }}
        />
        <button type="submit" style={{ padding: "0.6rem 1.2rem", borderRadius: 8, border: 0, background: "#111", color: "#fff", cursor: "pointer" }}>
          Post
        </button>
      </form>

      {error && (
        <p style={{ color: "#b91c1c", fontSize: "0.9rem" }}>
          {error} — is the api component up and DATABASE_URL set?
        </p>
      )}

      <ul style={{ listStyle: "none", padding: 0 }}>
        {notes.map((n) => (
          <li key={n.id} style={{ padding: "0.7rem 0", borderBottom: "1px solid #eee" }}>
            {n.text}
            <div style={{ color: "#999", fontSize: "0.75rem" }}>
              {new Date(n.createdAt).toLocaleString()}
              {n.wordCount === null ? " · Counting words…" :
                n.wordCount !== undefined && ` · ${n.wordCount} ${n.wordCount === 1 ? "word" : "words"}`}
            </div>
          </li>
        ))}
        {notes.length === 0 && !error && <li style={{ color: "#999" }}>No notes yet.</li>}
      </ul>

      {/* The promotion demo's visible signal: promote a new build and this
          footer changes per environment. */}
      <footer style={{ marginTop: "3rem", color: "#aaa", fontSize: "0.8rem" }}>
        api version: <code>{version}</code>
      </footer>
    </main>
  );
}
