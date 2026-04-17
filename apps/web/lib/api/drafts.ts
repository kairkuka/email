import { apiFetch } from "./base";
import type { DraftRead, DraftUpdate, Page, SendResponse } from "./types";

export function listDrafts(params?: {
  lead_id?: string;
  approval_status?: string;
  limit?: number;
  offset?: number;
}): Promise<Page<DraftRead>> {
  const q = new URLSearchParams();
  if (params?.lead_id) q.set("lead_id", params.lead_id);
  if (params?.approval_status) q.set("approval_status", params.approval_status);
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(`/api/v1/drafts${qs ? `?${qs}` : ""}`);
}

export function getDraft(id: string): Promise<DraftRead> {
  return apiFetch(`/api/v1/drafts/${id}`);
}

export function updateDraft(id: string, body: DraftUpdate): Promise<DraftRead> {
  return apiFetch(`/api/v1/drafts/${id}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function approveDraft(id: string): Promise<DraftRead> {
  return apiFetch(`/api/v1/drafts/${id}/approve`, { method: "POST" });
}

export function sendDraft(id: string): Promise<SendResponse> {
  return apiFetch(`/api/v1/drafts/${id}/send`, { method: "POST" });
}
