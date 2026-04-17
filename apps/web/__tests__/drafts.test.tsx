import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import DraftsPage from "@/app/drafts/page";
import * as draftsApi from "@/lib/api/drafts";

vi.mock("@/lib/api/drafts", () => ({
  listDrafts: vi.fn().mockResolvedValue({
    items: [
      {
        id: "d1",
        lead_id: "l1",
        subject: "Investment opportunity",
        body: "Dear investor, I wanted to reach out...",
        variant: null,
        approval_status: "pending",
        sequence_state_id: null,
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
      },
    ],
    total: 1,
    limit: 50,
    offset: 0,
  }),
  sendDraft: vi.fn().mockResolvedValue({ draft_id: "d1", provider_message_id: "msg1", sent_at: new Date().toISOString(), status: "sent" }),
}));

describe("DraftsPage", () => {
  it("shows loading initially", () => {
    render(<DraftsPage />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("renders draft subject", async () => {
    render(<DraftsPage />);
    await waitFor(() => {
      expect(screen.getByText("Investment opportunity")).toBeInTheDocument();
    });
  });

  it("renders Send button for pending drafts", async () => {
    render(<DraftsPage />);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Send" })).toBeInTheDocument();
    });
  });

  it("calls sendDraft on Send click", async () => {
    const user = userEvent.setup();
    render(<DraftsPage />);
    await waitFor(() => screen.getByRole("button", { name: "Send" }));
    await user.click(screen.getByRole("button", { name: "Send" }));
    await waitFor(() => {
      expect(draftsApi.sendDraft).toHaveBeenCalledWith("d1");
    });
  });
});
