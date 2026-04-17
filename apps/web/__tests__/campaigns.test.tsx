import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import CampaignsPage from "@/app/campaigns/page";

vi.mock("@/lib/api/campaigns", () => ({
  listCampaigns: vi.fn().mockResolvedValue({
    items: [
      {
        id: "c1",
        name: "US Seed Campaign",
        region: "us",
        country: null,
        stage: "seed",
        thesis: null,
        status: "active",
        send_cap_daily: 10,
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
      },
    ],
    total: 1,
    limit: 50,
    offset: 0,
  }),
  createCampaign: vi.fn().mockResolvedValue({ id: "c1", name: "US Seed Campaign", region: "us", country: null, stage: "seed", thesis: null, status: "active", send_cap_daily: 10, created_at: "2024-01-01T00:00:00Z", updated_at: "2024-01-01T00:00:00Z" }),
}));

describe("CampaignsPage", () => {
  it("shows loading state initially", () => {
    render(<CampaignsPage />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("renders campaign list after load", async () => {
    render(<CampaignsPage />);
    await waitFor(() => {
      expect(screen.getByText("US Seed Campaign")).toBeInTheDocument();
    });
  });

  it("shows campaign status badge", async () => {
    render(<CampaignsPage />);
    await waitFor(() => {
      expect(screen.getByText("active")).toBeInTheDocument();
    });
  });

  it("opens create form on button click", async () => {
    const user = userEvent.setup();
    render(<CampaignsPage />);
    await waitFor(() => screen.getByText("New Campaign"));
    await user.click(screen.getByText("New Campaign"));
    expect(screen.getByText("Create")).toBeInTheDocument();
  });
});
