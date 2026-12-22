import type {
  CellQResponse,
  HealthResponse,
  SolveResponse,
  TraceResponse,
} from "./types";

const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.error) message = String(errBody.error);
    } catch {
      // ignore non-json errors
    }
    throw new Error(message);
  }
  return (await res.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/health");
}

export function solveConfiguration(
  r1: number,
  r2: number,
  includePi = true
): Promise<SolveResponse> {
  return requestJson<SolveResponse>("/api/solve", {
    method: "POST",
    body: JSON.stringify({ r1, r2, include_pi: includePi }),
  });
}

export function fetchValueIterationTrace(
  r1: number,
  r2: number
): Promise<TraceResponse> {
  return requestJson<TraceResponse>("/api/value-iteration/trace", {
    method: "POST",
    body: JSON.stringify({ r1, r2 }),
  });
}

export function inspectCellQ(
  r1: number,
  r2: number,
  row: number,
  col: number,
  values: number[][]
): Promise<CellQResponse> {
  return requestJson<CellQResponse>("/api/inspect-cell", {
    method: "POST",
    body: JSON.stringify({ r1, r2, row, col, values }),
  });
}
