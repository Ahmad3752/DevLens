import assert from "node:assert/strict";
import test from "node:test";

import {
  DEFAULT_STAGES,
  LOST_RUN_MESSAGE,
  isRunning,
  lostRunStatus,
  pollStatus,
  uploadFailedStatus,
  uploadingStatus,
  validateFile,
} from "./pipeline.mjs";

const flush = () => new Promise((resolve) => setImmediate(resolve));

test("validateFile requires a file within the server's limit", () => {
  assert.equal(validateFile(null), "Please choose a PDF CV first.");
  assert.equal(validateFile({ size: 10 * 1024 * 1024 }), "");
  assert.match(validateFile({ size: 10 * 1024 * 1024 + 1 }), /10 MB/);
});

test("upload states only change the upload stage", () => {
  assert.equal(uploadingStatus().stages[0].status, "in_progress");
  assert.deepEqual(uploadingStatus().stages.slice(1), DEFAULT_STAGES.slice(1));
  assert.deepEqual(uploadFailedStatus("Too large").stages[0], { ...DEFAULT_STAGES[0], status: "error", message: "Too large" });
});

test("a run the server forgot becomes an error at the stage it had reached", () => {
  const previous = {
    candidate_id: "c1",
    status: "processing",
    stages: DEFAULT_STAGES.map((stage, index) => ({ ...stage, status: ["completed", "in_progress"][index] || "idle" })),
  };

  const lost = lostRunStatus(previous);

  assert.equal(isRunning(lost), false);
  assert.equal(lost.candidate_id, "c1");
  assert.deepEqual(lost.stages.map((stage) => stage.status), ["completed", "error", "idle", "idle", "idle"]);
  assert.equal(lost.stages[1].message, LOST_RUN_MESSAGE);
});

test("pollStatus waits for each reply before asking again", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const pending = [];
  const seen = [];
  const stop = pollStatus(() => new Promise((resolve) => pending.push(resolve)), {
    onStatus: (status) => seen.push(status),
    onError: assert.fail,
  });

  t.mock.timers.tick(5000);
  assert.equal(pending.length, 1);

  pending[0]("first");
  await flush();
  t.mock.timers.tick(1000);
  assert.equal(pending.length, 2);
  assert.deepEqual(seen, ["first"]);
  stop();
});

test("pollStatus keeps going after an error", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const errors = [];
  const seen = [];
  let calls = 0;
  const stop = pollStatus(async () => {
    calls += 1;
    if (calls === 1) throw new Error("offline");
    return "recovered";
  }, { onStatus: (status) => seen.push(status), onError: (err) => errors.push(err.message) });

  await flush();
  t.mock.timers.tick(1000);
  await flush();
  stop();

  assert.deepEqual(errors, ["offline"]);
  assert.deepEqual(seen, ["recovered"]);
});

test("nothing is reported or scheduled after stopping", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  let calls = 0;
  let reply;
  const stop = pollStatus(() => {
    calls += 1;
    return new Promise((resolve) => { reply = resolve; });
  }, { onStatus: assert.fail, onError: assert.fail });

  stop();
  reply("late");
  await flush();
  t.mock.timers.tick(5000);

  assert.equal(calls, 1);
});
