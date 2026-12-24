"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { MarkdownNote } from "@/components/markdown-note";
import {
  api,
  messageOf,
  POLE_LABELS,
  type DocumentPreview,
  type KnowledgeDocument,
  type KnowledgeImport,
  type KnowledgeSummary,
} from "@/lib/api";

interface Props {
  caseId: string;
  editable: boolean;
  selectedEntityId: string | null;
  onSelectEntity: (id: string | null) => void;
}

export function KnowledgeView({ caseId, editable, selectedEntityId, onSelectEntity }: Props) {
  const [summary, setSummary] = useState<KnowledgeSummary>();
  const [items, setItems] = useState<DocumentPreview[]>([]);
  const [total, setTotal] = useState(0);
  const [query, setQuery] = useState("");
  const [pole, setPole] = useState("");
  const [current, setCurrent] = useState<KnowledgeDocument>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const loadSeq = useRef(0);
  const base = `/cases/${caseId}/knowledge`;

  const loadList = useCallback(async () => {
    const seq = ++loadSeq.current;
    const params = new URLSearchParams({ limit: "250" });
    if (query.trim()) params.set("q", query.trim());
    if (pole) params.set("pole", pole);
    const [info, page] = await Promise.all([
      api<KnowledgeSummary>(base),
      api<{ items: DocumentPreview[]; total: number }>(`${base}/documents?${params}`),
    ]);
    if (seq !== loadSeq.current) return;
    setSummary(info);
    setItems(page.items);
    setTotal(page.total);
  }, [base, pole, query]);

  const openDocument = useCallback(
    async (id: string) => {
      const document = await api<KnowledgeDocument>(`${base}/documents/${id}`);
      setCurrent(document);
      onSelectEntity(document.entity_id);
    },
    [base, onSelectEntity],
  );

  useEffect(() => {
    void loadList().catch((cause) => setError(messageOf(cause)));
  }, [loadList]);

  useEffect(() => {
    if (!selectedEntityId) return;
    const match = items.find((item) => item.entity_id === selectedEntityId);
    if (match && match.id !== current?.id) void openDocument(match.id).catch((cause) => setError(messageOf(cause)));
  }, [selectedEntityId, items, current?.id, openDocument]);

  async function importVault() {
    setBusy(true);
    try {
      const result = await api<KnowledgeImport>(`${base}/import`, "POST");
      setError("");
      await loadList();
      setCurrent(undefined);
      if (result.documents === 0) setError("Le coffre ne contient aucun fichier texte importable.");
    } catch (cause) {
      setError(messageOf(cause));
    } finally {
      setBusy(false);
    }
  }

  async function openLink(target: string) {
    try {
      const match = await api<DocumentPreview>(`${base}/resolve?target=${encodeURIComponent(target)}`);
      setError("");
      await openDocument(match.id);
    } catch (cause) {
      setError(messageOf(cause));
    }
  }

  return (
    <div className="grid min-h-0 flex-1 md:grid-cols-[18rem_1fr]">
      <aside className="border-line space-y-4 overflow-y-auto border-r p-4" aria-label="Notes du coffre">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-semibold">Cerveau</h2>
          {editable && (
            <button onClick={() => void importVault()} disabled={busy} className="btn">
              {busy ? "Import…" : "Importer"}
            </button>
          )}
        </div>
        {summary && (
          <p className="text-muted text-xs">
            {summary.notes} notes, {summary.annexes} annexes
          </p>
        )}
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          aria-label="Rechercher dans le coffre"
          placeholder="Rechercher une note"
          className="field"
        />
        <select value={pole} onChange={(event) => setPole(event.target.value)} aria-label="Filtrer par pôle" className="field">
          <option value="">Tous les pôles</option>
          {Object.entries(summary?.poles ?? {}).map(([key, count]) => (
            <option key={key} value={key}>
              {POLE_LABELS[key] ?? key} ({count})
            </option>
          ))}
        </select>
        {error && <p role="alert" className="text-pink">{error}</p>}
        {!summary && !error && <p className="text-muted">Chargement…</p>}
        {summary?.documents === 0 && (
          <p className="text-muted">Aucune connaissance importée. Importez le coffre Obsidian pour remplir ce dossier.</p>
        )}
        {summary && summary.documents > 0 && items.length === 0 && (
          <p className="text-muted">Aucune note ne correspond.</p>
        )}
        <ul className="space-y-1">
          {items.map((item) => (
            <li key={item.id}>
              <button
                onClick={() => void openDocument(item.id).catch((cause) => setError(messageOf(cause)))}
                aria-pressed={item.id === current?.id}
                className="hover:bg-surface aria-pressed:bg-surface w-full cursor-pointer rounded-md px-2 py-1.5 text-left"
              >
                <span className="block truncate font-medium">{item.title}</span>
                <span className="text-muted block truncate text-xs">{item.path}</span>
              </button>
            </li>
          ))}
        </ul>
        {total > items.length && <p className="text-muted text-xs">{total} résultats, affinez la recherche.</p>}
      </aside>
      <section className="overflow-y-auto p-5" aria-label="Lecture de la note">
        {current ? (
          <div className="mx-auto max-w-3xl space-y-4">
            <header className="space-y-1">
              <p className="text-muted text-xs">{current.path}</p>
              <h2 className="text-lg font-semibold">{current.title}</h2>
              <p className="text-muted text-xs">
                {POLE_LABELS[current.pole] ?? current.pole} · {current.kind === "note" ? "Note" : "Annexe"}
                {current.tags.length > 0 && ` · ${current.tags.join(", ")}`}
              </p>
            </header>
            {current.kind === "note" ? (
              <MarkdownNote body={current.body} onOpenLink={(target) => void openLink(target)} />
            ) : (
              <pre className="border-line bg-surface overflow-x-auto rounded-md border p-3 text-xs whitespace-pre-wrap">
                {current.body}
              </pre>
            )}
            <Linked title="Notes citées" ids={current.outgoing} onOpen={openDocument} base={base} />
            <Linked title="Notes qui citent celle-ci" ids={current.incoming} onOpen={openDocument} base={base} />
          </div>
        ) : (
          <p className="text-muted">Sélectionnez une note pour la lire. Les liens wiki ouvrent la note cible.</p>
        )}
      </section>
    </div>
  );
}

function Linked({
  title,
  ids,
  onOpen,
  base,
}: {
  title: string;
  ids: string[];
  onOpen: (id: string) => Promise<void>;
  base: string;
}) {
  const [labels, setLabels] = useState<Record<string, string>>({});
  useEffect(() => {
    if (ids.length === 0) return;
    void Promise.all(ids.map((id) => api<KnowledgeDocument>(`${base}/documents/${id}`))).then((docs) => {
      setLabels(Object.fromEntries(docs.map((doc) => [doc.id, doc.title])));
    });
  }, [ids, base]);
  if (ids.length === 0) return null;
  return (
    <section className="border-line space-y-2 border-t pt-4">
      <h3 className="font-semibold">{title}</h3>
      <ul className="space-y-1">
        {ids.map((id) => (
          <li key={id}>
            <button onClick={() => void onOpen(id)} className="text-lavender cursor-pointer underline">
              {labels[id] ?? "Note liée"}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
