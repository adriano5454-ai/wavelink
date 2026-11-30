const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const {runInNewContext} = require('node:vm');
const {test} = require('node:test');

const code = readFileSync(path.join(__dirname, '../deploy/fleet_comparison_focus.js'), 'utf8');

function fixture(){
 const history={state:{shellValue:true},replaceState(state){this.state=state;}};
 const location={hash:'#waterfuel'};
 let onPop;
 const window={addEventListener(name,callback){assert.equal(name,'popstate');onPop=callback;}};
 const api=runInNewContext(code+'\n;({markComparisonOrigin,takeComparisonOrigin})',{window,location,history});
 return {history,location,api,pop:state=>onPop({state})};
}

test('focus is restored once for the exact vessel and product on a comparison history traversal',()=>{
 const f=fixture();
 f.api.markComparisonOrigin({button:0},'fictional-meridian','diesel');
 assert.equal(f.history.state.shellValue,true);
 assert.equal(f.api.takeComparisonOrigin(),null);
 f.location.hash='#waterfuel/fictional-meridian';
 f.pop(null);
 assert.equal(f.api.takeComparisonOrigin(),null);
 f.location.hash='#waterfuel';
 f.pop(f.history.state);
 const row=f.api.takeComparisonOrigin();
 assert.equal(row.site,'fictional-meridian');
 assert.equal(row.kind,'diesel');
 assert.equal(f.api.takeComparisonOrigin(),null);
});

test('unrelated sections, direct links and alternate tab activations do not take focus',()=>{
 const f=fixture();
 for(const event of [{button:1},{button:0,shiftKey:true},{button:0,altKey:true},{button:0,ctrlKey:true},{button:0,metaKey:true},{button:0,defaultPrevented:true}]){
  f.api.markComparisonOrigin(event,'sample','fresh_water');
  assert.equal(f.history.state.fleetComparisonRow,undefined);
 }
 const state={fleetComparisonRow:{site:'sample',kind:'fresh_water'}};
 f.location.hash='#sites';f.pop(state);
 assert.equal(f.api.takeComparisonOrigin(),null);
 f.location.hash='#waterfuel';f.pop(null);
 assert.equal(f.api.takeComparisonOrigin(),null);
});
