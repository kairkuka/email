import { apiFetch } from "./base";
import type {
  DraftRead,
  LeadDetailRead,
  LeadRead,
  Page,
  PreviewDraftResponse,
} from "./types";

export function listLeads(params?: {
  campaign_id?: string;
  investor_id?: string;
  status?: string;
  owner?: string;
  limit?: number;
  offset?: number;
}): Promise<Page<LeadRead>> {
  const q = new URLSearchParams();
  if (params?.campaign_id) q.set("campaign_id", params.campaign_id);
  if (params?.investor_id) q.set("investor_id", params.investor_id);
  if (params?.status) q.set("status", params.status);
  if (params?.owner) q.set("owner", params.owner);
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(`/api/v1/leads${qs ? `?${qs}` : ""}`);
}

export function getLead(id: string): Promise<LeadRead> {
  return apiFetch(`/api/v1/leads/${id}`);
}

export function getLeadDetail(id: string): Promise<LeadDetailRead> {
  return apiFetch(`/api/v1/leads/${id}/detail`);
}

export function scoreLead(id: string): Promise<LeadRead> {
  return apiFetch(`/api/v1/leads/${id}/score`, { method: "POST" });
}

export function previewDraft(id: string): Promise<PreviewDraftResponse> {
  return apiFetch(`/api/v1/leads/${id}/draft-preview`);
}

export function generateDraft(id: string): Promise<DraftRead> {
  return apiFetch(`/api/v1/leads/${id}/generate-draft`, { method: "POST" });
}
