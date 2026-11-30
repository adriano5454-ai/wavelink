/* Read-only projection of the pinned fictional Demo logbook. */
(() => {
  'use strict';
  const sourceWeek = '2026-11-23';
  const weeks = ['2026-11-23', '2026-11-16'];
  const vessels = [{id:'meridian', name:'DEMO Meridian'}, {id:'horizon', name:'DEMO Horizon'}];
  const dayMs = 86400000;
  const dateString = ms => new Date(ms).toISOString().slice(0,10);
  const dayStart = date => Date.parse(date+'T00:00:00Z');
  const inside = (row, start, end) => Date.parse(row.start) < end && Date.parse(row.end) > start;
  const incident = row => ['callout','drill'].includes(row.activity) ? row.activity : row.kind;
  const overlap = (row, start, end) => Math.max(0,Math.min(Date.parse(row.end),end)-Math.max(Date.parse(row.start),start))/60000;

  function workspace(vesselId, weekStart) {
    const vessel = vessels.find(v => v.id === vesselId);
    if (!vessel || !weeks.includes(weekStart)) throw new RangeError('Unknown sample scope');
    const start = dayStart(weekStart), end = start+7*dayMs;
    const days = Array.from({length:7},(_,i)=>dateString(start+i*dayMs));
    const people = [];
    if (vesselId === 'meridian') {
      const fixture = globalThis.WorkRestData.workspace('meridian',sourceWeek);
      for (const person of fixture.people) {
        const actual = person.actual.filter(row=>inside(row,start-7*dayMs,end));
        const plan = person.plan.filter(row=>inside(row,start,end));
        const assignments = person.assignments.filter(row=>row.startOn<=days[6] && row.endOn>=days[0]);
        if (!assignments.length && !actual.some(row=>inside(row,start,end))) continue;
        const result = globalThis.WorkRestPolicy.evaluate(actual.map(r=>({...r,kind:incident(r)})), {
          start:new Date(start).toISOString(), end:new Date(end).toISOString()
        });
        const totals = {workMinutes:0,restMinutes:0,unknownMinutes:0,offRosterMinutes:0,plannedMinutes:0};
        const daily = days.map((date, index)=>{
          const from=start+index*dayMs, to=from+dayMs;
          const archived=actual.some(r=>r.provenance==='previous-rotation-log' && inside(r,from,to));
          const onboard=archived || assignments.some(r=>r.startOn<=date && date<=r.endOn);
          const row={date,status:onboard?'assigned':'outside-assignment',previousRotation:archived,
            plannedMinutes:plan.reduce((n,r)=>n+overlap(r,from,to),0),
            workMinutes:0,restMinutes:0,unknownMinutes:0,offRosterMinutes:onboard?0:1440};
          if (onboard) for (const seg of result.segments) {
            const field=seg.kind==='unknown'?'unknownMinutes':seg.kind==='rest'?'restMinutes':'workMinutes';
            row[field]+=overlap(seg,from,to);
          }
          for(const field of Object.keys(totals)) totals[field]+=row[field];
          return row;
        });
        const status = !totals.workMinutes && !totals.restMinutes ? 'unrecorded' : totals.unknownMinutes ? 'incomplete' : 'recorded';
        people.push({...person,assignments,plan,actual,revision:1,result,workflow:{
          ...totals,version:1,status,assignedMinutes:10080-totals.offRosterMinutes,days:daily
        }});
      }
    }
    return {source:{kind:'fictional-sample'},vessel:{...vessel},weekStart,weekEnd:days[6],days,zone:'UTC',people};
  }
  globalThis.WorkRestSampleData=Object.freeze({workspace,weeks:Object.freeze(weeks),vessels:Object.freeze(vessels.map(Object.freeze))});
})();
