/* Ground-Wing native profile truth: exact release binding, coverage and series checks. */
(function (root) {
  "use strict";
  const binding = {
    schema_version: "1.0",
    release_id: "ground-wing-native-profile-truth-v1",
    dataset_id: "ground-wing",
    dataset_revision: "f47db91ed778f223d2095ac262fb7b094d3441d4",
    case_support_index_sha256: "a70c1cc6fb75d6a6f99ccf342ae8c3e1945afe92692df5bca43a38817d73321d",
    native_source_pin_sha256: "9f37773a892b79276169e0b733cf9dd0c1fac0c62e968b40ee75b5bc0b0590a1",
    profile_definition_sha256: "b17ce50726c679f6f600b6f756fa760aa96291850f43e367e9bdcddc13403dcb",
    source_kind: "native_cfd",
    analytical_dummy: false,
    status: "candidate_owner_review_required",
    usage: "browser_visualization_only_not_metric_recomputation",
    series_per_case: 158,
  };
  const schemas = {
    master: "ground-wing-native-profile-truth-index-v1",
    split: "ground-wing-native-profile-truth-split-index-v1",
    case: "ground-wing-native-profile-truth-case-v1",
  };
  const caseSets = { stratified: 71, drag_outlier: 64, interpolated: 80 };
  const caseCount = 211;
  const families = {
    cp_cut: { panel: "pressure_profiles", count: 39, ids: "raw_native_cell_id", quantity: "pressure_coefficient" },
    ground_gap_velocity: { panel: "velocity_profiles", count: 117, ids: "raw_native_point_id", quantity: "velocity_magnitude_ratio" },
    endplate_wake: { panel: "velocity_profiles", count: 2, ids: "raw_native_point_id", quantity: "velocity_magnitude_ratio" },
  };
  // Station IDs follow profile-definition-v1: y<p|m><|y| in mm>, with _le/_sp/_te for the ground-gap lines.
  const spanIds = Array.from({ length: 39 }, (_, i) => {
    const millimetres = Math.round(-950 + 50 * i);
    return `y${millimetres < 0 ? "m" : "p"}${String(Math.abs(millimetres)).padStart(4, "0")}`;
  });
  const stationIds = {
    cp_cut: spanIds,
    ground_gap_velocity: spanIds.flatMap((id) => [`${id}_le`, `${id}_sp`, `${id}_te`]),
    endplate_wake: ["wake_m", "wake_p"],
  };
  const sha = (value) => typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
  const fail = (message) => {
    throw new Error(`Ground-Wing native profile truth: ${message}`);
  };
  const exactBinding = (value) => Object.entries(binding).every(([key, expected]) => value?.[key] === expected);
  const finiteArray = (array, length) => Array.isArray(array) && array.length === length && array.every((v) => Number.isFinite(v));

  function validateDeclaration(declaration) {
    if (
      !exactBinding(declaration) ||
      declaration.case_count !== caseCount ||
      declaration.case_set_count !== Object.keys(caseSets).length ||
      declaration.master_index_file !== "datasets/ground-wing/native-v1/index.json" ||
      !sha(declaration.master_index_sha256)
    ) {
      fail("the catalog declaration differs from the pinned release");
    }
  }

  function validateIndex(index, { split, caseSet, declaration }) {
    validateDeclaration(declaration);
    const expected = caseSets[split?.id];
    const ids = index?.case_ids;
    const chunks = index?.chunks;
    if (
      !expected ||
      index?.schema !== schemas.split ||
      !exactBinding(index) ||
      index.split_id !== split.id ||
      index.case_set_id !== caseSet?.id ||
      caseSet.id !== split.case_set_id ||
      index.case_id_status !== "official" ||
      caseSet.case_id_status !== "official" ||
      ![index.case_count, split.case_count, caseSet.case_count].every((count) => count === expected) ||
      !Array.isArray(ids) ||
      ids.length !== expected ||
      new Set(ids).size !== expected ||
      !Array.isArray(chunks) ||
      chunks.length !== expected ||
      chunks.some(
        (entry, i) =>
          !Array.isArray(entry?.case_ids) ||
          entry.case_ids.length !== 1 ||
          entry.case_ids[0] !== ids[i] ||
          entry.file !== `../cases/${ids[i]}.json` ||
          !sha(entry.sha256)
      )
    ) {
      fail(`the ${split?.id || "unknown"} split index has incomplete coverage or a stale binding`);
    }
  }

  function validateSeries(series, family, stationId) {
    const rule = families[family];
    const n = series?.sample_count;
    const label = `${family}/${stationId}`;
    if (
      series?.family_id !== family ||
      series?.station_id !== stationId ||
      series?.panel_id !== rule.panel ||
      series?.quantity_id !== rule.quantity ||
      series?.coordinate_unit !== "m" ||
      !Number.isSafeInteger(n) ||
      n < 2 ||
      !finiteArray(series.coordinate, n) ||
      !finiteArray(series.value, n) ||
      series.coordinate.some((v, i) => i > 0 && v <= series.coordinate[i - 1]) ||
      !Array.isArray(series[rule.ids]) ||
      series[rule.ids].length !== n ||
      series[rule.ids].some((id) => !Number.isSafeInteger(id) || id < 0) ||
      !sha(series.support_identity_sha256) ||
      !Array.isArray(series.segments) ||
      !series.segments.length ||
      series.segments.some(
        (segment, i, segments) =>
          !Number.isSafeInteger(segment?.emitted_index_stop) ||
          segment.emitted_index_start !== (i ? segments[i - 1].emitted_index_stop : 0) ||
          segment.emitted_index_stop <= segment.emitted_index_start
      ) ||
      series.segments.at(-1).emitted_index_stop !== n ||
      !Array.isArray(series.unsupported_samples) ||
      (family === "cp_cut" && !finiteArray(series.display_x_over_c, n))
    ) {
      fail(`${label} must be a complete, finite native series`);
    }
  }

  function validateCase(document, caseId) {
    const cases = document?.cases;
    const profileCase = Array.isArray(cases) && cases.length === 1 ? cases[0] : null;
    if (document?.schema !== schemas.case || !exactBinding(document) || profileCase?.case_id !== caseId) {
      fail(`the case file of ${caseId} has a stale binding or holds another case`);
    }
    if (
      !sha(profileCase.profile_support_sha256) ||
      !Number.isFinite(profileCase.ride_height_m) ||
      !Number.isFinite(profileCase.wake_height_m) ||
      !Array.isArray(profileCase.stations) ||
      profileCase.stations.length !== families.cp_cut.count ||
      !Array.isArray(profileCase.series) ||
      profileCase.series.length !== binding.series_per_case
    ) {
      fail(`${caseId} lacks its complete pinned support`);
    }
    const expected = Object.entries(stationIds).flatMap(([family, ids]) => ids.map((id) => [family, id]));
    const byKey = new Map(profileCase.series.map((series) => [`${series?.family_id}/${series?.station_id}`, series]));
    if (byKey.size !== expected.length) fail(`${caseId} has duplicate series`);
    for (const [family, stationId] of expected) validateSeries(byKey.get(`${family}/${stationId}`), family, stationId);
    return profileCase;
  }

  // Submitted series carry predictions and coordinates. Inherit station
  // geometry only from the verified native case after an exact sample match.
  function bindPrediction(predicted, truth, scope) {
    if (
      !truth?.case_id ||
      predicted?.case_id !== truth.case_id ||
      !["surface_only", "surface_and_volume"].includes(scope) ||
      !Array.isArray(predicted.series)
    ) {
      fail("prediction case or scope differs from the Ground-Wing contract");
    }
    const wanted = truth.series.filter((s) => scope === "surface_and_volume" || s.panel_id === "pressure_profiles");
    const key = (s) => JSON.stringify([s.panel_id, s.station_id, s.quantity_id]);
    const byStation = new Map(predicted.series.map((s) => [key(s), s]));
    if (predicted.series.length !== wanted.length || byStation.size !== wanted.length) {
      fail("prediction has missing, extra or repeated stations");
    }
    const series = wanted.map((reference) => {
      const submitted = byStation.get(key(reference));
      const n = reference.sample_count;
      if (
        !submitted ||
        !finiteArray(submitted.prediction, n) ||
        !finiteArray(submitted.coordinate, n) ||
        submitted.coordinate.some((x, i) => x !== reference.coordinate[i])
      ) {
        fail(`prediction differs from native support at ${reference.station_id}`);
      }
      const { value, ...geometry } = reference;
      return { ...geometry, prediction: submitted.prediction };
    });
    return { ...predicted, series, _fluidsbenchGroundWingNativeProfilePrediction: true };
  }

  const api = { binding, schemas, caseSets, caseCount, stationIds, validateDeclaration, validateIndex, validateCase, bindPrediction };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.FluidsBenchGroundWingProfiles = api;
})(typeof window !== "undefined" ? window : globalThis);
