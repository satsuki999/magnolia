"use client";

import { useState, type FormEvent } from "react";
import { api, messageOf, type Me } from "@/lib/api";

export function AuthForm({ onDone }: { onDone: (me: Me) => void }) {
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError("");
    try {
      onDone(await api<Me>(creating ? "/auth/register" : "/auth/login", "POST", values));
    } catch (cause) {
      setError(messageOf(cause));
      setBusy(false);
    }
  }

  return (
    <main className="grid min-h-dvh place-items-center p-6">
      <form onSubmit={submit} className="panel w-full max-w-sm space-y-4 p-6">
        <h1 className="text-xl font-semibold tracking-wide">MAGNOLIA</h1>
        {creating && (
          <label className="block">
            <span className="label">Organization</span>
            <input name="organization" required maxLength={120} className="field" />
          </label>
        )}
        <label className="block">
          <span className="label">Email</span>
          <input name="email" type="email" required autoComplete="username" className="field" />
        </label>
        <label className="block">
          <span className="label">Password{creating && " (12 characters minimum)"}</span>
          <input
            name="password"
            type="password"
            required
            minLength={creating ? 12 : undefined}
            autoComplete={creating ? "new-password" : "current-password"}
            className="field"
          />
        </label>
        {error && <p role="alert" className="text-pink">{error}</p>}
        <button disabled={busy} className="btn btn-primary w-full">
          {creating ? "Create account" : "Sign in"}
        </button>
        <button
          type="button"
          onClick={() => {
            setCreating(!creating);
            setError("");
          }}
          className="text-muted hover:text-ink w-full cursor-pointer text-xs"
        >
          {creating ? "I already have an account" : "Create an account"}
        </button>
      </form>
    </main>
  );
}
