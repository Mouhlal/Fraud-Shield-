import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App.jsx";

describe("App shell", () => {
  it("renders the FraudShield initialization heading", () => {
    render(<App />);
    expect(screen.getByText(/FraudShield Platform/i)).toBeInTheDocument();
  });
});
