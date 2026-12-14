// Validate exported structures and execute the exact alarm scripts, without a cloud account.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'../coreiot/import');
const load=name=>JSON.parse(fs.readFileSync(path.join(root,name),'utf8'));
for(const language of ['vi','en']){
  const dashboard=load(`desk_buddy_dashboard_${language}.json`),cfg=dashboard.configuration;
  const aliases=cfg.entityAliases,widgets=cfg.widgets,layout=cfg.states.default.layouts.main.widgets;
  assert.equal(Object.keys(aliases).length,3);
  assert.deepEqual(Object.values(aliases).map(a=>a.filter.entityNameFilter).sort(),['DeskBuddy Gateway','desk-main','relay-s3']);
  assert.equal(Object.keys(widgets).length,Object.keys(layout).length);
  const boxes=[];let controls=0;
  for(const [id,w] of Object.entries(widgets)){
    assert.equal(w.id,id);assert.ok(w.typeFullFqn.startsWith('system.'));
    const pos=layout[id];assert.ok(pos);assert.ok(pos.col>=0&&pos.col+pos.sizeX<=24);
    for(const other of boxes){const overlap=pos.col<other.col+other.sizeX&&pos.col+pos.sizeX>other.col&&pos.row<other.row+other.sizeY&&pos.row+pos.sizeY>other.row;assert.equal(overlap,false,`Overlapping widgets ${id}`);}
    boxes.push(pos);
    for(const ds of w.config.datasources||[]){assert.equal(ds.type,'entity');assert.ok(aliases[ds.entityAliasId]);assert.ok(ds.dataKeys.every(k=>k.type==='timeseries'));}
    for(const ds of w.config.datasources||[]){
      for(const k of ds.dataKeys||[]){
        if(!k.usePostProcessing)continue;
        const render=new Function('time','value','prevValue','timePrev','prevOrigValue',k.postFuncBody);
        if(k.name==='webcam_presence_state'){
          assert.equal(aliases[ds.entityAliasId].filter.entityNameFilter,'DeskBuddy Gateway');
          assert.equal(new Set(['present','absent','unknown'].map(state=>render(0,state))).size,3);
          assert.equal(render(0,null),render(0,'unknown'));
          assert.equal(render(0,'toString'),render(0,'unknown'));
          continue;
        }
        const on=render(0,true),off=render(0,false);assert.notEqual(on,off);
        for(const v of [true,1,'true','1','1.0',' TRUE '])assert.equal(render(0,v),on,`${k.name}: ${String(v)} must be on`);
        for(const v of [false,0,'false','0','0.00',' FALSE '])assert.equal(render(0,v),off,`${k.name}: ${String(v)} must be off`);
        for(const v of [null,undefined,'',NaN,2,{},'unknown'])assert.equal(render(0,v),'—',`${k.name}: unknown data must not be off`);
      }
    }
    if(w.type==='rpc'){
      controls++;
      assert.equal(w.config.targetDevice.type,'entity');
      assert.equal(aliases[w.config.targetDevice.entityAliasId].filter.entityNameFilter,'relay-s3');
      assert.equal(w.config.targetDeviceAliasIds[0],w.config.targetDevice.entityAliasId);
      const s=w.config.settings,p=JSON.parse(s.methodParams);
      assert.equal(s.methodName,'setRelay');assert.equal(s.oneWayElseTwoWay,false);
      assert.equal(s.requestPersistent,false);assert.ok(s.requestTimeout>8000);
      assert.equal(typeof p.value,'boolean');assert.ok(Number.isInteger(p.channel)&&p.channel>=1&&p.channel<=4);
    }
    if(w.type==='alarm')assert.equal(aliases[w.config.alarmSource.entityAliasId].filter.entityNameFilter,'desk-main');
  }
  assert.equal(controls,8);assert.equal(Object.keys(widgets).length,24);
  const presenceCards=Object.values(widgets).filter(w=>w.config.datasources?.[0]?.dataKeys?.[0]?.name.endsWith('_presence_state'));
  assert.deepEqual(presenceCards.map(w=>w.config.datasources[0].dataKeys[0].name),['webcam_presence_state']);
  assert.equal(layout[presenceCards[0].id].sizeX,24);
}
const chain=load('desk_buddy_temperature_rule_chain.json');
assert.equal(chain.ruleChain.root,false);assert.equal(chain.ruleChain.firstRuleNodeId,null);
const {nodes,connections,firstNodeIndex}=chain.metadata;
function route(msg,metadata={deviceName:'desk-main'},msgType='POST_TELEMETRY_REQUEST'){
  let cursor=firstNodeIndex;
  for(let steps=0;steps<10;steps++){
    const node=nodes[cursor];
    if(!node.type.endsWith('TbJsFilterNode'))return node;
    const truth=new Function('msg','metadata','msgType',node.configuration.jsScript)(msg,metadata,msgType);
    const edge=connections.find(c=>c.fromIndex===cursor&&c.type===(truth?'True':'False'));
    if(!edge)return null;
    cursor=edge.toIndex;
  }
  throw Error('Unexpected cycle');
}
assert.ok(route({temperature:31}).type.endsWith('TbCreateAlarmNode'));
assert.equal(route({temperature:30}),null);assert.equal(route({temperature:29.1}),null);
assert.ok(route({temperature:29}).type.endsWith('TbClearAlarmNode'));
assert.ok(route({temperature:0}).type.endsWith('TbClearAlarmNode'));
for(const msg of [{},{temperature:null},{temperature:'33'},{temperature:NaN},{temperature:Infinity}])assert.equal(route(msg),null);
assert.equal(route({temperature:33},{deviceName:'another-device'}),null);
assert.equal(route({temperature:33},{deviceName:'desk-main'},'POST_ATTRIBUTES_REQUEST'),null);
const create=route({temperature:33}),clear=route({temperature:27});
assert.equal(create.configuration.alarmType,clear.configuration.alarmType);
assert.equal(create.configuration.severity,'MAJOR');assert.equal(create.configuration.propagate,false);
const details=new Function('msg','metadata',create.configuration.alarmDetailsBuildJs)({temperature:33,simulated:true},{prevAlarmDetails:'{"count":2}'});
assert.equal(details.count,3);assert.equal(details.temperature,33);assert.equal(details.clearThreshold,29);assert.equal(details.simulated,true);
const cleared=new Function('msg','metadata',clear.configuration.alarmDetailsBuildJs)({temperature:27},{prevAlarmDetails:JSON.stringify(details)});
assert.equal(cleared.count,3);assert.equal(cleared.clearedTemperature,27);
// A single type/originator is updated while hot; dead band holds the existing alarm.
let active=false,created=0,clears=0;
for(const temperature of [28,33,34,30,29.5,29,27]){
  const n=route({temperature});
  if(n?.type.endsWith('TbCreateAlarmNode')){if(!active)created++;active=true;}
  if(n?.type.endsWith('TbClearAlarmNode')&&active){active=false;clears++;}
}
assert.equal(created,1);assert.equal(clears,1);assert.equal(active,false);
console.log('CoreIOT package checks passed: 2 languages, webcam presence, 8 two-way relay controls, aliases/layout and alarm routing.');
