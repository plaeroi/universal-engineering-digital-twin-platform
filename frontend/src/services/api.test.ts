import { describe, it, expect, vi } from "vitest";
import { paginated } from "./api";
describe("persisted history pagination", () => {
  it("loads every page beyond the first thousand records", async () => {
    const fetch = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => Array.from({ length: 1000 }, (_, i) => ({ id: i })),
      })
      .mockResolvedValueOnce({ ok: true, json: async () => [{ id: 1000 }] });
    vi.stubGlobal("fetch", fetch);
    const data = await paginated<{ id: number }>("/api", "/history");
    expect(data).toHaveLength(1001);
    expect(fetch.mock.calls[1][0]).toContain("offset=1000");
  });
});
