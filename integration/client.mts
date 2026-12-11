/** Minimal Node 22+ client for the current local EvidenceGuard API. */
export interface EvidenceInputs {
  resume: string;
  job: string;
  confirmed?: { category: "project" | "academic-project" | "personal-project" | "industry-project" | "employment" | "internship" | "learning" | "none" | "unsure"; example: string }[];
  extraction_token?: string;
}

export interface Evidence {
  id: string;
  quote: string;
  category: string;
  section: string;
  reference: Record<string, unknown>;
}

export interface Requirement {
  id: string;
  text: string;
  status: string;
  reason: string;
  evidence: Evidence[];
  question: string | null;
}

export interface Analysis {
  evidence: Evidence[];
  matches: Requirement[];
  eligibility: Requirement[];
  next_action: string;
}

export interface RewriteRequest extends EvidenceInputs {
  source_id: string;
  draft: string;
  allow_model?: boolean;
}

export interface Verification {
  verdict: "SUPPORTED" | "CONTRADICTED" | "INSUFFICIENT EVIDENCE" | "UNCERTAIN";
  state: string;
  reason: string;
  approval_token?: string;
}

export class ApiError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function evidenceGuard(base: string, timeoutMs = 20000, request = fetch) {
  async function post<T>(path: string, body: object): Promise<T> {
    const response = await request(new URL(path, base), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body), signal: AbortSignal.timeout(timeoutMs),
    });
    if (!response.ok) {
      throw new ApiError(response.status, `EvidenceGuard returned HTTP ${response.status}`);
    }
    return await response.json() as T;
  }

  return {
    analyze: (input: EvidenceInputs) => post<Analysis>("/api/analyze", input),
    verify: (input: RewriteRequest) => post<Verification>("/api/verify", input),
    approve: (review: RewriteRequest, token: string) =>
      post<{ text: string }>("/api/approve", { review, token }),
  };
}
