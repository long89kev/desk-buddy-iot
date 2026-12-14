const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const chain=JSON.parse(fs.readFileSync(path.join(__dirname,'../coreiot/import/desk_buddy_ai_absence_email_rule_chain.json'),'utf8'));
const {nodes,connections}=chain.metadata;
const now=1800000000000;
const run=(index,msg,msgType='POST_TELEMETRY_REQUEST',metadata={deviceName:'DeskBuddy Gateway'})=>new Function('msg','metadata','msgType','Date',nodes[index].configuration.jsScript)(msg,metadata,msgType,{now:()=>now});
const live={ai_online:true,ai_replay:false,ai_simulated:false,ai_source:'camera',ai_presence:false,
  ai_frame_ts_ms:now,ai_absence_s:30,ai_away_threshold_s:30};
assert.equal(chain.ruleChain.root,false);
assert.equal(run(0,live),true);assert.equal(run(1,live),true);
for(const changed of [{ai_replay:true},{ai_online:false},{ai_simulated:true},{ai_source:'video'},
  {ai_presence:null},{ai_frame_ts_ms:now-16000},{ai_frame_ts_ms:now+16000}])assert.equal(run(0,{...live,...changed}),false);
assert.equal(run(0,live,'ALARM'),false);
assert.equal(run(0,live,'POST_TELEMETRY_REQUEST',{deviceName:'relay-s3'}),false);
for(const changed of [{ai_absence_s:29.9},{ai_absence_s:'30'},{ai_absence_s:NaN},{ai_away_threshold_s:0},{ai_away_threshold_s:Infinity}])assert.equal(run(1,{...live,...changed}),false);
assert.equal(run(3,{...live,ai_presence:true}),true);assert.equal(run(3,live),false);
assert.equal(run(5,live),false,'Unconfigured email must remain disabled');
assert.ok(connections.some(e=>e.fromIndex===2&&e.toIndex===5&&e.type==='Created'));
assert.ok(!connections.some(e=>e.fromIndex===2&&e.type==='Updated'),'Updates must not send duplicate emails');
assert.ok(connections.some(e=>e.fromIndex===6&&e.toIndex===7&&e.type==='Success'));
assert.match(nodes[6].configuration.toTemplate,/@example\.invalid$/);
assert.equal(nodes[7].type,'org.thingsboard.rule.engine.mail.TbSendEmailNode');
const details=new Function('msg','metadata',nodes[2].configuration.alarmDetailsBuildJs)(live,{});
assert.equal(details.absence_s,30);assert.equal(details.replay,false);
console.log('AI alert package checks passed: fresh live source only, threshold, recovery, Created-only email, disabled credentials and correct mail chain.');
