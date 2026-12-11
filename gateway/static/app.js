/* All device state comes from the local gateway. */
const $ = id => document.getElementById(id);
const t = value => window.DeskI18n.t(value);
const lang = (vi,en) => window.DeskI18n.language==='vi'?vi:en;
let state = null, reachable = false, toastTimer, toastMessage='';
const names = ['Đèn bàn', 'Quạt bàn', 'Thiết bị 3', 'Thiết bị 4'];
const localPending = new Set();
let deskScene = null;
const fmtTime = ts => new Date(ts * 1000).toLocaleTimeString(window.DeskI18n.locale, {hour:'2-digit', minute:'2-digit', second:'2-digit'});
const escapeHTML = value => String(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
function toast(message) { toastMessage=message; $('toast').textContent = t(message); $('toast').hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').hidden = true, 4200); }
async function post(path, body) {
  const res = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(5000)});
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Không gửi được yêu cầu');
  return data;
}
async function action(path, body) {
  try { await post(path, body); await refresh(); }
  catch (err) { toast(err.message); }
}
for (let channel=1; channel<=4; channel++) {
  const article = document.createElement('article'); article.className='relay-item';
  article.innerHTML=`<span class="relay-symbol" aria-hidden="true">${channel===1?'☼':channel===2?'✳':'⌁'}</span><div class="relay-info"><strong id="relay-name-${channel}">${t(names[channel-1])}</strong><small id="relay-note-${channel}">${t('Đang kết nối…')}</small></div><button type="button" class="relay-switch" id="relay-${channel}" role="switch" aria-checked="false" aria-label="${t(names[channel-1])}" aria-describedby="relay-note-${channel}" disabled><span class="relay-track" aria-hidden="true"></span></button>`;
  $('relay-list').appendChild(article);
  $(`relay-${channel}`).addEventListener('click', () => toggleRelay(channel));
  $(`desk-relay-${channel}`)?.addEventListener('click', () => toggleRelay(channel));
}

function relayConnected() {
  return reachable && Boolean(state?.devices.find(device => device.id === 'relay-s3')?.online);
}

function relayControl(channel, online = relayConnected()) {
  const reported = state?.relays[channel];
  const value = typeof reported === 'boolean' ? reported : null;
  const pending = localPending.has(channel) || Boolean(
    state?.commands.some(command => command.status === 'pending' && command.params.channel === channel));
  return { value, online, pending };
}

async function toggleRelay(channel) {
  const { value, online, pending } = relayControl(channel);
  if (!online || pending) return;

  localPending.add(channel);
  renderRelays();
  try {
    await post('/api/commands', {
      device: 'relay-s3', method: 'setRelay', params: { channel, value: !value },
      request_id: crypto.randomUUID()
    });
  } catch (err) {
    toast(err.message);
  } finally {
    try {
      // Finish any poll started before the POST, then read the new command and relay state.
      if (refreshing) await refreshing;
      await refresh();
    } finally {
      localPending.delete(channel);
      renderRelays();
    }
  }
}

function renderRelays() {
  const online = relayConnected();
  const indicator = $('desk-link');
  if (indicator) {
    indicator.setAttribute('data-connection', online ? 'online' : state ? 'offline' : 'waiting');
    const status = t(online ? 'Bo relay đã kết nối' : state ? 'Bo relay đang offline' : 'Đang kết nối…');
    if (indicator.textContent !== status) indicator.textContent = status;
  }
  const relays = {};
  for (let channel = 1; channel <= 4; channel++) {
    const control = relayControl(channel, online);
    relays[channel] = control;
    const { value, pending } = control;
    const name = t(names[channel - 1]);
    const note = t(!state ? 'Đang kết nối…' : !online
      ? (value === null ? 'Chưa có dữ liệu' : 'Offline · trạng thái gần nhất')
      : pending ? 'Đang chờ xác nhận…' : value === null ? 'Chưa có dữ liệu' : value ? 'Đang bật' : 'Đang tắt');
    const visualState = !online ? 'offline' : pending ? 'pending' : value === null ? 'unknown' : value ? 'on' : 'off';
    $(`relay-${channel}`).setAttribute('aria-label', name);
    for (const prefix of ['relay', 'desk-relay']) {
      const button = $(`${prefix}-${channel}`);
      if (!button) continue;
      const label = $(`${prefix}-name-${channel}`);
      const detail = $(`${prefix}-note-${channel}`);
      const text = prefix === 'relay' && (visualState === 'on' || visualState === 'off') ? `${note} · relay ${channel}` : note;
      if (label.textContent !== name) label.textContent = name;
      if (detail.textContent !== text) detail.textContent = text;
      button.setAttribute('aria-checked', String(value === true));
      button.setAttribute('data-relay-state', visualState);
      button.disabled = !online || pending;
    }
  }
  deskScene?.setRelays(relays);
}
$('scenario').addEventListener('change',e=>action('/api/simulation',{scenario:e.target.value}));
$('auto-off').addEventListener('change',e=>action('/api/simulation',{auto_off:e.target.checked}));
$('timer-start').addEventListener('click',()=>action('/api/pomodoro',{action:state?.pomodoro.status==='running'?'pause':'start',minutes:Number($('timer-duration').value)}));
$('timer-reset').addEventListener('click',()=>action('/api/pomodoro',{action:'reset',minutes:Number($('timer-duration').value)}));
$('chart-metric').addEventListener('change',()=>drawChart());
$('cloud-tls').addEventListener('change',e=>{$('cloud-port').value=e.target.checked?'8883':'1883';});
$('cloud-form').addEventListener('submit',async e=>{
  e.preventDefault(); $('cloud-connect').disabled=true;
  try {
    await post('/api/cloud/connect',{host:$('cloud-host').value.trim(),port:Number($('cloud-port').value),tls:$('cloud-tls').checked,token:$('cloud-token').value});
    toast('Đã nhận cấu hình. Đang chờ broker kết nối.');
  } catch(err){toast(err.message);}
  finally{$('cloud-token').value=''; await refresh();}
});
$('cloud-disconnect').addEventListener('click',()=>action('/api/cloud/disconnect',{}));

let aiVideosLoaded=false, aiPolicyLoaded=false, aiPreviewSeen=null;
async function loadAIVideos(){
  try {
    const response=await fetch('/api/ai/sources',{signal:AbortSignal.timeout(4000)});
    if(!response.ok)throw Error('AI adapter chưa sẵn sàng');
    const data=await response.json(), selected=$('ai-video').value;
    $('ai-video').replaceChildren();
    const files=Array.isArray(data.videos)?data.videos:[];
    for(const name of files){const option=document.createElement('option');option.value=name;option.textContent=name;$('ai-video').appendChild(option);}
    if(!files.length){const option=document.createElement('option');option.value='';option.textContent=t('Chưa có video');$('ai-video').appendChild(option);}
    if(files.includes(selected))$('ai-video').value=selected;
    aiVideosLoaded=true;
  }catch(err){toast(err.message);}
}
$('ai-source').addEventListener('change',()=>{
  $('ai-camera-field').hidden=$('ai-source').value!=='camera';
  $('ai-video-field').hidden=$('ai-source').value!=='video';
});
$('ai-reload').addEventListener('click',loadAIVideos);
$('ai-form').addEventListener('submit',async e=>{
  e.preventDefault();$('ai-start').disabled=true;
  const source=$('ai-source').value;
  await action('/api/ai/start',source==='camera'?{source,camera:Number($('ai-camera').value)}:{source,file:$('ai-video').value});
});
$('ai-stop').addEventListener('click',()=>action('/api/ai/stop',{}));
$('ai-policy-form').addEventListener('submit',async e=>{
  e.preventDefault();
  try{await post('/api/ai/policy',{away_after_s:Number($('ai-away-after').value),auto_off:$('ai-auto-off').checked});toast('Đã lưu quy tắc AI');}
  catch(err){toast(err.message);}finally{await refresh();}
});
function renderAI(){
  const ai=state?.ai;
  if(!ai){$('ai-status').textContent=t('Cần chạy gateway có AI');for(const id of ['ai-start','ai-stop','ai-policy-save','ai-reload'])$(id).disabled=true;return;}
  if(!aiVideosLoaded)loadAIVideos();
  if(!aiPolicyLoaded){$('ai-away-after').value=ai.policy.away_after_s;$('ai-auto-off').checked=ai.policy.auto_off;aiPolicyLoaded=true;}
  const active=['starting','running','stale','stopping'].includes(ai.status),fresh=reachable&&ai.telemetry.ai_online;
  for(const id of ['ai-source','ai-video','ai-camera','ai-start'])$(id).disabled=!reachable||active;
  $('ai-stop').disabled=!reachable||!active;
  $('ai-policy-save').disabled=!reachable;$('ai-reload').disabled=!reachable;
  const statuses={disabled:'Chưa bật AI',starting:'Đang mở nguồn hình',running:'AI đang chạy',stale:'Mất khung hình mới',completed:'Đã hết video',stopped:'AI đã dừng',stopping:'Đang dừng nguồn hình',error:'Lỗi nguồn hình AI'};
  $('ai-status').textContent=t(statuses[ai.status]||'Chưa bật AI');
  $('ai-presence-label').textContent=t(ai.replay?'Video phát lại':'Webcam');
  $('ai-presence').textContent=t(!fresh||ai.presence===null?'Chưa xác định':ai.presence?'Có người được phát hiện':'Chưa phát hiện người');
  $('ai-count').textContent=fresh?String(ai.count):'--';
  $('ai-latency').textContent=fresh?`${ai.inference_ms} ms`:'--';
  $('ai-absence').textContent=fresh&&ai.presence===false?`${ai.absence_s} s`:'--';
  $('ai-error').hidden=!ai.error;$('ai-error').textContent=t(ai.error||'');
  const model=ai.model==='opencv-hog-svm+yunet-2023mar'?'HOG + SVM + YuNet':'HOG + SVM';
  $('ai-provenance').textContent=`${model} · ${t(!ai.source?'Chưa chọn nguồn':ai.replay?'Video phát lại':'Webcam trực tiếp')} · ${t('Ngưỡng xác nhận')}: ${ai.policy.confirm_samples} ${t('mẫu liên tiếp')}`;
  const haveImage=reachable&&ai.last_seen!==null&&['running','stale','completed'].includes(ai.status);
  $('ai-preview').hidden=!haveImage;$('ai-preview-note').hidden=haveImage;
  if(haveImage&&aiPreviewSeen!==ai.last_seen){$('ai-preview').src=`/api/ai/preview.jpg?v=${ai.last_seen}`;aiPreviewSeen=ai.last_seen;}
  if(!haveImage){$('ai-preview').removeAttribute('src');aiPreviewSeen=null;}
  const labels={ai_started:'Bắt đầu phiên AI',ai_stopped:'Đã dừng phiên AI',ai_completed:'Đã hết video',ai_error:'Lỗi nguồn hình AI',ai_stale:'Mất khung hình mới',ai_present:'Có người được phát hiện',ai_absent:'Chưa phát hiện người',ai_away:'Vượt ngưỡng không phát hiện người',temperature_high:'Nhiệt độ vượt ngưỡng',temperature_normal:'Nhiệt độ đã về bình thường'};
  $('ai-events').innerHTML=(state.detected_events||[]).map(event=>`<div class="event-item"><span class="event-dot ${event.kind==='ai_away'||event.kind==='temperature_high'?'warning':''}"></span><div>${escapeHTML(t(labels[event.kind]||event.kind))} · ${escapeHTML(event.source)}${event.data.replay?` · ${t('Video phát lại')}`:''}<time>${fmtTime(event.ts)}</time></div></div>`).join('')||`<p class="empty">${t('Chưa có sự kiện AI')}</p>`;
}
document.querySelectorAll('nav a').forEach(a=>a.addEventListener('click',()=>{document.querySelectorAll('nav a').forEach(n=>n.classList.remove('active'));a.classList.add('active');}));
function drawChart() {
  if (!state) return;
  const key=$('chart-metric').value, rows=state.history.filter(r=>Number.isFinite(r[key])), unit={temperature:'°C',humidity:'%',light:'%'}[key];
  const sensorOnline=state.devices.find(d=>d.id==='desk-main').online&&reachable;
  $('chart-value').textContent=sensorOnline&&Number.isFinite(state.sensors[key])?`${state.sensors[key].toLocaleString(window.DeskI18n.locale)} ${unit}`:t(sensorOnline?'Chưa có dữ liệu':'Đang offline');
  $('sample-count').textContent=state.mode==='hardware'?lang(`${rows.length} mẫu từ USB`,`${rows.length} USB samples`):lang(`${rows.length} mẫu · mỗi 2 giây`,`${rows.length} samples · every 2 seconds`);
  $('history-start').textContent=rows.length?fmtTime(rows[0].ts):'--:--';
  $('history-end').textContent=rows.length?fmtTime(rows[rows.length-1].ts):'--:--';
  if (!rows.length) { $('chart-line').setAttribute('d',''); $('chart-area').setAttribute('d',''); return; }
  const values=rows.map(r=>r[key]), min=Math.min(...values), max=Math.max(...values), pad=Math.max((max-min)*.2,key==='light'?5:1), lo=min-pad, hi=max+pad;
  const start=rows[0].ts, end=rows[rows.length-1].ts;
  const pts=rows.map(r=>[40+(end===start?0:(r.ts-start)/(end-start))*590,140-(r[key]-lo)/(hi-lo)*125]);
  const path=pts.map((p,i)=>`${i?'L':'M'}${p[0].toFixed(2)},${p[1].toFixed(2)}`).join(' ');
  $('chart-line').setAttribute('d',path);
  $('chart-area').setAttribute('d',`${path} L${pts[pts.length-1][0]},145 L${pts[0][0]},145 Z`);
  $('chart-grid').innerHTML=[0,.5,1].map(t=>`<line x1="40" x2="630" y1="${140-t*125}" y2="${140-t*125}" stroke="#edf0e7" stroke-dasharray="3 5"/><text x="0" y="${144-t*125}" font-size="9" fill="#9da58f">${(lo+t*(hi-lo)).toFixed(key==='light'?0:1)}</text>`).join('');
}
function render() {
  renderAI();
  const controls=['scenario','auto-off','timer-start','timer-reset','timer-duration','cloud-connect','cloud-disconnect'];
  controls.forEach(id=>$(id).disabled=!reachable);
  $('connection-error').hidden=reachable;
  $('live-status').textContent=t(reachable?'Gateway đang hoạt động':'Mất kết nối');
  $('gateway-note').textContent=reachable?`${t('Đang chạy')} · ${location.host}`:t('Chưa liên lạc được');
  renderRelays();
  if (!state) return;
  const hardware=state.mode==='hardware';
  document.querySelector('.simulation-badge').textContent=t(hardware?'CHẾ ĐỘ PHẦN CỨNG':'CHẾ ĐỘ GIẢ LẬP');
  $('mode-note').textContent=hardware?lang(`USB Serial: ${state.transport?.port||'--'} · ${state.transport?.status||'waiting'}. Cảm biến chỉ hiện khi có dữ liệu từ board.`,`USB Serial: ${state.transport?.port||'--'} · ${state.transport?.status||'waiting'}. Sensor readings require board telemetry.`):t('Các công tắc đang điều khiển thiết bị giả lập.');
  document.querySelector('.relay-list').closest('section').querySelector('.small-badge').textContent=hardware?'ESP32-S3 · ESP-NOW':t('NODE RELAY · GIẢ LẬP');
  document.querySelector('.relay-list').closest('section').querySelector('.fine-print').textContent=t(hardware?'ACK xác nhận GPIO của bo relay; chưa đo trạng thái tải.':'Trạng thái chỉ đổi sau khi thiết bị giả xác nhận lệnh.');
  for(const id of ['scenario','auto-off'])$(id).disabled=!reachable||hardware;
  const online=state.devices.find(d=>d.id==='desk-main').online && reachable;
  const sensorSimulated=state.devices.find(d=>d.id==='desk-main').simulated??!hardware;
  document.querySelector('.metrics').setAttribute('aria-label',t(sensorSimulated?'Dữ liệu cảm biến giả lập':'Dữ liệu cảm biến từ board'));
  $('chart').setAttribute('aria-label',t('Biểu đồ dữ liệu theo thời gian'));
  for(const key of ['humidity','light'])$(`${key}-note`).textContent=t(!online?'Thiết bị đang offline':!Number.isFinite(state.sensors[key])?'Chưa có dữ liệu':sensorSimulated?'Dữ liệu cảm biến giả lập':'Dữ liệu cảm biến từ board');
  for(const key of ['temperature','humidity','light']) $(key).textContent=online&&Number.isFinite(state.sensors[key])?state.sensors[key].toLocaleString(window.DeskI18n.locale):'--';
  $('temperature-note').textContent=t(!online?'Thiết bị đang offline':!Number.isFinite(state.sensors.temperature)?'Chưa có dữ liệu':state.sensors.temperature>30?'Vượt ngưỡng cảnh báo 30 °C':'Dưới ngưỡng cảnh báo 30 °C');
  const presenceKnown=typeof state.sensors.presence==='boolean';
  $('presence').textContent=!online?'Offline':!presenceKnown?'--':t(state.sensors.presence?'Đang ở bàn':'Đã rời bàn');
  $('presence-note').textContent=t(!online?'Chờ thiết bị kết nối lại':!presenceKnown?'Chưa có dữ liệu':state.sensors.presence?'Chúc bạn một phiên làm việc tốt':'Một chút nghỉ ngơi cũng cần thiết');
  if(state.ai?.source&&!['disabled','stopped'].includes(state.ai.status)){
    const aiFresh=reachable&&state.ai.telemetry.ai_online,known=aiFresh&&typeof state.ai.presence==='boolean';
    $('presence').textContent=known?t(state.ai.presence?'Có người được phát hiện':'Chưa phát hiện người'):'--';
    $('presence-note').textContent=`AI · ${t(state.ai.replay?'Video phát lại':'Webcam trực tiếp')} · ${t(known?'Nhận diện':'Chưa xác định')}`;
  }
  $('scenario').value=state.simulation.scenario; $('auto-off').checked=state.simulation.auto_off;
  const p=state.pomodoro;
  $('timer-time').textContent=`${String(Math.floor(p.remaining/60)).padStart(2,'0')}:${String(p.remaining%60).padStart(2,'0')}`;
  $('timer-status').textContent=t({idle:'Sẵn sàng tập trung',running:'Tập trung vào điều quan trọng',paused:'Đang tạm dừng',finished:'Hoàn thành. Nghỉ một chút nhé!'}[p.status]);
  $('timer-start').textContent=t(p.status==='running'?'Tạm dừng':p.status==='paused'?'Tiếp tục':'Bắt đầu');
  $('timer-duration').disabled=!reachable||p.status==='running'||p.status==='paused';
  $('timer-progress').setAttribute('stroke-dashoffset',String(490.09*(1-p.remaining/p.duration)));
  $('session-count').textContent=lang(`${p.sessions} phiên`,`${p.sessions} ${p.sessions===1?'session':'sessions'}`);
  $('device-count').textContent=`${reachable?state.devices.filter(d=>d.online).length:0} / 2 online`;
  $('device-list').replaceChildren();
  for(const d of state.devices) {
    const item=document.createElement('div');item.className='device-item';
    item.innerHTML=`<span class="device-state ${d.online&&reachable?'':'off'}"></span><div><strong>${escapeHTML(t(d.name))}</strong><small>${escapeHTML(d.id)} · ${d.online&&reachable?'online':'offline'} · ${t((d.simulated??!hardware)?'giả lập':'phần cứng')}</small></div>`;
    const btn=document.createElement('button');btn.textContent=hardware?'USB / ESP-NOW':t(d.enabled?'Ngắt giả lập':'Bật giả lập');btn.disabled=!reachable||hardware;
    btn.setAttribute('aria-label',`${btn.textContent} ${d.id}`);
    btn.addEventListener('click',()=>action('/api/simulation',{device:d.id,enabled:!d.enabled}));
    item.appendChild(btn);$('device-list').appendChild(item);
  }
  $('cloud-status').textContent=t(state.cloud.message)+(state.cloud.last_publish?lang(` · gửi gần nhất ${fmtTime(state.cloud.last_publish)}`,` · last sent ${fmtTime(state.cloud.last_publish)}`):'');
  $('cloud-result').textContent=t(state.cloud.message);
  const ack=state.cloud.last_broker_ack;
  const gatewayAck=state.cloud.last_gateway_ack;
  $('cloud-ack').textContent=state.cloud.status==='connected'
    ?lang(`Broker xác nhận: ${ack?fmtTime(ack):'đang chờ'} · heartbeat gateway: ${gatewayAck?fmtTime(gatewayAck):'đang chờ'}`,
          `Broker ACK: ${ack?fmtTime(ack):'pending'} · gateway heartbeat: ${gatewayAck?fmtTime(gatewayAck):'pending'}`):'';
  $('cloud-disconnect').disabled=!reachable||state.cloud.status==='disabled';
  $('command-list').innerHTML=state.commands.length?state.commands.slice(0,8).map(c=>`<tr><td>${fmtTime(c.created)}</td><td>${t(c.params.value?'Bật':'Tắt')} ${escapeHTML(t(names[c.params.channel-1]))}${c.source==='rule'?` · ${t('tự động')}`:c.source==='coreiot'?' · CoreIOT':''}</td><td><span class="status-chip ${c.status}" title="${escapeHTML(t(c.message))}">${t({pending:'Chờ xác nhận',acknowledged:'Đã xác nhận',failed:'Thất bại',timed_out:'Hết thời gian'}[c.status])}</span></td></tr>`).join(''):`<tr><td colspan="3" class="empty">${t('Chưa có lệnh. Thử bật đèn bàn ở phía trên.')}</td></tr>`;
  $('event-list').innerHTML=state.events.slice(0,5).map(e=>`<div class="event-item"><span class="event-dot ${escapeHTML(e.kind)}"></span><div>${escapeHTML(t(e.message))}<time>${fmtTime(e.ts)}</time></div></div>`).join('');
  drawChart();
}
let refreshing = null;
function refresh() {
  if (refreshing) return refreshing;
  refreshing = (async () => {
    try {
      const response = await fetch('/api/state', { signal: AbortSignal.timeout(4000) });
      if (!response.ok) throw new Error('Gateway unavailable');
      state = await response.json();
      reachable = true;
    } catch {
      reachable = false;
    } finally {
      refreshing = null;
      render();
    }
  })();
  return refreshing;
}
function clock() { const now=new Date();$('today').textContent=now.toLocaleDateString(window.DeskI18n.locale,{weekday:'short',day:'numeric',month:'long'});$('clock').textContent=now.toLocaleTimeString(window.DeskI18n.locale,{hour:'2-digit',minute:'2-digit'}); }
window.addEventListener('deskbuddy:languagechange',()=>{clock();render();if(!$('toast').hidden)$('toast').textContent=t(toastMessage);});
clock();refresh();setInterval(refresh,1000);setInterval(clock,1000);
const deskStage = $('desk-stage');
if (deskStage?.querySelector('canvas')?.getContext) {
  import('/desk-scene.js').then(({ createDeskScene }) => {
    deskScene = createDeskScene(deskStage, toggleRelay);
    renderRelays();
  }).catch(() => {
    deskStage.querySelector('.desk-fallback').hidden = false;
  });
}
