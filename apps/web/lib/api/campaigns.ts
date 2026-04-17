import { apiFetch } from "./base";
import type { CampaignCreate, CampaignRead, Page } from "./types";

export function listCampaigns(params?: {
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<Page<CampaignRead>> {
  const q = new URLSearchParams();
  if (params?.status) q.set("status", params.status);
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(`/api/v1/campaigns${qs ? `?${qs}` : ""}`);
}

export function createCampaign(body: CampaignCreate): Promise<CampaignRead> {
  return apiFetch("/api/v1/campaigns", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function getCampaign(id: string): Promise<CampaignRead> {
  return apiFetch(`/api/v1/campaigns/${id}`);
}
