"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, messageOf, type Case, type Me, type VaultStatus } from "@/lib/api";

const PAGE = 50;

export function CaseList({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const router = useRouter();
  const [cases, setCases] = useState<Case[]>();
  const [total, setTotal] = useState(0);
  const [vault, setVault] = useState<VaultStatus>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async (offset: number) => {
    try {
      const page = await api<{ items: Case[]; total: number }>(
        `/cases?limit=${PAGE}&offset=${offset}`,
      );
      setCases((current) => (offset ? [...(current ?? []), ...page.items] : page.items));
      setTotal(page.total);
      setError("");
    } catch (cause) {
      setError(messageOf(cause));
    }
  }, []);

  useEffect(() => void load(0), [load]);
  useEffect(() => {
    api<VaultStatus>("/knowledge/vault").then(setVault, (cause) => setError(messageOf(cause)));
  }, []);

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      await api("/cases", "POST", Object.fromEntries(new FormData(form)));
      form.reset();
      await load(0);
    } catch (cause) {
      setError(messageOf(cause));
    }
  }

  async function importBrain() {
    setBusy(true);
    try {
      const created = await api<Case>("/knowledge/bootstrap", "POST");
      router.push(`/cases/${created.id}`);
    } catch (cause) {
      setError(messageOf(cause));
      setBusy(false);
    }
  }

  async function logout() {
    try {
      await api("/auth/logout", "POST");
      onLogout();
    } catch (cause) {
      setError(messageOf(cause));
    }
  }

  return (
    <main className="mx-auto max-w-3xl space-y-6 p-6">
      <header className="flex items-center justify-between gap-4">
        <h1 className="text-xl font-semibold tracking-wide">Cases</h1>
        <div className="flex items-center gap-3">
          <span className="text-muted hidden sm:inline">{me.email}</span>
          <button onClick={logout} className="btn">Sign out</button>
        </div>
      </header>

      {me.role !== "viewer" && vault?.available && (
        <section className="panel space-y-2 p-4">
          <h2 className="font-semibold">Second brain</h2>
          <p className="text-muted">
            {vault.files} Obsidian vault files are ready to import into a case.
          </p>
          <button onClick={() => void importBrain()} disabled={busy} className="btn btn-primary">
            {busy ? "Importing…" : "Import all knowledge"}
          </button>
        </section>
      )}
      {vault && !vault.available && (
        <p className="text-muted">
          {vault.configured
            ? "The Obsidian vault is configured but was not found on disk."
            : "No Obsidian vault configured (MAGNOLIA_VAULT_PATH)."}
        </p>
      )}

      {me.role !== "viewer" && (
        <form onSubmit={create} className="flex gap-2">
          <input
            name="title"
            required
            maxLength={200}
            aria-label="New case title"
            placeholder="New case title"
            className="field"
          />
          <button className="btn btn-primary shrink-0">Create</button>
        </form>
      )}

      {error && <p role="alert" className="text-pink">{error}</p>}
      {!cases && !error && <p className="text-muted">Loading…</p>}
      {cases?.length === 0 && <p className="text-muted">No cases yet.</p>}
      <ul className="space-y-2">
        {cases?.map((item) => (
          <li key={item.id}>
            <Link
              href={`/cases/${item.id}`}
              className="panel hover:border-sage flex justify-between gap-4 p-4 transition-colors"
            >
              <span className="font-medium">{item.title}</span>
              <time dateTime={item.created_at} className="text-muted shrink-0">
                {new Date(item.created_at).toLocaleDateString("en-US")}
              </time>
            </Link>
          </li>
        ))}
      </ul>
      {cases && cases.length < total && (
        <button onClick={() => load(cases.length)} className="btn">Show more</button>
      )}
    </main>
  );
}
