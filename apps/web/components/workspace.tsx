"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Inspector } from "@/components/inspector";
import { KnowledgeView } from "@/components/knowledge-view";
import {
  ApiError,
  api,
  ENTITY_TYPES,
  messageOf,
  type Case,
  type CaseGraph,
  type Entity,
  type Me,
  type Relation,
} from "@/lib/api";

// Sigma a besoin de WebGL : pas de rendu côté serveur.
const GraphView = dynamic(() => import("@/components/graph-view").then((m) => m.GraphView), {
  ssr: false,
});

/** Spirale de Fibonacci : chaque nouvelle entité tombe à un endroit libre. */
function freePosition(index: number) {
  const angle = index * 2.399963;
  const radius = 10 * Math.sqrt(index);
  return { x: radius * Math.cos(angle), y: radius * Math.sin(angle) };
}

export function Workspace({ caseId }: { caseId: string }) {
  const [me, setMe] = useState<Me>();
  const [info, setInfo] = useState<Case>();
  const [graph, setGraph] = useState<CaseGraph>();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [error, setError] = useState("");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [pane, setPane] = useState<"graph" | "brain">("graph");
  const base = `/cases/${caseId}`;

  const reload = useCallback(async () => setGraph(await api<CaseGraph>(`${base}/graph`)), [base]);

  /** Exécute une action, affiche l'erreur, et recharge si un autre utilisateur a modifié l'élément. */
  const run = useCallback(
    async (action: () => Promise<void>) => {
      try {
        await action();
        setError("");
      } catch (cause) {
        setError(messageOf(cause));
        if (cause instanceof ApiError && cause.status === 409) await reload().catch(() => {});
      }
    },
    [reload],
  );

  useEffect(() => {
    void run(async () => {
      const [user, details] = await Promise.all([api<Me>("/auth/me"), api<Case>(base), reload()]);
      setMe(user);
      setInfo(details);
    });
  }, [base, reload, run]);

  useEffect(() => {
    document.documentElement.style.colorScheme = theme;
  }, [theme]);

  if (!me || !info || !graph) {
    return (
      <main className="space-y-4 p-8">
        {error ? <p role="alert" className="text-pink">{error}</p> : <p className="text-muted">Chargement…</p>}
        <Link href="/" className="text-lavender underline">Retour aux dossiers</Link>
      </main>
    );
  }

  const editable = me.role !== "viewer";
  const entity = graph.entities.find(({ id }) => id === selectedId);
  const relation = graph.relations.find(({ id }) => id === selectedId);
  const selected = entity ?? relation;
  const selectedPath = `${base}/${entity ? "entities" : "relations"}/${selectedId}`;
  const needle = filter.trim().toLowerCase();
  const visible = graph.entities.filter(({ label }) => label.toLowerCase().includes(needle));

  function submit(event: FormEvent<HTMLFormElement>, action: (form: FormData) => Promise<void>) {
    event.preventDefault();
    const element = event.currentTarget;
    void run(async () => {
      await action(new FormData(element));
      element.reset();
    });
  }

  const addEntity = async (form: FormData) => {
    const created = await api<Entity>(`${base}/entities`, "POST", {
      label: form.get("label"),
      type: form.get("type"),
      ...freePosition(graph.entities.length),
    });
    await reload();
    setSelectedId(created.id);
  };

  const addSource = async (form: FormData) => {
    await api(`${base}/sources`, "POST", {
      title: form.get("title"),
      url: form.get("url") || null,
      acquired_at: new Date().toISOString(),
    });
    await reload();
  };

  const move = (id: string, x: number, y: number) =>
    void run(async () => {
      const version = graph.entities.find((item) => item.id === id)!.version;
      const moved = await api<Entity>(`${base}/entities/${id}`, "PATCH", { version, x, y });
      setGraph((current) => current && {
        ...current,
        entities: current.entities.map((item) => (item.id === id ? moved : item)),
      });
    });

  return (
    <div className="flex min-h-dvh flex-col md:h-dvh">
      <header className="border-line flex items-center gap-4 border-b px-4 py-3">
        <Link href="/" className="text-muted hover:text-ink">Dossiers</Link>
        <h1 className="min-w-0 flex-1 truncate font-semibold">{info.title}</h1>
        <div className="flex gap-2">
          <button onClick={() => setPane("graph")} aria-pressed={pane === "graph"} className="btn aria-pressed:border-sage">
            Graphe
          </button>
          <button onClick={() => setPane("brain")} aria-pressed={pane === "brain"} className="btn aria-pressed:border-sage">
            Cerveau
          </button>
        </div>
        <button onClick={() => setTheme(theme === "dark" ? "light" : "dark")} className="btn">
          {theme === "dark" ? "Thème clair" : "Thème sombre"}
        </button>
      </header>
      {error && <p role="alert" className="text-pink border-line border-b px-4 py-2">{error}</p>}

      {pane === "brain" ? (
        <KnowledgeView
          caseId={caseId}
          editable={editable}
          selectedEntityId={entity?.id ?? null}
          onSelectEntity={setSelectedId}
        />
      ) : (
      <div className="grid flex-1 md:min-h-0 md:grid-cols-[17rem_1fr_20rem]">
        <aside className="border-line space-y-5 overflow-y-auto border-r p-4" aria-label="Entités et sources">
          {editable && (
            <form onSubmit={(event) => submit(event, addEntity)} className="space-y-2">
              <h2 className="font-semibold">Nouvelle entité</h2>
              <input name="label" required maxLength={300} aria-label="Nom" placeholder="Nom" className="field" />
              <select name="type" aria-label="Type" className="field">
                {Object.entries(ENTITY_TYPES).map(([type, { label }]) => (
                  <option key={type} value={type}>{label}</option>
                ))}
              </select>
              <button className="btn btn-primary w-full">Ajouter</button>
            </form>
          )}
          <section className="space-y-2">
            <h2 className="font-semibold">Entités ({graph.entities.length})</h2>
            <input
              type="search"
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
              aria-label="Filtrer les entités"
              placeholder="Filtrer"
              className="field"
            />
            <ul>
              {visible.map(({ id, label, type }) => (
                <li key={id}>
                  <button
                    onClick={() => setSelectedId(id)}
                    aria-pressed={id === selectedId}
                    className="hover:bg-surface aria-pressed:bg-surface flex w-full cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 text-left"
                  >
                    <span
                      aria-hidden
                      className="size-2.5 shrink-0 rounded-full"
                      style={{ background: ENTITY_TYPES[type]?.color ?? "#8c9a90" }}
                    />
                    <span className="truncate">{label}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
          <section className="space-y-2">
            <h2 className="font-semibold">Sources ({graph.sources.length})</h2>
            <ul className="text-muted space-y-1">
              {graph.sources.map(({ id, title }) => <li key={id} className="truncate">{title}</li>)}
            </ul>
            {editable && (
              <form onSubmit={(event) => submit(event, addSource)} className="space-y-2">
                <input name="title" required maxLength={300} aria-label="Titre de la source" placeholder="Titre de la source" className="field" />
                <input name="url" type="url" aria-label="Adresse web de la source" placeholder="https://… (facultatif)" className="field" />
                <button className="btn w-full">Ajouter la source</button>
              </form>
            )}
          </section>
        </aside>

        <main className="relative min-h-96">
          <GraphView
            key={theme}
            data={graph}
            selectedId={selectedId}
            editable={editable}
            onSelect={setSelectedId}
            onMove={move}
          />
          {graph.entities.length === 0 && (
            <p className="text-muted pointer-events-none absolute inset-0 grid place-items-center">
              Ajoutez une première entité pour commencer le graphe.
            </p>
          )}
        </main>

        <aside className="border-line overflow-y-auto border-l p-4" aria-label="Inspecteur">
          {selected ? (
            <Inspector
              key={`${selected.id}:${selected.version}`}
              item={selected}
              entities={graph.entities}
              sources={graph.sources}
              editable={editable}
              onSave={(changes) =>
                run(async () => {
                  await api(selectedPath, "PATCH", { version: selected.version, ...changes });
                  await reload();
                })
              }
              onDelete={() =>
                run(async () => {
                  await api(selectedPath, "DELETE");
                  setSelectedId(null);
                  await reload();
                })
              }
              onLink={(to_id, type) =>
                run(async () => {
                  const created = await api<Relation>(`${base}/relations`, "POST", {
                    from_id: selected.id,
                    to_id,
                    type,
                  });
                  await reload();
                  setSelectedId(created.id);
                })
              }
              onOpenNote={
                entity?.properties.document_id
                  ? () => setPane("brain")
                  : undefined
              }
            />
          ) : (
            <p className="text-muted">Sélectionnez une entité ou une relation.</p>
          )}
        </aside>
      </div>
      )}
    </div>
  );
}
