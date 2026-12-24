"use client";

import { useState, type FormEvent } from "react";
import {
  ENTITY_TYPES,
  STATUS_LABELS,
  type Entity,
  type Relation,
  type Source,
  type Status,
} from "@/lib/api";

interface Props {
  item: Entity | Relation;
  entities: Entity[];
  sources: Source[];
  editable: boolean;
  onSave: (changes: Record<string, unknown>) => Promise<void>;
  onDelete: () => Promise<void>;
  onLink: (toId: string, type: string) => Promise<void>;
  onOpenNote?: () => void;
}

/** À monter avec `key={id + version}` : les champs repartent des valeurs enregistrées. */
export function Inspector({ item, entities, sources, editable, onSave, onDelete, onLink, onOpenNote }: Props) {
  const [status, setStatus] = useState<Status>(item.status);
  const [confirming, setConfirming] = useState(false);
  const isEntity = "label" in item;
  const nameOf = (id: string) => entities.find((entity) => entity.id === id)?.label ?? "?";
  const source = sources.find(({ id }) => id === item.source_id);

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void onSave({
      ...(isEntity && { label: form.get("label") }),
      type: form.get("type"),
      status,
      confidence: Number(form.get("confidence")),
      source_id: form.get("source_id") || null,
      notes: form.get("notes"),
      tags: String(form.get("tags")).split(",").map((tag) => tag.trim()).filter(Boolean),
    });
  }

  function link(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void onLink(String(form.get("to")), String(form.get("type")));
  }

  return (
    <div className="space-y-6">
      <form onSubmit={save}>
        <fieldset disabled={!editable} className="space-y-3">
          <legend className="mb-3 font-semibold">
            {isEntity ? "Entité" : `${nameOf(item.from_id)} → ${nameOf(item.to_id)}`}
          </legend>
          {onOpenNote && (
            <button type="button" onClick={onOpenNote} className="btn w-full">
              Ouvrir la note
            </button>
          )}
          {isEntity && (
            <label className="block">
              <span className="label">Nom</span>
              <input name="label" required maxLength={300} defaultValue={item.label} className="field" />
            </label>
          )}
          <label className="block">
            <span className="label">Type</span>
            {isEntity ? (
              <select name="type" defaultValue={item.type} className="field">
                {!(item.type in ENTITY_TYPES) && <option>{item.type}</option>}
                {Object.entries(ENTITY_TYPES).map(([type, { label }]) => (
                  <option key={type} value={type}>{label}</option>
                ))}
              </select>
            ) : (
              <RelationType defaultValue={item.type} />
            )}
          </label>
          <label className="block">
            <span className="label">Statut</span>
            <select
              value={status}
              onChange={(event) => setStatus(event.target.value as Status)}
              className="field"
            >
              {Object.entries(STATUS_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="label">
              Source{status !== "hypothesis" && " (obligatoire pour ce statut)"}
            </span>
            <select
              name="source_id"
              required={status !== "hypothesis"}
              defaultValue={item.source_id ?? ""}
              className="field"
            >
              <option value="">Aucune</option>
              {sources.map(({ id, title }) => (
                <option key={id} value={id}>{title}</option>
              ))}
            </select>
          </label>
          {source && (
            <p className="text-muted text-xs">
              Relevée le {new Date(source.acquired_at).toLocaleString("fr-FR")}
              {source.url && (
                <>
                  {" · "}
                  <a href={source.url} target="_blank" rel="noreferrer" className="text-lavender underline">
                    Ouvrir la source
                  </a>
                </>
              )}
            </p>
          )}
          <label className="block">
            <span className="label">Confiance (0 à 100)</span>
            <input
              name="confidence"
              type="number"
              min={0}
              max={100}
              required
              defaultValue={item.confidence}
              className="field"
            />
          </label>
          <label className="block">
            <span className="label">Étiquettes, séparées par des virgules</span>
            <input name="tags" defaultValue={item.tags.join(", ")} className="field" />
          </label>
          <label className="block">
            <span className="label">Notes</span>
            <textarea name="notes" rows={4} maxLength={20000} defaultValue={item.notes} className="field" />
          </label>
          {editable && (
            <div className="flex gap-2">
              <button className="btn btn-primary">Enregistrer</button>
              <button
                type="button"
                onClick={() => (confirming ? void onDelete() : setConfirming(true))}
                onBlur={() => setConfirming(false)}
                className="btn text-pink"
              >
                {confirming ? "Confirmer la suppression" : "Supprimer"}
              </button>
            </div>
          )}
        </fieldset>
      </form>

      {isEntity && editable && entities.length > 1 && (
        <form onSubmit={link} className="border-line space-y-3 border-t pt-4">
          <h3 className="font-semibold">Relier à</h3>
          <select name="to" aria-label="Entité à relier" className="field">
            {entities.filter(({ id }) => id !== item.id).map(({ id, label }) => (
              <option key={id} value={id}>{label}</option>
            ))}
          </select>
          <RelationType defaultValue="lie_a" />
          <button className="btn">Créer la relation</button>
        </form>
      )}
    </div>
  );
}

function RelationType({ defaultValue }: { defaultValue: string }) {
  return (
    <input
      name="type"
      required
      pattern="[a-z][a-z0-9_]{0,63}"
      title="Minuscules sans accent, chiffres et _ (ex. travaille_pour)"
      aria-label="Type de relation"
      defaultValue={defaultValue}
      className="field"
    />
  );
}
