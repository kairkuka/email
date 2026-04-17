// Shared types mirroring the backend Pydantic schemas.

export type Page<T> = {
  items: T[];
  total: number;
  limit: number;
  offset: number;
};

// ------------------------------------------------------------------
// Campaigns
// ------------------------------------------------------------------

export type CampaignRead = {
  id: string;
  name: string;
  region: string | null;
  country: string | null;
  stage: string | null;
  thesis: string | null;
  status: string;
  send_cap_daily: number;
  created_at: string;
  updated_at: string;
};

export type CampaignCreate = {
  name: string;
  region?: string | null;
  country?: string | null;
  stage?: string | null;
  thesis?: string | null;
  status?: string;
  send_cap_daily?: number;
};

// ------------------------------------------------------------------
// Investors / Leads
// ------------------------------------------------------------------

export type CampaignRef = { id: string; name: string };

export type InvestorRef = {
  id: string;
  investor_name: string;
  person_name: string | null;
  contact_email: string | null;
};

export type LeadRead = {
  id: string;
  campaign_id: string;
  investor_id: string;
  fit_score: number | null;
  fit_reason: string | null;
  status: string;
  owner: string | null;
  last_contact_at: string | null;
  next_followup_at: string | null;
  created_at: string;
  updated_at: string;
  campaign: CampaignRef | null;
  investor: InvestorRef | null;
};

export type NextActionSuggestion = {
  action_type: string;
  suggested_status: string;
  reason: string;
};

export type LeadDetailRead = LeadRead & {
  region_key: string | null;
  draft_count: number;
  outbound_count: number;
  inbound_count: number;
  active_sequence_state_id: string | null;
  latest_next_action: NextActionSuggestion | null;
};

export type PreviewDraftResponse = {
  subject: string;
  body: string;
  region_key: string | null;
  playbook_id: string | null;
  playbook_display_name: string | null;
  tone: string | null;
  opening_style: string | null;
  cta_style: string | null;
};

// ------------------------------------------------------------------
// Drafts
// ------------------------------------------------------------------

export type DraftRead = {
  id: string;
  lead_id: string;
  subject: string | null;
  body: string | null;
  variant: string | null;
  approval_status: string;
  sequence_state_id: string | null;
  created_at: string;
  updated_at: string;
};

export type DraftUpdate = {
  subject?: string | null;
  body?: string | null;
  variant?: string | null;
  approval_status?: string | null;
};

export type SendResponse = {
  draft_id: string;
  provider_message_id: string | null;
  sent_at: string | null;
  status: string;
};

// ------------------------------------------------------------------
// Replies
// ------------------------------------------------------------------

export type LeadRef = { id: string; status: string };

export type ReplyRead = {
  id: string;
  lead_id: string | null;
  provider: string;
  provider_message_id: string | null;
  provider_thread_id: string | null;
  subject: string | null;
  body_snapshot: string | null;
  from_email: string | null;
  from_name: string | null;
  classification: string | null;
  sent_at: string | null;
  created_at: string;
  updated_at: string;
};

export type ReplyDetailRead = ReplyRead & {
  lead: LeadRef | null;
  next_action: NextActionSuggestion | null;
};

// ------------------------------------------------------------------
// Sequences
// ------------------------------------------------------------------

export type SequenceTemplateRead = {
  id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type LeadSequenceStateRead = {
  id: string;
  lead_id: string;
  template_id: string;
  current_step_order: number;
  status: string;
  last_step_completed_at: string | null;
  next_run_at: string | null;
  stopped_reason: string | null;
  created_at: string;
  updated_at: string;
};

// ------------------------------------------------------------------
// Discovery
// ------------------------------------------------------------------

export type DiscoverySearchRead = {
  id: string;
  query_name: string;
  campaign_id: string | null;
  region: string | null;
  country: string | null;
  thesis: string | null;
  stage: string | null;
  source_type: string;
  status: string;
  result_count: number;
  created_at: string;
  updated_at: string;
};

export type DiscoverySearchCreate = {
  query_name: string;
  campaign_id?: string | null;
  region?: string | null;
  country?: string | null;
  thesis?: string | null;
  stage?: string | null;
  source_type?: string;
};

export type DiscoveryResultRead = {
  id: string;
  search_id: string;
  external_id: string | null;
  investor_name: string;
  person_name: string | null;
  role: string | null;
  website: string | null;
  linkedin_url: string | null;
  country: string | null;
  region: string | null;
  stage_focus: string | null;
  thesis_tags: string[] | null;
  contact_email: string | null;
  contact_confidence: string | null;
  source: string | null;
  source_url: string | null;
  notes: string | null;
  raw_payload_json: Record<string, unknown> | null;
  review_status: string;
  created_at: string;
  updated_at: string;
};

export type DiscoveryRunResponse = {
  search_id: string;
  status: string;
  new_results: number;
  duplicate_results: number;
  total_results: number;
};

export type DiscoveryPromoteResponse = {
  result_id: string;
  investor_status: string;
  investor_id: string | null;
  lead_status: string | null;
  lead_id: string | null;
  campaign_id: string | null;
};

export type DiscoverySourceInfo = {
  source_type: string;
  display_name: string;
  description: string;
  active: boolean;
};
