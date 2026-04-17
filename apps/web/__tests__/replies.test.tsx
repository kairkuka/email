import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import RepliesPage from "@/app/replies/page";

vi.mock("@/lib/api/replies", () => ({
  listReplies: vi.fn().mockResolvedValue({
    items: [
      {
        id: "r1",
        lead_id: "l1",
        provider: "outlook",
        provider_message_id: "msg1",
        provider_thread_id: null,
        subject: "Re: Investment opportunity",
        body_snapshot: "Thanks for reaching out! I am interested.",
        from_email: "investor@fund.com",
        from_name: "John Investor",
        classification: "interested",
        sent_at: "2024-01-02T10:00:00Z",
        created_at: "2024-01-02T10:00:00Z",
        updated_at: "2024-01-02T10:00:00Z",
      },
      {
        id: "r2",
        lead_id: "l2",
        provider: "outlook",
        provider_message_id: "msg2",
        provider_thread_id: null,
        subject: "No thanks",
        body_snapshot: "Not interested at this time.",
        from_email: "other@fund.com",
        from_name: null,
        classification: null,
        sent_at: null,
        created_at: "2024-01-03T10:00:00Z",
        updated_at: "2024-01-03T10:00:00Z",
      },
    ],
    total: 2,
    limit: 50,
    offset: 0,
  }),
}));

describe("RepliesPage", () => {
  it("shows loading initially", () => {
    render(<RepliesPage />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("renders reply subjects", async () => {
    render(<RepliesPage />);
    await waitFor(() => {
      expect(screen.getByText("Re: Investment opportunity")).toBeInTheDocument();
      expect(screen.getByText("No thanks")).toBeInTheDocument();
    });
  });

  it("shows classification badge for classified replies", async () => {
    render(<RepliesPage />);
    await waitFor(() => {
      expect(screen.getByText("interested")).toBeInTheDocument();
    });
  });

  it("shows Unclassified badge for unclassified replies", async () => {
    render(<RepliesPage />);
    await waitFor(() => {
      expect(screen.getByText("Unclassified")).toBeInTheDocument();
    });
  });

  it("expands body on Expand click", async () => {
    const user = userEvent.setup();
    render(<RepliesPage />);
    await waitFor(() => screen.getAllByText("Expand"));
    await user.click(screen.getAllByText("Expand")[0]);
    expect(screen.getByText("Thanks for reaching out! I am interested.")).toBeInTheDocument();
  });
});
