import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import SequencesPage from "@/app/sequences/page";

vi.mock("@/lib/api/sequences", () => ({
  listSequences: vi.fn().mockResolvedValue({
    items: [
      {
        id: "t1",
        name: "Cold Outreach v1",
        description: "3-step cold outreach sequence",
        is_active: true,
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
      },
    ],
    total: 1,
    limit: 50,
    offset: 0,
  }),
  listEnrollments: vi.fn().mockResolvedValue({
    items: [
      {
        id: "e1",
        lead_id: "l1",
        template_id: "t1",
        current_step_order: 1,
        status: "active",
        last_step_completed_at: null,
        next_run_at: "2024-01-05T09:00:00Z",
        stopped_reason: null,
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
      },
    ],
    total: 1,
    limit: 50,
    offset: 0,
  }),
}));

describe("SequencesPage", () => {
  it("shows templates by default", async () => {
    render(<SequencesPage />);
    await waitFor(() => {
      expect(screen.getByText("Cold Outreach v1")).toBeInTheDocument();
    });
  });

  it("shows active badge for active templates", async () => {
    render(<SequencesPage />);
    await waitFor(() => {
      expect(screen.getByText("active")).toBeInTheDocument();
    });
  });

  it("switches to enrollments tab", async () => {
    const user = userEvent.setup();
    render(<SequencesPage />);
    await waitFor(() => screen.getByText("enrollments"));
    await user.click(screen.getByText("enrollments"));
    await waitFor(() => {
      expect(screen.getByText("l1")).toBeInTheDocument();
    });
  });
});
