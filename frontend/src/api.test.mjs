import assert from "node:assert/strict";
import test from "node:test";

import { fetchJobs, fetchRoles, fetchScores, fetchStatus, startUpload } from "./api.mjs";

const json = (body, status = 200) => new Response(JSON.stringify(body), { status });

function stubFetch(t, ...replies) {
  const calls = [];
  t.mock.method(globalThis, "fetch", async (url, init) => {
    calls.push({ url, init });
    const reply = replies[Math.min(calls.length, replies.length) - 1];
    if (reply instanceof Error) throw reply;
    return reply.clone();
  });
  return calls;
}

test("startUpload posts the file and role", async (t) => {
  const calls = stubFetch(t, json({ candidate_id: "c1", status: "processing" }));

  const status = await startUpload(new File(["%PDF-"], "cv.pdf"), "backend");

  assert.equal(status.candidate_id, "c1");
  assert.equal(calls[0].url, "/candidates/upload/start");
  assert.equal(calls[0].init.method, "POST");
  assert.equal(calls[0].init.body.get("target_role"), "backend");
  assert.equal(calls[0].init.body.get("file").name, "cv.pdf");
});

test("the server's reason is shown when there is one", async (t) => {
  stubFetch(t, json({ detail: "Only PDF files are supported" }, 400));

  await assert.rejects(startUpload(new File([], "cv.pdf"), "backend"), { message: "Only PDF files are supported" });
});

test("proxy error pages and validation lists fall back to a readable message", async (t) => {
  stubFetch(t, new Response("<html>Bad gateway</html>", { status: 502 }), json({ detail: [{ msg: "field required" }] }, 422));

  await assert.rejects(fetchStatus("c1"), { message: "Status request failed" });
  await assert.rejects(fetchStatus("c1"), { message: "Status request failed" });
});

test("fetchScores retries with a growing delay and then succeeds", async (t) => {
  const calls = stubFetch(t, json({}, 404), new TypeError("Failed to fetch"), json({ candidate_id: "c1" }));
  const waits = [];

  const result = await fetchScores("c1", async (ms) => waits.push(ms));

  assert.equal(result.candidate_id, "c1");
  assert.equal(calls.length, 3);
  assert.deepEqual(waits, [350, 700]);
});

test("fetchScores gives up after three attempts", async (t) => {
  const calls = stubFetch(t, json({ detail: "Candidate result not found" }, 404));

  await assert.rejects(fetchScores("c1", async () => {}), /Candidate result not found Try again from the results panel\./);
  assert.equal(calls.length, 3);
});

test("fetchRoles returns key and label pairs", async (t) => {
  stubFetch(t, json({ roles: [{ key: "qa_automation", label: "QA Automation Engineer" }] }), json({}));

  assert.deepEqual(await fetchRoles(), [["qa_automation", "QA Automation Engineer"]]);
  assert.deepEqual(await fetchRoles(), []);
});

test("fetchJobs asks for fifty jobs", async (t) => {
  const calls = stubFetch(t, json({ jobs: [] }));

  await fetchJobs("c1");

  assert.equal(calls[0].url, "/candidates/c1/jobs?limit=50");
});
