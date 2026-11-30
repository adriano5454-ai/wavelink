/* Standalone, fictional Demo role-play. This module has no network or account interface. */
(function install(root, make) {
  const api = make();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.WorkRestTesterStore = api;
})(globalThis, function testerStore() {
  "use strict";

  const vesselId = "meridian", weekStart = "2026-11-23", weekEnd = "2026-11-29";
  const minute = 60000, day = minute * 1440;
  const startOfWeek = Date.parse(weekStart + "T00:00:00Z"), endOfWeek = startOfWeek + 7 * day;
  const crew = ["mira-vale", "nila-arden", "oren-north", "vera-brook"], chief = "party-chief";
  const source = "tester-simulation", storageKey = "wavelink.work-rest-tester.visit.v1";
  const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
  const requiredKeys = ["action", "vesselId", "personId", "weekStart", "expectedVersion", "operationId"];
  const argumentsFor = {
    add: ["activity","start","end","note"], correct: ["eventId","activity","start","end","note","reason"],
    submit: ["acknowledgeMissing","note"], approve: ["reason","note"], return: ["reason"], reopen: ["reason"]
  };
  const transitions = {add: ["draft","returned"], correct: ["draft","returned"], submit: ["draft","returned"],
    approve: ["submitted"], return: ["submitted"], reopen: ["approved"]};
  const targets = {submit:"submitted", approve:"approved", return:"returned", reopen:"returned"};
  const activities = ["routine","watch","rest","drill","callout"];
  const incident = a => a === "drill" || a === "callout";
  const iso = ms => new Date(ms).toISOString();
  const isoDate = ms => iso(ms).slice(0,10);
  const clone = o => JSON.parse(JSON.stringify(o));
  const plain = o => o !== null && typeof o === "object" && !Array.isArray(o);
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const days = Array.from({length:7}, (_,i) => isoDate(startOfWeek + day*i));

  function check(test, status, code) {
    if (!test) throw Object.assign(new Error(code), {status, code});
  }

  function utc(value) {
    const m = typeof value === "string" && /^(\d{4}-\d\d-\d\dT\d\d:\d\d)(?::00(?:\.000)?)?Z$/.exec(value);
    const ms = m && Date.parse(m[1] + ":00.000Z");
    check(m && Number.isFinite(ms) && iso(ms) === m[1]+":00.000Z", 422, "invalid-utc-minute");
    return ms;
  }

  function words(value, code, required = false) {
    check(typeof value === "string" && value.length <= 1000 && !value.includes("\0"), 422, code);
    const result = value.trim();
    check(!required || result.length, 422, code);
    return result;
  }

  function assigned(p, date) {
    return p.assignments.some(a => a.startOn <= date && date <= a.endOn);
  }

  function onBoard(p, from, to) {
    for (let at = Date.parse(isoDate(from)+"T00:00:00Z"); at < to; at += day) {
      if (!assigned(p, isoDate(at))) return false;
    }
    return true;
  }

  function counts(p, policy) {
    if (p.coverage) return p.coverage;
    // Normalize through the same engine as the policy display and PDF. Plans are kept separately.
    const records = p.actual.map(e => ({kind:incident(e.activity) ? e.activity : e.kind, start:e.start, end:e.end}));
    const segments = policy.evaluate(records, {start:iso(startOfWeek), end:iso(endOfWeek)}).segments
      .map(s => ({kind:s.kind, start:Date.parse(s.start), end:Date.parse(s.end)}));
    const totals = {workMinutes:0, restMinutes:0, unknownMinutes:0, offRosterMinutes:0};
    const daily = days.map((date, i) => {
      const aboard = assigned(p,date);
      const result = {date, status:aboard ? "assigned" : "outside-assignment",
        workMinutes:0, restMinutes:0, unknownMinutes:0, offRosterMinutes:aboard ? 0 : 1440};
      if (aboard) {
        const from = startOfWeek + i*day;
        for (const segment of segments) {
          const overlap = Math.min(from+day,segment.end) - Math.max(from,segment.start);
          if (overlap <= 0) continue;
          const field = segment.kind === "rest" ? "restMinutes" : segment.kind === "unknown" ? "unknownMinutes" : "workMinutes";
          result[field] += overlap / minute;
        }
      }
      for (const field of Object.keys(totals)) totals[field] += result[field];
      return result;
    });
    p.coverage = {...totals, assignedMinutes:10080-totals.offRosterMinutes, days:daily};
    return p.coverage;
  }

  function reviewMarks(p) {
    const signoffs = {crew:null, "party-chief":null, master:null}, reviews = [];
    for (const record of p.history) {
      if (record.action !== "submit" && record.action !== "approve") {
        for (const role of Object.keys(signoffs)) {
          if (signoffs[role]) signoffs[role].current = false;
          signoffs[role] = null;
        }
        continue;
      }
      const role = record.action === "submit" ? "crew" : chief;
      const mark = {id:p.id+"/"+record.version, vesselId, personId:p.id, weekStart, role,
        reviewerId:record.actorId, reviewerName:record.actorName, at:record.at, status:"signed",
        source, revision:record.version, current:true};
      reviews.push(mark);
      signoffs[role] = mark;
    }
    return {signoffs, reviews};
  }

  function actualChange(p, command, note) {
    const {activity, action} = command;
    let before = null;
    if (action === "correct") {
      check(typeof command.eventId === "string", 422, "event-id-required");
      before = p.actual.find(e => e.id === command.eventId);
      check(before && utc(before.start) >= startOfWeek && utc(before.end) <= endOfWeek, 404, "pilot-event-not-found");
    }
    const from = utc(command.start), to = utc(command.end);
    check(from < to && to-from <= day, 422, "invalid-interval");
    check(from >= startOfWeek && to <= endOfWeek, 422, "outside-pilot-week");
    check(onBoard(p,from,to), 422, "outside-vessel-assignment");
    check(activities.includes(activity), 422, "invalid-activity");
    const savedNote = before && !own(command,"note") ? before.note : note;
    check(!before || before.activity !== activity || utc(before.start) !== from ||
      utc(before.end) !== to || before.note !== savedNote, 409, "unchanged-actual");
    for (const entry of p.actual) {
      if (entry === before || utc(entry.start) >= to || utc(entry.end) <= from) continue;
      const allowed = (incident(activity) && entry.kind === "rest") || (activity === "rest" && incident(entry.activity));
      check(allowed, 409, "overlapping-actual");
    }
    const id = before ? before.id : "tester/"+p.id+"/"+command.operationId;
    const after = {id, sourceId:before ? before.sourceId : id, source, kind:activity === "rest" ? "rest" : "work",
      activity, start:iso(from).replace(".000Z","Z"), end:iso(to).replace(".000Z","Z"),
      note:savedNote, revision:before ? before.revision+1 : 1};
    return {eventId:id, before, after};
  }

  function createVisit({data, policy, visitId, resume = false, storage = null} = {}) {
    check(data && typeof data.workspace === "function" && policy && typeof policy.evaluate === "function",
      500, "fictional-tester-assets-required");
    const seed = data.workspace(vesselId,weekStart);
    check(seed.source.kind === "pinned-fictional-pilot-fixture" && seed.vessel.id === vesselId && seed.weekStart === weekStart &&
      seed.weekEnd === weekEnd && seed.zone === "UTC" && seed.people.length === crew.length &&
      crew.every(id => seed.people.some(p => p.id === id)), 500, "wrong-fictional-seed");
    const identities = seed.people.map(p => ({id:p.id, name:p.name, role:"crew"}));
    identities.push({id:chief, name:"Alba Reis", role:chief});
    const operations = new Map(), people = new Map();
    let ledger = [], active = null, restored = null, ended = false;
    let tabStorage = typeof visitId === "string" && uuid.test(visitId) ? storage : null;

    function seedPeople() {
      people.clear();
      for (const person of seed.people) {
        const {id,name,role,assignments,plan} = person;
        people.set(id,{id,name,role,assignments:clone(assignments),plan:clone(plan),
          actual:person.actual.map(e => ({...clone(e),note:e.note || "",revision:1})),
          history:[], version:0, status:"draft", coverage:null});
      }
    }

    function principal(id) {
      check(!ended, 410, "tester-visit-ended");
      const actor = identities.find(a => a.id === id);
      check(actor, 403, "named-pilot-session-required");
      return actor;
    }

    function workspace(actorId, vessel = vesselId, week = weekStart) {
      const actor = principal(actorId);
      check(vessel === vesselId && week === weekStart, 404, "pilot-scope-not-found");
      const rows = [];
      for (const p of people.values()) {
        if (actor.id !== chief && actor.id !== p.id) continue;
        const capabilities = {};
        for (const action of Object.keys(argumentsFor)) {
          const canAct = ["add","correct","submit"].includes(action) ? actor.id === p.id : actor.id === chief;
          capabilities[action] = canAct && transitions[action].includes(p.status);
        }
        const actual = p.actual.slice().sort((a,b) => a.start.localeCompare(b.start) || a.end.localeCompare(b.end) || a.id.localeCompare(b.id))
          .map(e => ({...e, editable:capabilities.correct && utc(e.start) >= startOfWeek && utc(e.end) <= endOfWeek &&
            onBoard(p,utc(e.start),utc(e.end))}));
        rows.push({id:p.id,name:p.name,role:p.role,assignments:p.assignments,plan:p.plan,actual,history:p.history,
          revision:p.version,workflow:{status:p.status,version:p.version,capabilities,...counts(p,policy)},...reviewMarks(p)});
      }
      return clone({vessel:seed.vessel,weekStart,weekEnd,lookbackStart:"2026-11-16",zone:"UTC",days,
        source:{kind:source},actor,people:rows});
    }

    // All validation and version checks run synchronously before the journal is changed.
    function apply(actorId, cmd, at) {
      const actor = principal(actorId);
      check(plain(cmd) && typeof cmd.action === "string" && own(argumentsFor,cmd.action), 422, "invalid-command");
      const {action, personId, expectedVersion, operationId} = cmd;
      const keys = Object.keys(cmd), allowed = [...requiredKeys,...argumentsFor[action]];
      check(requiredKeys.every(k => own(cmd,k)) && keys.every(k => allowed.includes(k) &&
        ["string","number","boolean"].includes(typeof cmd[k])), 422, "invalid-command-fields");
      check(cmd.vesselId === vesselId && cmd.weekStart === weekStart, 404, "pilot-scope-not-found");
      check(people.has(personId) && (actorId === chief || actorId === personId), 404, "pilot-person-not-found");
      const ownAction = ["add","correct","submit"].includes(action);
      check(ownAction ? actorId === personId : actorId === chief, 403, "pilot-action-forbidden");
      check(Number.isSafeInteger(expectedVersion) && expectedVersion >= 0, 422, "invalid-version");
      check(typeof operationId === "string" && uuid.test(operationId), 422, "invalid-operation-id");
      const key = actorId+"/"+operationId;
      const fingerprint = JSON.stringify(keys.sort().map(k => [k,cmd[k]]));
      if (operations.has(key)) {
        check(operations.get(key) === fingerprint, 409, "operation-id-reused");
        return false;
      }
      const p = people.get(personId);
      check(p.version === expectedVersion, 409, "stale-version");
      check(transitions[action].includes(p.status), 409,
        action === "add" || action === "correct" ? "week-is-locked" : "invalid-transition");
      const reason = words(own(cmd,"reason") ? cmd.reason : "", "reason-required", ["correct","return","reopen"].includes(action));
      const note = words(own(cmd,"note") ? cmd.note : "", "invalid-note");
      const record = {action,actorId,actorName:actor.name,at,reason,note,version:p.version+1,
        fromStatus:p.status,toStatus:targets[action] || p.status};
      if (action === "add" || action === "correct") {
        const change = actualChange(p,cmd,note);
        Object.assign(record,change);
        p.actual = p.actual.filter(e => e !== change.before).concat(change.after);
        p.coverage = null;
      }
      if (action === "submit") {
        const ack = own(cmd,"acknowledgeMissing") ? cmd.acknowledgeMissing : false;
        check(typeof ack === "boolean",422,"invalid-missing-acknowledgement");
        const unknown = counts(p,policy).unknownMinutes;
        check(!unknown || ack,422,"acknowledge-missing-required");
        Object.assign(record,{unknownMinutes:unknown,acknowledgedMissing:ack});
      }
      p.version = record.version;
      p.status = record.toStatus;
      p.history.push(record);
      operations.set(key,fingerprint);
      ledger.push({actorId,cmd:clone(cmd),at});
      return true;
    }

    function discardCheckpoint() {
      if (!tabStorage) return;
      try { tabStorage.removeItem(storageKey); } catch { tabStorage = null; }
    }

    function persist() {
      if (!tabStorage || !active) return;
      try {
        const serialized = JSON.stringify({format:1,visitId,persona:active,ledger});
        // Do not leave an outdated disk-backed snapshot after storage is full or disabled.
        if (serialized.length > 1024*1024 || ledger.length > 1024) throw new RangeError("visit-checkpoint-full");
        tabStorage.setItem(storageKey,serialized);
      } catch {
        discardCheckpoint();
        tabStorage = null;
      }
    }

    seedPeople();
    if (tabStorage && resume === true) {
      try {
        const raw = tabStorage.getItem(storageKey);
        if (raw !== null) {
          check(typeof raw === "string" && raw.length <= 1024*1024,422,"invalid-tester-checkpoint");
          const saved = JSON.parse(raw);
          check(plain(saved) && saved.format === 1 && saved.visitId === visitId && Array.isArray(saved.ledger) &&
            saved.ledger.length <= 1024,422,"invalid-tester-checkpoint");
          principal(saved.persona);
          for (const row of saved.ledger) {
            check(plain(row) && typeof row.at === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(row.at) &&
              Number.isFinite(Date.parse(row.at)) && iso(Date.parse(row.at)) === row.at,422,"invalid-tester-checkpoint");
            check(apply(row.actorId,row.cmd,row.at),422,"invalid-tester-checkpoint");
          }
          restored = active = saved.persona;
        }
      } catch {
        operations.clear(); ledger = []; seedPeople(); discardCheckpoint();
      }
    } else {
      // Opening or duplicating a tab can clone sessionStorage. Only a genuine reload may recover it.
      discardCheckpoint();
    }

    return Object.freeze({
      personas() { return clone(identities); },
      restoredPersona() { return restored; },
      persistence() { return tabStorage ? "tab" : "memory"; },
      client(id) {
        principal(id);
        active = id;
        persist();
        return Object.freeze({
          async workspace(vessel,week) {
            principal(id);
            check(active === id, 403, "inactive-tester-persona");
            return workspace(id,vessel,week);
          },
          async command(cmd) {
            principal(id);
            check(active === id, 403, "inactive-tester-persona");
            if (apply(id,cmd,new Date().toISOString())) persist();
            return workspace(id);
          }
        });
      },
      end() {
        discardCheckpoint();
        ended = true; active = restored = null; ledger = []; operations.clear(); people.clear();
      }
    });
  }

  return Object.freeze({createVisit});
});
