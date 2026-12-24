export type Role = "owner" | "analyst" | "viewer";
export type Status = "observed" | "reported" | "hypothesis";

export interface Me {
  user_id: string;
  org_id: string;
  email: string;
  role: Role;
}

export interface Case {
  id: string;
  title: string;
  description: string;
  created_at: string;
}

export interface Source {
  id: string;
  title: string;
  url: string | null;
  acquired_at: string;
}

interface Claim {
  id: string;
  type: string;
  status: Status;
  confidence: number;
  source_id: string | null;
  notes: string;
  tags: string[];
  version: number;
}

export interface Entity extends Claim {
  label: string;
  properties: Record<string, string>;
  x: number;
  y: number;
}

export interface Relation extends Claim {
  from_id: string;
  to_id: string;
}

export interface CaseGraph {
  entities: Entity[];
  relations: Relation[];
  sources: Source[];
}

export const STATUS_LABELS: Record<Status, string> = {
  observed: "Observé",
  reported: "Rapporté",
  hypothesis: "Hypothèse",
};

export const ENTITY_TYPES: Record<string, { label: string; color: string }> = {
  person: { label: "Personne", color: "#d98fae" },
  organization: { label: "Organisation", color: "#7fa878" },
  domain: { label: "Domaine", color: "#a186c2" },
  ip_address: { label: "Adresse IP", color: "#6f9fb5" },
  email: { label: "E-mail", color: "#c9a15a" },
  wallet: { label: "Portefeuille", color: "#c57f5b" },
  document: { label: "Document", color: "#8c9a90" },
  location: { label: "Lieu", color: "#5fa394" },
  pole: { label: "Pôle", color: "#e7bdcd" },
  note: { label: "Note", color: "#a9c3a4" },
  annex: { label: "Annexe", color: "#bfaad4" },
};

export const POLE_LABELS: Record<string, string> = {
  home: "Second brain",
  moc: "Cartes thématiques",
  quanty: "Quanty",
  final_boss: "FINAL BOSS",
  fiscalisto: "Fiscalisto / Banquisto",
  analyst_cat: "Analyst Cat",
  coach_meimei: "coach meimei",
};

export interface VaultStatus {
  configured: boolean;
  available: boolean;
  files: number;
}

export interface KnowledgeSummary {
  documents: number;
  notes: number;
  annexes: number;
  poles: Record<string, number>;
}

export interface DocumentPreview {
  id: string;
  path: string;
  title: string;
  pole: string;
  kind: string;
  tags: string[];
  entity_id: string | null;
  preview: string;
  updated_at: string;
}

export interface KnowledgeDocument extends DocumentPreview {
  body: string;
  sha256: string;
  frontmatter: Record<string, unknown>;
  source_id: string | null;
  acquired_at: string;
  outgoing: string[];
  incoming: string[];
}

export interface KnowledgeImport {
  documents: number;
  created: number;
  updated: number;
  unchanged: number;
  entities: number;
  relations: number;
  unresolved_links: number;
  skipped: number;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: {
      "X-Magnolia-Client": "web",
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => {
    throw new ApiError(0, "Serveur injoignable");
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    throw new ApiError(
      response.status,
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? "Certains champs sont invalides"
          : `Erreur du serveur (${response.status})`,
    );
  }
  return data as T;
}

export const messageOf = (error: unknown) =>
  error instanceof Error ? error.message : "Erreur inattendue";
