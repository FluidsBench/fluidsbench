const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const groundWing = require("../assets/js/ground-wing-profiles.js");

const truthRoot = path.join(__dirname, "../assets/data/profile-ground-truth");
const readBytes = (relative) => fs.readFileSync(path.join(truthRoot, relative));
const read = (relative) => JSON.parse(readBytes(relative));
const manifest = read("manifest-v2.json");
const dataset = manifest.datasets.find(({ id }) => id === "ground-wing");
const clone = (value) => JSON.parse(JSON.stringify(value));
const context = (splitId) => {
  const split = dataset.splits.find(({ id }) => id === splitId);
  const caseSet = dataset.case_sets.find(({ id }) => id === split.case_set_id);
  return { split, caseSet, declaration: dataset.native_profile_truth };
};
const firstCaseId = read(dataset.case_sets[0].index_file).case_ids[0];
const caseFile = (caseId) => `datasets/ground-wing/native-v1/cases/${caseId}.json`;

test("the catalog declares the pinned Ground-Wing release and its master index", () => {
  groundWing.validateDeclaration(dataset.native_profile_truth);
  const master = readBytes(dataset.native_profile_truth.master_index_file);
  assert.equal(createHash("sha256").update(master).digest("hex"), dataset.native_profile_truth.master_index_sha256);
  assert.equal(JSON.parse(master).case_count, 211);
});

test("all three split indexes and all 211 case files pass the browser check", () => {
  const seen = new Set();
  for (const caseSet of dataset.case_sets) {
    const bytes = readBytes(caseSet.index_file);
    assert.equal(createHash("sha256").update(bytes).digest("hex"), caseSet.index_sha256);
    const index = JSON.parse(bytes);
    groundWing.validateIndex(index, context(caseSet.id));
    for (const entry of index.chunks) {
      const caseId = entry.case_ids[0];
      if (seen.has(caseId)) continue;
      const caseBytes = readBytes(caseFile(caseId));
      assert.equal(createHash("sha256").update(caseBytes).digest("hex"), entry.sha256);
      groundWing.validateCase(JSON.parse(caseBytes), caseId);
      seen.add(caseId);
    }
  }
  assert.equal(seen.size, 211);
});

test("a stale binding, a wrong split count or a reordered chunk list is rejected", () => {
  const index = read(dataset.case_sets[0].index_file);
  const stale = clone(index);
  stale.dataset_revision = "d638fc510531cc1ae56c9adb99788b2dbbdbae01";
  assert.throws(() => groundWing.validateIndex(stale, context("stratified")), /stale binding/);
  const short = clone(index);
  short.case_ids.pop();
  short.chunks.pop();
  assert.throws(() => groundWing.validateIndex(short, context("stratified")), /incomplete coverage/);
  const reordered = clone(index);
  reordered.chunks.reverse();
  assert.throws(() => groundWing.validateIndex(reordered, context("stratified")), /incomplete coverage/);
  const declaration = { ...dataset.native_profile_truth, case_count: 210 };
  assert.throws(() => groundWing.validateIndex(index, { ...context("stratified"), declaration }), /catalog declaration/);
});

test("a missing, duplicated or broken series is rejected", () => {
  const document = read(caseFile(firstCaseId));
  assert.throws(() => groundWing.validateCase(document, "run_0000_0000"), /holds another case/);
  const missing = clone(document);
  missing.cases[0].series.pop();
  assert.throws(() => groundWing.validateCase(missing, firstCaseId), /complete pinned support/);
  const duplicate = clone(document);
  duplicate.cases[0].series[1] = duplicate.cases[0].series[0];
  assert.throws(() => groundWing.validateCase(duplicate, firstCaseId), /duplicate series/);
  const unordered = clone(document);
  const series = unordered.cases[0].series[0];
  series.coordinate[1] = series.coordinate[0];
  assert.throws(() => groundWing.validateCase(unordered, firstCaseId), /complete, finite native series/);
  const nonFinite = clone(document);
  nonFinite.cases[0].series[0].value[0] = null;
  assert.throws(() => groundWing.validateCase(nonFinite, firstCaseId), /complete, finite native series/);
  const badId = clone(document);
  badId.cases[0].series[0].raw_native_cell_id[0] = -1;
  assert.throws(() => groundWing.validateCase(badId, firstCaseId), /complete, finite native series/);
});

test("the browser binding equals the website exporter binding", () => {
  const source = fs.readFileSync(path.join(__dirname, "../bin/export_ground_wing_native_profile_truth.py"), "utf8");
  for (const [name, key] of [
    ["REVISION", "dataset_revision"],
    ["SUPPORT_INDEX_SHA", "case_support_index_sha256"],
    ["SOURCE_PIN_SHA", "native_source_pin_sha256"],
    ["DEFINITION_SHA", "profile_definition_sha256"],
    ["RELEASE", "release_id"],
  ]) {
    assert.ok(source.includes(`${name} = "${groundWing.binding[key]}"`), name);
  }
});

test("the open intake exposes exactly the published Ground-Wing cases and station IDs", () => {
  const entry = require("../_data/submission_status.json").datasets["ground-wing"];
  assert.equal(entry.open, true);
  assert.deepEqual(entry.reference.truth, dataset);
  assert.deepEqual(
    entry.open_splits.map((s) => s.id),
    Object.keys(groundWing.caseSets)
  );
  const panels = entry.reference.display.diagnostic_panels;
  const example = read(caseFile(firstCaseId)).cases[0];
  for (const panel of panels) {
    const series = example.series.filter((s) => s.panel_id === panel.id);
    assert.deepEqual(
      panel.stations.map((s) => s.id),
      series.map((s) => s.station_id)
    );
    assert.deepEqual(
      panel.quantities.map((q) => q.id),
      [...new Set(series.map((s) => s.quantity_id))]
    );
  }
  assert.equal(panels.flatMap((p) => p.stations).length, 158);
});

test("published curves must cover all samples without bridging gaps", () => {
  for (const change of [(s) => (s.segments.length = 0), (s) => s.segments[0].emitted_index_start++, (s) => s.segments.at(-1).emitted_index_stop--]) {
    const doc = read(caseFile(firstCaseId));
    change(doc.cases[0].series[0]);
    assert.throws(() => groundWing.validateCase(doc, firstCaseId), /complete, finite native series/);
  }
});

test("prediction overlays preserve the verified station geometry and use only model values", () => {
  const truth = groundWing.validateCase(read(caseFile(firstCaseId)), firstCaseId);
  for (const scope of ["surface_only", "surface_and_volume"]) {
    const series = truth.series
      .filter((s) => scope === "surface_and_volume" || s.panel_id === "pressure_profiles")
      .map(({ panel_id, station_id, quantity_id, coordinate }) => ({
        panel_id,
        station_id,
        quantity_id,
        coordinate: [...coordinate],
        prediction: coordinate.map(() => 0.125),
      }));
    const submission = { case_id: firstCaseId, series: series.reverse() };
    const result = groundWing.bindPrediction(submission, truth, scope);
    assert.equal(result.series.length, scope === "surface_only" ? 39 : 158);
    for (const [i, s] of result.series.entries()) {
      assert.equal(s.value, undefined);
      assert.equal(s.support_identity_sha256, truth.series[i].support_identity_sha256);
      assert.deepEqual(s.segments, truth.series[i].segments);
      assert.ok(s.prediction.every((v) => v === 0.125));
    }
    for (const mutate of [
      (c) => (c.case_id = "run_0000_0000"),
      (c) => c.series.pop(),
      (c) => (c.series[1] = c.series[0]),
      (c) => (c.series[0].coordinate[0] += 0.001),
      (c) => (c.series[0].prediction[0] = NaN),
    ]) {
      const invalid = clone(submission);
      mutate(invalid);
      assert.throws(() => groundWing.bindPrediction(invalid, truth, scope));
    }
  }
});
