import { apiFetch } from "./base";
import type { Page, ReplyDetailRead, ReplyRead } from "./types";

export function listReplies(params?: {
  lead_id?: string;
  classification?: string;
  matched?: boolean;
  limit?: number;
  offset?: number;
}): Promise<Page<ReplyRead>> {
  const q = new URLSearchParams();
  if (params?.lead_id) q.set("lead_id", params.lead_id);
  if (params?.classification) q.set("classification", params.classification);
  if (params?.matched != null) q.set("matched", String(params.matched));
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(`/api/v1/replies${qs ? `?${qs}` : ""}`);
}

export function getReply(id: string): Promise<ReplyDetailRead> {
  return apiFetch(`/api/v1/replies/${id}`);
}
