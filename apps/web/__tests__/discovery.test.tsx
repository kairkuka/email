import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import DiscoveryPage from "@/app/discovery/page";

vi.mock("@/lib/api/discovery", () => ({
  listDiscoverySearches: vi.fn().mockResolvedValue({
    items: [
      {
        id: "s1",
        query_name: "Fintech seed US",
        campaign_id: null,
        region: "us",
        country: null,
        thesis: null,
        stage: null,
        source_type: "linkedin",
        status: "completed",
        result_count: 12,
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
      },
    ],
    total: 1,
    limit: 50,
    offset: 0,
  }),
  listDiscoverySources: vi.fn().mockResolvedValue([
    { source_type: "linkedin", display_name: "LinkedIn", description: "LinkedIn search", active: true },
  ]),
  createDiscoverySearch: vi.fn().mockResolvedValue({}),
  runDiscoverySearch: vi.fn().mockResolvedValue({ search_id: "s1", status: "running", new_results: 0, duplicate_results: 0, total_results: 0 }),
}));

describe("DiscoveryPage", () => {
  it("shows loading initially", () => {
    render(<DiscoveryPage />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("renders search query name", async () => {
    render(<DiscoveryPage />);
    await waitFor(() => {
      expect(screen.getByText("Fintech seed US")).toBeInTheDocument();
    });
  });

  it("renders source type", async () => {
    render(<DiscoveryPage />);
    await waitFor(() => {
      expect(screen.getByText("linkedin")).toBeInTheDocument();
    });
  });

  it("renders status badge", async () => {
    render(<DiscoveryPage />);
    await waitFor(() => {
      expect(screen.getByText("completed")).toBeInTheDocument();
    });
  });
});
