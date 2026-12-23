import { expect, test } from "@playwright/test";

test("public navigation has working destinations and accurate menu state", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("/");
  await expect(page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "About" })).toBeVisible();
  await page.getByRole("link", { name: "Menu", exact: true }).first().click();
  await expect(page).toHaveURL(/\/menu$/);
  await expect(page.getByRole("heading", { name: /menu information is not available/i })).toBeVisible();
  await expect(page.getByText(/not displaying illustrative dishes/i)).toBeVisible();
  await page.getByRole("link", { name: "Privacy" }).last().click();
  await expect(page).toHaveURL(/\/privacy$/);
  await expect(page.getByRole("heading", { name: /what this demonstration does with data/i })).toBeVisible();
});

test("mobile menu opens, navigates, and closes at phone and narrow tablet widths", async ({ page }) => {
  for (const width of [375, 700]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    const toggle = page.getByRole("button", { name: "Menu" });
    await expect(toggle).toBeVisible();
    await toggle.click();
    await expect(page.getByRole("navigation", { name: "Mobile navigation" })).toBeVisible();
    await page.getByRole("navigation", { name: "Mobile navigation" }).getByRole("link", { name: "About" }).click();
    await expect(page).toHaveURL(/\/about$/);
    await expect(page.getByRole("navigation", { name: "Mobile navigation" })).toHaveCount(0);
    await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toContainText("About");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow, `horizontal overflow at ${width}px`).toBe(false);
  }
  await page.setViewportSize({ width: 768, height: 900 });
  await page.goto("/");
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Menu" })).toBeHidden();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(overflow, "horizontal overflow at 768px").toBe(false);
});

test("landing image is local, sized and has useful alternative text", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  const heroImage = page.getByRole("img", { name: /restaurant table with plates/i });
  await expect(heroImage).toBeVisible();
  await expect(heroImage).toHaveAttribute("src", /restaurant-table\.jpg/);
  await expect(heroImage).toHaveAttribute("sizes", /100vw/);
});
