import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Badge } from "./badge";
import { Button } from "./button";
import { Card, CardContent } from "./card";
import { Input } from "./input";

describe("Warm Premium primitives", () => {
  it("renders labeled controls and semantic surfaces", () => {
    render(
      <Card>
        <CardContent>
          <Badge>Demo</Badge>
          <label htmlFor="sample-input">Search</label>
          <Input id="sample-input" />
          <Button>Continue</Button>
        </CardContent>
      </Card>,
    );
    expect(screen.getByRole("region")).toBeInTheDocument();
    expect(screen.getByLabelText("Search")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Continue" })).toBeInTheDocument();
    expect(screen.getByText("Demo")).toBeInTheDocument();
  });

  it("defines the locked palette and reduced-motion behavior", () => {
    const cssPath = fileURLToPath(new URL("../../app/globals.css", import.meta.url));
    const css = readFileSync(cssPath, "utf8");
    expect(css).toContain("--color-cream: #fbf8f3");
    expect(css).toContain("--color-terracotta: #b85c3b");
    expect(css).toContain("--color-olive: #59634b");
    expect(css).toContain("prefers-reduced-motion: reduce");
    expect(css).toContain(":focus-visible");
  });
});
