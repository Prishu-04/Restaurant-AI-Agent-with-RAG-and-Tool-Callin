import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import HomePage from "./page";

describe("website foundation root", () => {
  it("renders the brand and clearly states this is not a live service", () => {
    render(<HomePage />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Hospitality, thoughtfully reimagined.");
    expect(screen.getByText(/not a live restaurant service/i)).toBeInTheDocument();
  });
});
