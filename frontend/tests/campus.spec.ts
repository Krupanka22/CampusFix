import { test, expect, type Page } from "@playwright/test";
import { mkdirSync } from "node:fs";
mkdirSync("../screenshots", { recursive: true });
async function shot(page: Page, name: string) {
  await expect(page.getByText(/Loading campus records/)).toHaveCount(0);
  await page.screenshot({
    path: "../screenshots/" + name + ".png",
    fullPage: true,
  });
}
async function sign(page: Page, role: string) {
  await page.goto("/login");
  await page.getByRole("button", { name: role, exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Campus overview" }),
  ).toBeVisible();
}
async function logout(page: Page) {
  await page.getByRole("button", { name: "User menu" }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
}
test("landing, responsive navigation and authentication", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "simple report",
  );
  await shot(page, "landing");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot(page, "mobile");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.goto("/app");
  await expect(page).toHaveURL(/login/);
  await shot(page, "login-mobile");
  await page.setViewportSize({ width: 1440, height: 960 });
  await shot(page, "login");
});
test("empty student workspace and invalid login", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email address").fill("missing@example.edu");
  await page.getByLabel("Password", { exact: true }).fill("incorrect");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("Incorrect");
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Browser Student");
  await page.getByLabel("Email address").fill("browser@example.edu");
  await page.getByLabel("Password", { exact: true }).fill("Example12345");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText("No reports match this view.")).toBeVisible();
});
test("student report through repair evidence, verification and analytics", async ({
  page,
}) => {
  await sign(page, "Student");
  await shot(page, "student-dashboard");
  await page.goto("/app/new");
  await expect(page.getByLabel("Issue title")).toBeVisible();
  await shot(page, "submit-complaint");
  await page.getByLabel("Issue title").fill("Seminar room tap leaking");
  for (const label of ["Category", "Department", "Building", "Floor", "Room"])
    await page
      .getByRole("combobox", { name: label, exact: true })
      .selectOption({ index: 1 });
  await page
    .getByLabel("Description")
    .fill("Water drips onto the floor beside the seminar room sink.");
  await page.getByRole("button", { name: "Review report" }).click();
  await page.getByRole("button", { name: "Submit complaint" }).click();
  await page.getByRole("link", { name: "Track report" }).click();
  const path = new URL(page.url()).pathname;
  await expect(
    page.getByRole("heading", { name: "Seminar room tap leaking" }),
  ).toBeVisible();
  await logout(page);
  await sign(page, "Administrator");
  await shot(page, "administrator");
  await page.goto("/app/complaints");
  await expect(page.getByRole("table")).toBeVisible();
  await shot(page, "management");
  await page.goto(path);
  await page.getByRole("button", { name: "Review complaint" }).click();
  const option = page
    .getByLabel("Maintenance staff")
    .locator("option")
    .filter({ hasText: "Ravi Kumar" });
  await page
    .getByLabel("Maintenance staff")
    .selectOption((await option.getAttribute("value"))!);
  await page.getByRole("button", { name: "Assign staff" }).click();
  await expect(page.locator("summary").last()).toContainText("Assigned");
  await logout(page);
  await sign(page, "Maintenance");
  await shot(page, "maintenance");
  await page.goto(path);
  await page.getByRole("button", { name: "Accept & start work" }).click();
  await expect(
    page.getByRole("button", { name: "Mark repair resolved" }),
  ).toBeEnabled();
  await page.getByLabel("Remarks").fill("Valve replaced and tested.");
  await page.getByRole("button", { name: "Post comment" }).click();
  await expect(
    page.getByText(/Valve replaced and tested/).first(),
  ).toBeVisible();
  await page.locator("input[type=file]").setInputFiles("public/campus.jpg");
  await page.getByRole("button", { name: "Mark repair resolved" }).click();
  await expect(page.locator("summary").last()).toContainText(
    "Awaiting verification",
  );
  await logout(page);
  await sign(page, "Student");
  await page.goto("/app/notifications");
  await expect(page.getByText(/Awaiting verification/).first()).toBeVisible();
  await page.goto(path);
  await page.getByLabel("Repair rating").selectOption("5");
  await page.getByRole("button", { name: "Verify & close" }).click();
  await expect(page.locator("summary").last()).toContainText("Closed");
  await shot(page, "complaint-detail");
  await logout(page);
  await sign(page, "Administrator");
  const metrics = await (await page.request.get("/api/analytics/")).json();
  expect(metrics.total).toBe(121);
  expect(metrics.resolved).toBeGreaterThan(0);
});

test("paginates campus records and filters empty results", async ({ page }) => {
  await sign(page, "Administrator");
  await page.goto("/app/complaints");
  await expect(page.locator("tbody tr")).toHaveCount(12);
  const first = await page.locator("tbody tr").first().innerText();
  await page.getByRole("button", { name: "Next" }).click();
  await expect(page.locator("tbody tr").first()).not.toHaveText(first);
  await page
    .getByRole("textbox", { name: "Search reports", exact: true })
    .fill("absent-value-98204");
  await expect(page.getByText("No reports match this view.")).toBeVisible();
});
test("expired session returns to sign-in and unavailable API shows an error", async ({
  page,
  context,
}) => {
  await sign(page, "Student");
  await context.clearCookies();
  await page.reload();
  await expect(page).toHaveURL(/login/);
  await page.route("**/api/health/", (r) => r.abort());
  await page.goto("/");
  await expect(page.getByRole("status")).toContainText(/fetch|network/i, {
    timeout: 15000,
  });
});
test("administrator directory edits persist", async ({ page }) => {
  await sign(page, "Administrator");
  await page.goto("/app/infrastructure");
  await page.getByRole("button", { name: "Add record" }).click();
  await page.getByLabel("name", { exact: true }).fill("Materials Research");
  await page.getByLabel("code", { exact: true }).fill("MAT");
  await page.getByRole("button", { name: "Save record" }).click();
  await expect(
    page.getByText("Materials Research", { exact: true }),
  ).toBeVisible();
});

test("department head analytics and responsive workspace menus", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await sign(page, "Department head");
  await expect(
    page.getByRole("link", { name: "Infrastructure", exact: true }),
  ).toHaveCount(0);
  await page
    .getByRole("link", { name: "Reports & analytics", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Reports & analytics" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Building complaint intensity" }),
  ).toBeVisible();
  await shot(page, "department-head");
  await page.getByRole("button", { name: "Open notifications" }).click();
  await expect(
    page.getByRole("region", { name: "Recent notifications" }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(
    page.getByRole("region", { name: "Recent notifications" }),
  ).toHaveCount(0);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Toggle sidebar" }).click();
  await expect(
    page.getByRole("link", { name: "Overview", exact: true }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Overview", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Close sidebar", exact: true }),
  ).toHaveCount(0);
  await shot(page, "workspace-mobile");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test("profile settings and infrastructure deletion use the live API", async ({
  page,
}) => {
  await sign(page, "Administrator");
  await page.goto("/app/settings");
  await page.getByLabel("Phone", { exact: true }).fill("9876543210");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Changes saved.", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Phone", { exact: true })).toHaveValue(
    "9876543210",
  );
  await shot(page, "profile-settings");
  await page.goto("/app/infrastructure");
  await page.getByLabel("Search records").fill("Materials Research");
  await expect(
    page.getByText("Materials Research", { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByRole("button", { name: "Cancel", exact: true }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await page
    .getByRole("button", { name: "Delete record", exact: true })
    .click();
  await expect(
    page.getByText("Record deleted.", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Materials Research", { exact: true }),
  ).toHaveCount(0);
  await page.goto("/app/users");
  await page.getByLabel("Search records").fill("student@campusfix.demo");
  await expect(
    page.getByText("student@campusfix.demo", { exact: false }).first(),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Edit", exact: true }),
  ).toHaveCount(1);
  await shot(page, "user-management");
});

test("reopened repairs can be reviewed and rejected with an explanation", async ({
  page,
}) => {
  await sign(page, "Student");
  await page.goto("/app/new");
  await page
    .getByLabel("Issue title")
    .fill("Integration repair needs a second inspection");
  for (const label of ["Category", "Department", "Building", "Floor", "Room"])
    await page
      .getByRole("combobox", { name: label, exact: true })
      .selectOption({ index: 1 });
  await page
    .getByLabel("Description")
    .fill(
      "A recurring defect needs an on-site inspection and a documented repair.",
    );
  await page
    .getByRole("button", { name: "Review report", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Submit complaint", exact: true })
    .click();
  await page.getByRole("link", { name: "Track report", exact: true }).click();
  const path = new URL(page.url()).pathname;
  await logout(page);
  await sign(page, "Administrator");
  await page.goto(path);
  await page
    .getByRole("button", { name: "Review complaint", exact: true })
    .click();
  const staffOption = page
    .getByLabel("Maintenance staff")
    .locator("option")
    .filter({ hasText: "Ravi Kumar" });
  await page
    .getByLabel("Maintenance staff")
    .selectOption((await staffOption.getAttribute("value"))!);
  await page.getByRole("button", { name: "Assign staff", exact: true }).click();
  await expect(page.locator("summary").last()).toContainText("Assigned");
  await logout(page);
  await sign(page, "Maintenance");
  await page.goto(path);
  await page
    .getByRole("button", { name: "Accept & start work", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Mark repair resolved", exact: true })
    .click();
  await expect(page.locator("summary").last()).toContainText(
    "Awaiting verification",
  );
  await logout(page);
  await sign(page, "Student");
  await page.goto(path);
  await page
    .getByRole("button", { name: "Reopen with remarks", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("Add remarks");
  await page
    .getByLabel("Remarks", { exact: true })
    .fill("The defect returned during testing.");
  await page
    .getByRole("button", { name: "Reopen with remarks", exact: true })
    .click();
  await expect(page.locator("summary").last()).toContainText("Reopened");
  await logout(page);
  await sign(page, "Administrator");
  await page.goto(path);
  await page
    .getByRole("button", { name: "Review complaint", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Reject with remarks", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("Add remarks");
  await page
    .getByLabel("Remarks", { exact: true })
    .fill(
      "Inspection confirmed this is part of a scheduled replacement project.",
    );
  await page
    .getByRole("button", { name: "Reject with remarks", exact: true })
    .click();
  await expect(page.locator("summary").last()).toContainText("Rejected");
  await shot(page, "reopened-rejected-workflow");
});
