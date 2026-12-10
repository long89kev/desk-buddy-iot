// Execute app.js against hardware snapshots, including online nodes with no sensor telemetry.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
function element(){return {textContent:'',innerHTML:'',value:'',hidden:false,disabled:false,attrs:{},children:[],
  setAttribute(k,v){this.attrs[k]=v;},removeAttribute(k){delete this.attrs[k];},addEventListener(){},appendChild(v){this.children.push(v);},replaceChildren(){this.children=[];},
  closest(){return this;},querySelector(){return element();}};}
const nodes=new Map();const get=id=>{if(!nodes.has(id))nodes.set(id,element());return nodes.get(id);};
get('chart-metric').value='temperature';
const badge=element();
const document={getElementById:get,createElement:element,querySelectorAll:()=>[],querySelector:s=>s==='.simulation-badge'?badge:element()};
let reply={mode:'hardware',transport:{port:'COM99',status:'disconnected'},devices:[
  {id:'desk-main',name:'Yolo UNO',online:false,simulated:false},{id:'relay-s3',name:'ESP32-S3',online:false,simulated:false}],
  sensors:{},relays:{'1':null,'2':null,'3':null,'4':null},history:[],commands:[],events:[],
  simulation:{scenario:'normal',auto_off:false},cloud:{message:'Chưa cấu hình',status:'disabled'},
  pomodoro:{status:'idle',remaining:1500,duration:1500,sessions:0}};
const intervals=[];
const context={document,window:{DeskI18n:{t:x=>x,language:'vi',locale:'vi-VN'},addEventListener(){}},
  location:{host:'127.0.0.1:8766'},fetch:async()=>({ok:true,json:async()=>reply}),
  AbortSignal,setTimeout,clearTimeout,setInterval:fn=>intervals.push(fn),console};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../gateway/static/app.js'),'utf8'),context);
(async()=>{
  await new Promise(setImmediate);
  assert.equal(badge.textContent,'CHẾ ĐỘ PHẦN CỨNG');
  assert.equal(get('temperature').textContent,'--');
  assert.equal(get('relay-note-1').textContent,'Chưa có dữ liệu');
  assert.equal(get('relay-1').disabled,true);
  assert.equal(get('desk-relay-note-1').textContent,'Chưa có dữ liệu');
  assert.equal(get('desk-relay-1').disabled,true);
  assert.equal(get('scenario').disabled,true);assert.equal(get('auto-off').disabled,true);
  reply={...reply,devices:reply.devices.map(d=>({...d,online:true}))};
  await intervals[0]();
  assert.equal(get('temperature-note').textContent,'Chưa có dữ liệu');
  assert.equal(get('presence').textContent,'--');assert.equal(get('chart-value').textContent,'Chưa có dữ liệu');
  reply={...reply,sensors:{temperature:28},relays:{'1':true,'2':false,'3':false,'4':false},
    history:[{ts:1,humidity:60},{ts:2,temperature:28}],
    commands:[{created:2,params:{channel:1,value:true},source:'dashboard',status:'failed',message:'Relay board rejected command'}]};
  await intervals[0]();
  assert.equal(get('temperature').textContent,'28');assert.equal(get('humidity').textContent,'--');
  assert.equal(get('relay-1').attrs['aria-checked'],'true');
  assert.match(get('relay-note-1').textContent,/Đang bật/);assert.match(get('command-list').innerHTML,/Thất bại/);
  assert.equal(get('desk-relay-1').attrs['aria-checked'],'true');
  assert.equal(get('desk-relay-note-1').textContent,'Đang bật');
  reply={...reply,commands:[{created:3,params:{channel:1,value:false},source:'dashboard',status:'pending',message:''}]};
  await intervals[0]();
  for(const id of ['relay-1','desk-relay-1']){
    assert.equal(get(id).attrs['aria-checked'],'true');
    assert.equal(get(id).attrs['data-relay-state'],'pending');
    assert.equal(get(id).disabled,true);
  }
  reply={...reply,commands:[]};
  assert.doesNotMatch(get('chart-line').attrs.d,/NaN|undefined/);
  reply={...reply,ai:{status:'running',source:'video',replay:true,presence:false,count:0,inference_ms:22,last_seen:123,
    absence_s:6,error:null,telemetry:{ai_online:true},policy:{away_after_s:5,confirm_samples:3,auto_off:false}},
    detected_events:[{kind:'ai_away',source:'gateway-ai',ts:123,data:{replay:true}}]};
  await intervals[0]();
  assert.equal(get('ai-presence').textContent,'Chưa phát hiện người');
  assert.equal(get('ai-presence-label').textContent,'Video phát lại');
  assert.equal(get('presence').textContent,'Chưa phát hiện người');
  assert.match(get('ai-events').innerHTML,/Video phát lại/);assert.equal(get('ai-start').disabled,true);
  reply={...reply,ai:{...reply.ai,status:'stale',presence:null,telemetry:{ai_online:false}}};
  await intervals[0]();assert.equal(get('ai-presence').textContent,'Chưa xác định');assert.equal(get('ai-absence').textContent,'--');assert.equal(get('presence').textContent,'--');
  reply={...reply,ai:{...reply.ai,status:'stopped'}};
  await intervals[0]();assert.equal(get('ai-preview').hidden,true);assert.equal(get('ai-start').disabled,false);
  console.log('Hardware dashboard checks passed: missing samples, unknown relays, mode labels, disabled simulation controls, GPIO reports and failed ACK.');
})().catch(e=>{console.error(e);process.exitCode=1;});
