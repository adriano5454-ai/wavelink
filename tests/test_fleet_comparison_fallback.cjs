const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const vm=require('node:vm');
const test=require('node:test');
const source=fs.readFileSync(path.join(__dirname,'../deploy/fleet_comparison_fallback.js'),'utf8');
const restore=vm.runInNewContext(source+'\n;restoreComparisonFocus');
function target(connected=true){return {isConnected:connected,tabIndex:undefined,count:0,focus(){this.count++;}};}
test('a present row keeps its native tab order and the original comparison heading is not focused',()=>{
 const row=target(), heading=target();restore({site:'fixture'},row,heading);
 assert.equal(row.count,1);assert.equal(row.tabIndex,undefined);assert.equal(heading.count,0);
});
test('the heading or empty status is focused once if the original row no longer exists',()=>{
 for (const lost of [undefined,target(false)]){
  const landmark=target();restore({site:'fixture'},lost,landmark);
  assert.equal(landmark.count,1);assert.equal(landmark.tabIndex,-1);
 }
});
test('fresh entry and disconnected landmarks do not take focus',()=>{
 const row=target(), heading=target();restore(null,row,heading);
 assert.equal(row.count,0);assert.equal(heading.count,0);
 const detached=target(false);restore({site:'fixture'},null,detached);assert.equal(detached.count,0);
});
