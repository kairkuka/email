import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import LeadsPage from "@/app/leads/page";

vi.mock("@/lib/api/leads", () => ({
  listLeads: vi.fn().mockResolvedValue({
    items: [
      {
        id: "l1",
        campaign_id: "c1",
        investor_id: "i1",
        fit_score: 85,
        fit_reason: null,
        status: "new",
        owner: null,
        last_contact_at: null,
        next_followup_at: null,
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
        campaign: { id: "c1", name: "US Seed" },
        investor: { id: "i1", investor_name: "Acme Ventures", person_name: "Jane Doe", contact_email: null },
      },
    ],
    total: 1,
    limit: 50,
    offset: 0,
  }),
  scoreLead: vi.fn().mockResolvedValue({}),
  previewDraft: vi.fn().mockResolvedValue({ subject: "Hi", body: "Hello", region_key: "us", playbook_id: null, playbook_display_name: null, tone: null, opening_style: null, cta_style: null }),
  generateDraft: vi.fn().mockResolvedValue({}),
}));

describe("LeadsPage", () => {
  it("shows loading spinner initially", () => {
    render(<LeadsPage />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("shows lead investor name after load", async () => {
    render(<LeadsPage />);
    await waitFor(() => {
      expect(screen.getByText("Jane Doe")).toBeInTheDocument();
    });
  });

  it("shows campaign name", async () => {
    render(<LeadsPage />);
    await waitFor(() => {
      expect(screen.getByText("US Seed")).toBeInTheDocument();
    });
  });

  it("renders action buttons", async () => {
    render(<LeadsPage />);
    await waitFor(() => {
      expect(screen.getByText("Score")).toBeInTheDocument();
      expect(screen.getByText("Preview Draft")).toBeInTheDocument();
      expect(screen.getByText("Generate Draft")).toBeInTheDocument();
    });
  });
});
