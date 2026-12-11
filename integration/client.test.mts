import assert from "node:assert/strict";
import test from "node:test";
import { ApiError, evidenceGuard } from "./client.mts";

test("submits JSON and returns the API response", async () => {
  const client = evidenceGuard("http://127.0.0.1:8767", 2000, async (url, options) => {
    assert.equal(String(url), "http://127.0.0.1:8767/api/analyze");
    assert.equal(options?.method, "POST");
    assert.equal(options?.body, '{"resume":"Built a tool","job":"Python"}');
    assert(options.signal instanceof AbortSignal);
    return Response.json({ evidence: [], matches: [], eligibility: [], next_action: "Review" });
  });
  const result = await client.analyze({ resume: "Built a tool", job: "Python" });
  assert.equal(result.next_action, "Review");
});

test("exposes stale approval as a typed HTTP error", async () => {
  const client = evidenceGuard("http://127.0.0.1:8767", 2000, async () =>
    new Response("", { status: 409 }));
  await assert.rejects(client.approve({
    resume: "Built a tool", job: "Python", draft: "Built a tool", source_id: "E1",
  }, "token"), error => error instanceof ApiError && error.status === 409);
});
