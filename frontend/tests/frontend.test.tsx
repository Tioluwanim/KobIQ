// @vitest-environment jsdom
import { render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { Ring } from "../src/components/ring";
import { api } from "../src/lib/api";
import { leftAfter } from "../src/lib/finance";

test("unknown inputs never become zero", () => {
  expect(leftAfter(null, 10, [])).toBeNull();
  expect(leftAfter(100, 10, undefined)).toBeNull();
  expect(leftAfter(100, 50, [60])).toBe(-10);
});
test("ring caps at 100%", () => {
  render(<Ring value={200} max={100} />);
  expect(screen.getByRole("img", { name: "100% of target" })).toBeDefined();
});
test("expired session is cleared", async () => {
  sessionStorage.setItem("kobiq_access", "old");
  sessionStorage.setItem("kobiq_refresh", "old");
  vi.stubGlobal("fetch", async () => new Response('{"detail":"Ended"}', { status: 401 }));
  await expect(api("/me")).rejects.toThrow("Ended");
  expect(sessionStorage.getItem("kobiq_access")).toBeNull();
  expect(sessionStorage.getItem("kobiq_refresh")).toBeNull();
});
test("api errors carry the HTTP status", async () => {
  vi.stubGlobal("fetch", async () => new Response('{"detail":"Nope"}', { status: 403 }));
  await expect(api("/x")).rejects.toMatchObject({ status: 403 });
});
