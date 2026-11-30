import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App.jsx";

describe("App authentication routing", () => {
  it("redirects unauthenticated visitors to the login page", async () => {
    sessionStorage.clear();
    render(<App />);
    expect(await screen.findByRole("button", { name: /Sign in/i })).toBeInTheDocument();
  });
});
