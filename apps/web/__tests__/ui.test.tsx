import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { Spinner } from "@/components/ui/Spinner";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Badge } from "@/components/ui/Badge";
import { PageHeader } from "@/components/ui/PageHeader";

describe("Spinner", () => {
  it("renders loading indicator", () => {
    render(<Spinner />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });
});

describe("EmptyState", () => {
  it("renders default message", () => {
    render(<EmptyState />);
    expect(screen.getByText("No items found.")).toBeInTheDocument();
  });

  it("renders custom message", () => {
    render(<EmptyState message="Nothing here." />);
    expect(screen.getByText("Nothing here.")).toBeInTheDocument();
  });
});

describe("ErrorBanner", () => {
  it("renders error message", () => {
    render(<ErrorBanner message="Something went wrong" />);
    expect(screen.getByText(/Something went wrong/)).toBeInTheDocument();
  });

  it("renders retry button when onRetry provided", () => {
    render(<ErrorBanner message="Error" onRetry={() => {}} />);
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });

  it("hides retry button when no onRetry", () => {
    render(<ErrorBanner message="Error" />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});

describe("Badge", () => {
  it("renders the value as label by default", () => {
    render(<Badge value="active" />);
    expect(screen.getByText("active")).toBeInTheDocument();
  });

  it("renders custom label", () => {
    render(<Badge value="active" label="Active" />);
    expect(screen.getByText("Active")).toBeInTheDocument();
  });

  it("applies correct color for known status", () => {
    render(<Badge value="replied" />);
    const el = screen.getByText("replied");
    expect(el.className).toContain("green");
  });

  it("applies fallback for unknown status", () => {
    render(<Badge value="unknown_xyz" />);
    const el = screen.getByText("unknown_xyz");
    expect(el.className).toContain("gray");
  });
});

describe("PageHeader", () => {
  it("renders title", () => {
    render(<PageHeader title="My Page" />);
    expect(screen.getByText("My Page")).toBeInTheDocument();
  });

  it("renders subtitle when provided", () => {
    render(<PageHeader title="My Page" subtitle="5 items" />);
    expect(screen.getByText("5 items")).toBeInTheDocument();
  });

  it("renders action slot", () => {
    render(<PageHeader title="Page" action={<button>New</button>} />);
    expect(screen.getByRole("button", { name: "New" })).toBeInTheDocument();
  });
});
