import { apiFetch } from "./base";
import type {
  LeadSequenceStateRead,
  Page,
  SequenceTemplateRead,
} from "./types";

export function listSequences(params?: {
  is_active?: boolean;
  limit?: number;
  offset?: number;
}): Promise<Page<SequenceTemplateRead>> {
  const q = new URLSearchParams();
  if (params?.is_active != null) q.set("is_active", String(params.is_active));
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(`/api/v1/sequences${qs ? `?${qs}` : ""}`);
}

export function listEnrollments(params?: {
  lead_id?: string;
  template_id?: string;
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<Page<LeadSequenceStateRead>> {
  const q = new URLSearchParams();
  if (params?.lead_id) q.set("lead_id", params.lead_id);
  if (params?.template_id) q.set("template_id", params.template_id);
  if (params?.status) q.set("status", params.status);
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(`/api/v1/lead-sequences${qs ? `?${qs}` : ""}`);
}
