import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { Nav } from "@/components/Nav";

describe("Nav", () => {
  it("renders all nav links", () => {
    render(<Nav />);
    expect(screen.getByTestId("main-nav")).toBeInTheDocument();
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(screen.getByText("Campaigns")).toBeInTheDocument();
    expect(screen.getByText("Leads")).toBeInTheDocument();
    expect(screen.getByText("Discovery")).toBeInTheDocument();
    expect(screen.getByText("Drafts")).toBeInTheDocument();
    expect(screen.getByText("Replies")).toBeInTheDocument();
    expect(screen.getByText("Sequences")).toBeInTheDocument();
  });

  it("renders brand link", () => {
    render(<Nav />);
    expect(screen.getByText("Outreach CRM")).toBeInTheDocument();
  });

  it("highlights the active link for /", () => {
    render(<Nav />);
    const dashboardLink = screen.getByText("Dashboard").closest("a");
    expect(dashboardLink?.className).toContain("bg-gray-100");
  });
});
