"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, messageOf, type Case, type Me } from "@/lib/api";

const PAGE = 50;

export function CaseList({ me, onLogout }: { me: Me; onLogout: () => void }) {
  const [cases, setCases] = useState<Case[]>();
  const [total, setTotal] = useState(0);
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
        <h1 className="text-xl font-semibold tracking-wide">Dossiers</h1>
        <div className="flex items-center gap-3">
          <span className="text-muted hidden sm:inline">{me.email}</span>
          <button onClick={logout} className="btn">Se déconnecter</button>
        </div>
      </header>

      {me.role !== "viewer" && (
        <form onSubmit={create} className="flex gap-2">
          <input
            name="title"
            required
            maxLength={200}
            aria-label="Titre du nouveau dossier"
            placeholder="Titre du nouveau dossier"
            className="field"
          />
          <button className="btn btn-primary shrink-0">Créer</button>
        </form>
      )}

      {error && <p role="alert" className="text-pink">{error}</p>}
      {!cases && !error && <p className="text-muted">Chargement…</p>}
      {cases?.length === 0 && <p className="text-muted">Aucun dossier pour l'instant.</p>}
      <ul className="space-y-2">
        {cases?.map((item) => (
          <li key={item.id}>
            <Link
              href={`/cases/${item.id}`}
              className="panel hover:border-sage flex justify-between gap-4 p-4 transition-colors"
            >
              <span className="font-medium">{item.title}</span>
              <time dateTime={item.created_at} className="text-muted shrink-0">
                {new Date(item.created_at).toLocaleDateString("fr-FR")}
              </time>
            </Link>
          </li>
        ))}
      </ul>
      {cases && cases.length < total && (
        <button onClick={() => load(cases.length)} className="btn">Afficher la suite</button>
      )}
    </main>
  );
}
