import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DataTable } from "./DataTable";
import { ErrorState } from "./ErrorState";
import { KpiCard } from "./KpiCard";
import { RiskBadge } from "./RiskBadge";
import { StatusBadge } from "./StatusBadge";

describe("FinTech UI Design System", () => {
  it("renders RiskBadge and StatusBadge variants cleanly", () => {
    render(
      <div>
        <RiskBadge level="CRITICAL" />
        <StatusBadge status="UNDER_REVIEW" />
      </div>
    );
    expect(screen.getByText("CRITICAL")).toBeInTheDocument();
    expect(screen.getByText("UNDER REVIEW")).toBeInTheDocument();
  });

  it("renders KpiCard, DataTable empty state, and ErrorState retry action", async () => {
    const onRetry = vi.fn();
    render(
      <div>
        <KpiCard title="Open Alerts" value={12} subtitle="Requires review" />
        <DataTable columns={[{ key: "id", label: "ID" }]} rows={[]} />
        <ErrorState message="Network timeout" onRetry={onRetry} />
      </div>
    );
    expect(screen.getByText("Open Alerts")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByText("No data available")).toBeInTheDocument();
    expect(screen.getByText("Network timeout")).toBeInTheDocument();
    screen.getByRole("button", { name: /Retry/i }).click();
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
