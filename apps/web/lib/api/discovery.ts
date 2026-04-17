import { apiFetch } from "./base";
import type {
  DiscoveryPromoteResponse,
  DiscoveryResultRead,
  DiscoveryRunResponse,
  DiscoverySearchCreate,
  DiscoverySearchRead,
  DiscoverySourceInfo,
  Page,
} from "./types";

export function listDiscoverySources(): Promise<DiscoverySourceInfo[]> {
  return apiFetch("/api/v1/discovery/sources");
}

export function listDiscoverySearches(params?: {
  campaign_id?: string;
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<Page<DiscoverySearchRead>> {
  const q = new URLSearchParams();
  if (params?.campaign_id) q.set("campaign_id", params.campaign_id);
  if (params?.status) q.set("status", params.status);
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(`/api/v1/discovery/searches${qs ? `?${qs}` : ""}`);
}

export function createDiscoverySearch(
  body: DiscoverySearchCreate
): Promise<DiscoverySearchRead> {
  return apiFetch("/api/v1/discovery/searches", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function runDiscoverySearch(
  searchId: string
): Promise<DiscoveryRunResponse> {
  return apiFetch(`/api/v1/discovery/searches/${searchId}/run`, {
    method: "POST",
  });
}

export function listDiscoveryResults(
  searchId: string,
  params?: {
    review_status?: string;
    country?: string;
    region?: string;
    limit?: number;
    offset?: number;
  }
): Promise<Page<DiscoveryResultRead>> {
  const q = new URLSearchParams();
  if (params?.review_status) q.set("review_status", params.review_status);
  if (params?.country) q.set("country", params.country);
  if (params?.region) q.set("region", params.region);
  if (params?.limit != null) q.set("limit", String(params.limit));
  if (params?.offset != null) q.set("offset", String(params.offset));
  const qs = q.toString();
  return apiFetch(
    `/api/v1/discovery/searches/${searchId}/results${qs ? `?${qs}` : ""}`
  );
}

export function updateDiscoveryResult(
  resultId: string,
  body: { review_status?: string; notes?: string }
): Promise<DiscoveryResultRead> {
  return apiFetch(`/api/v1/discovery/results/${resultId}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function promoteDiscoveryResult(
  resultId: string
): Promise<DiscoveryPromoteResponse> {
  return apiFetch(`/api/v1/discovery/results/${resultId}/promote`, {
    method: "POST",
  });
}
