/* Pure UTC interval calculations for the fictional WaveLink Work & Rest preview. */
(function install(root, makePolicy) {
  const api = makePolicy();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.WorkRestPolicy = api;
})(globalThis, function createPolicy() {
  "use strict";

  const minute = 60_000;
  const day = 24 * 60 * minute;
  const week = 7 * day;
  const kinds = ["work", "rest", "drill", "callout", "planned"];
  const profile = Object.freeze({
    id: "illustrative-mlc-a2.3-minimum-rest",
    name: "Illustrative minimum-rest profile",
    source: "https://www.ilo.org/sites/default/files/2026-01/MLC-Compendium-2026-%5BNORMES-251116-001%5D-Web-EN.pdf#page=45",
    provision: "MLC Standard A2.3, paragraphs 1, 5(b), 6–8 and 13–14",
    dailyRestMinutes: 600, weeklyRestMinutes: 4620, maxRestPeriods: 2,
    minimumContinuousRestMinutes: 360, maximumIntervalMinutes: 840,
    scope: "Fictional seafarer records. National implementation, applicable collective agreements and emergency circumstances require human review."
  });

  function instant(value) {
    // Require explicit UTC. Calendar normalization would otherwise silently turn 31 April into 1 May.
    const match = typeof value === "string" && value.match(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})(?::(\d{2})(?:\.(\d{1,3}))?)?Z$/);
    if (!match) throw new TypeError("Use an ISO 8601 UTC timestamp ending in Z.");
    const canonical = match[1] + ":" + (match[2] || "00") + "." + (match[3] || "").padEnd(3, "0") + "Z";
    const timestamp = Date.parse(canonical);
    if (!Number.isFinite(timestamp) || new Date(timestamp).toISOString() !== canonical) throw new RangeError("Invalid UTC date or time.");
    return timestamp;
  }

  const iso = timestamp => new Date(timestamp).toISOString();
  const min = duration => duration / minute;

  function normalize(records, from, to) {
    const changes = new Map([[from, []], [to, []]]);
    for (const record of records) {
      if (!record || !kinds.includes(record.kind)) throw new TypeError("Unknown work/rest record kind.");
      const start = instant(record.start), end = instant(record.end);
      if (end <= start) throw new RangeError("A record must end after it starts.");
      if (record.kind === "planned" || end <= from || start >= to) continue;
      for (const [at, delta] of [[Math.max(start, from), 1], [Math.min(end, to), -1]]) {
        if (!changes.has(at)) changes.set(at, []);
        changes.get(at).push([record.kind, delta]);
      }
    }

    const active = {rest: 0, work: 0, drill: 0, callout: 0};
    const points = [...changes.keys()].sort((a, b) => a - b);
    const segments = [];
    for (let i = 0; i < points.length - 1; i++) {
      const start = points[i], end = points[i + 1];
      for (const [kind, delta] of changes.get(start)) active[kind] += delta;
      let kind = "unknown", cause = "gap";
      if (active.callout || active.drill) {
        kind = active.callout ? "callout" : "drill";
        cause = "recorded";
      } else if (active.work && active.rest) {
        cause = "conflict";
      } else if (active.rest || active.work) {
        kind = active.rest ? "rest" : "work";
        cause = "recorded";
      }
      const drillInRest = Boolean(active.drill && active.rest);
      const calloutInRest = Boolean(active.callout && active.rest);
      const previous = segments.at(-1);
      if (previous && previous.kind === kind && previous.cause === cause &&
          previous.drillInRest === drillInRest && previous.calloutInRest === calloutInRest) previous.end = end;
      else segments.push({start, end, kind, cause, drillInRest, calloutInRest});
    }
    // Some logs split the original rest into two rows around the actual interruption.
    for (let i = 1; i < segments.length - 1; i++) {
      const current = segments[i];
      if (segments[i-1].kind === "rest" && segments[i+1].kind === "rest") {
        if (current.kind === "callout") current.calloutInRest = true;
        if (current.kind === "drill") current.drillInRest = true;
      }
    }
    return segments;
  }

  function clip(segments, from, to) {
    return segments.filter(s => s.start < to && s.end > from)
      .map(s => ({...s, start: Math.max(s.start, from), end: Math.min(s.end, to)}));
  }

  function totals(segments) {
    const result = {restMinutes: 0, workMinutes: 0, unknownMinutes: 0};
    for (const s of segments) {
      const field = s.kind === "rest" ? "restMinutes" : s.kind === "unknown" ? "unknownMinutes" : "workMinutes";
      result[field] += s.end - s.start;
    }
    for (const key of Object.keys(result)) result[key] = min(result[key]);
    return result;
  }

  function evaluate(records, period) {
    if (!Array.isArray(records)) throw new TypeError("Pass the actual records for one individual.");
    const from = instant(period.start), to = instant(period.end);
    if (from > to) throw new RangeError("The review period is reversed.");
    const segments = normalize(records, from - week - 1, to + 1);
    const range = clip(segments, from, to);
    const representative = new Map();

    function add(code, status, start, end, details, weight = 0) {
      const existing = representative.get(code);
      if (!existing || weight > existing.weight || (weight === existing.weight && end > existing.until)) {
        representative.set(code, {weight, until: end, value: {code, status, start: iso(start), end: iso(end), ...details}});
      }
    }

    function rolling(width, label, requiredMinutes) {
      const times = new Set([from, to]);
      // Lengths in a sliding window change linearly until one of its edges crosses an event.
      for (const s of segments) {
        for (const point of [s.start, s.end, s.start + width, s.end + width]) {
          if (point >= from && point <= to) times.add(point);
        }
      }
      return [...times].sort((a,b) => a-b).map(end => {
        const start = end - width;
        const slice = clip(segments, start, end);
        const measured = totals(slice);
        const {restMinutes, unknownMinutes} = measured;
        const complete = unknownMinutes === 0;
        let status = complete ? "within" : "incomplete";
        if (!complete) {
          add("data_gap_" + label, "incomplete", start, end,
              {observedMinutes: restMinutes, requiredMinutes, unknownMinutes}, unknownMinutes);
        }
        if (restMinutes + unknownMinutes < requiredMinutes) {
          status = "warning";
          add("rest_" + label, "warning", start, end,
              {observedMinutes: restMinutes, requiredMinutes, unknownMinutes}, requiredMinutes - restMinutes - unknownMinutes);
        }
        const durationStatus = status;
        const rests = slice.filter(s => s.kind === "rest");
        const longestRestMinutes = rests.reduce((largest, s) => Math.max(largest, min(s.end - s.start)), 0);

        // Split-rest review uses whole observed episodes. A moving window may clip a legitimate
        // rest block at either edge. Such a fragment cannot prove that the original block was short.
        let distributionChecked = false;
        let distributionStatus = width !== day ? "not_applicable" : complete ? "boundary" : "incomplete";
        if (width === day && complete) {
          const cutsRest = segments.some(s => s.kind === "rest" &&
            ((s.start < start && start < s.end) || (s.start < end && end < s.end)));
          distributionChecked = !cutsRest;
          if (distributionChecked) {
            distributionStatus = "within";
            if (rests.length > profile.maxRestPeriods) {
              const lengths = rests.map(s => min(s.end - s.start)).sort((a,b) => b-a);
              const twoPeriodMinutes = lengths[0] + lengths[1];
              distributionStatus = twoPeriodMinutes < profile.dailyRestMinutes ? "warning" : "review";
              add("fragmented_rest", distributionStatus, start, end,
                {observedPeriods: rests.length, maximumPeriods: profile.maxRestPeriods, twoPeriodMinutes,
                 observedMinutes: restMinutes, requiredMinutes: profile.dailyRestMinutes},
                (distributionStatus === "warning" ? 1000 : 0) + rests.length);
              if (status === "within") status = distributionStatus;
            }
            if (longestRestMinutes < profile.minimumContinuousRestMinutes) {
              add("continuous_rest", "warning", start, end,
                {observedMinutes: longestRestMinutes, requiredMinutes: profile.minimumContinuousRestMinutes},
                profile.minimumContinuousRestMinutes - longestRestMinutes);
              status = "warning";
              distributionStatus = "warning";
            }
          }
        }
        return {start: iso(start), end: iso(end), ...measured, requiredMinutes, complete, status,
                restPeriodCount: rests.length, longestRestMinutes, durationStatus, distributionChecked, distributionStatus};
      });
    }

    const daily = rolling(day, "24h", profile.dailyRestMinutes);
    const weekly = rolling(week, "7d", profile.weeklyRestMinutes);

    // A continuous stretch of observed duty gives a proven lower bound, even if it abuts a gap.
    // An unknown stretch breaks the evidence; separate duty fragments must never be added.
    let dutyStart = null;
    for (const s of clip(segments, from - week, to)) {
      const duty = s.kind !== "rest" && s.kind !== "unknown";
      if (!duty) dutyStart = null;
      else if (dutyStart === null) dutyStart = s.start;
      if (duty && s.end >= from && s.start < to && min(s.end - dutyStart) > profile.maximumIntervalMinutes) {
        add("rest_interval", "warning", dutyStart, s.end,
            {observedMinutes: min(s.end - dutyStart), maximumMinutes: profile.maximumIntervalMinutes}, s.end - dutyStart);
      }
    }
    for (const s of range) {
      const duration = min(s.end - s.start);
      if (s.cause === "conflict") add("conflicting_records", "incomplete", s.start, s.end, {observedMinutes: duration}, duration);
      if (s.drillInRest) add("drill_disturbance", "review", s.start, s.end, {observedMinutes: duration}, duration);
      if (s.calloutInRest) add("callout_recovery", "review", s.start, s.end, {observedMinutes: duration}, duration);
    }
    const warnings = [...representative.values()].map(item => item.value);
    const order = {warning: 0, incomplete: 1, review: 2};
    warnings.sort((a,b) => order[a.status] - order[b.status] || a.code.localeCompare(b.code));
    return {profile, coverage: totals(range), segments: range.map(s => ({...s, start: iso(s.start), end: iso(s.end)})),
            warnings, windows: {daily, weekly}};
  }

  return Object.freeze({profile, evaluate});
});
