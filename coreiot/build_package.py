"""Build CoreIOT/ThingsBoard import artifacts from public upstream export examples."""
import copy
import json
import uuid
from pathlib import Path

ROOT=Path(__file__).parent
REF=ROOT/'references'
OUT=ROOT/'import'
OUT.mkdir(exist_ok=True)
def load(name):return json.loads((REF/(name+'.json')).read_text(encoding='utf-8'))
def write(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def uid(name):return str(uuid.uuid5(uuid.NAMESPACE_URL,'deskbuddy/coreiot/'+name))
ALIASES={name:uid('alias/'+name) for name in ('desk-main','relay-s3','DeskBuddy Gateway')}

def key(name,label,color='#3e6c53',units='',boolean=None):
    result={'name':name,'type':'timeseries','label':label,'color':color,'settings':{},'units':units,'decimals':1}
    if boolean:
        # Latest-value widgets can receive booleans, their string form, or numeric 0/1.
        body=('var v = typeof value === "string" ? value.trim().toLowerCase() : value;\n'
              'if (v === true || v === 1 || v === "true" || (typeof v === "string" && /^1(?:\\.0+)?$/.test(v))) return '+json.dumps(boolean[0],ensure_ascii=False)+';\n'
              'if (v === false || v === 0 || v === "false" || (typeof v === "string" && /^0(?:\\.0+)?$/.test(v))) return '+json.dumps(boolean[1],ensure_ascii=False)+';\n'
              'return "—";')
        result.update(usePostProcessing=True,postFuncBody=body)
    return result

def dashboard(language):
    vi=language=='vi'
    def tr(v,e):return v if vi else e
    title='Desk Buddy — '+tr('Góc bàn thông minh','Smart workspace')
    base=load('thermostat_dashboard')
    config=copy.deepcopy(base['configuration'])
    config['widgets']={}
    config['entityAliases']={aid:{'id':aid,'alias':name,'filter':{'type':'entityName','resolveMultiple':False,'entityType':'DEVICE','entityNameFilter':name}} for name,aid in ALIASES.items()}
    positions={}
    def add(tag,reference,title,x,y,w,h,source=None,data_keys=None,extra=None):
        upstream=load(reference);descriptor=upstream['descriptor'];cfg=json.loads(descriptor['defaultConfig'])
        cfg.update(title=title,showTitle=True,backgroundColor='#ffffff',color='#263b30',padding='12px',dropShadow=False,
                   enableFullscreen=True,actions={},widgetStyle={'border-radius':'10px'},titleStyle={'fontSize':'15px','fontWeight':500})
        cfg['datasources']=[{'type':'entity','entityAliasId':ALIASES[source],'name':source,'dataKeys':data_keys or []}] if source else []
        cfg['useDashboardTimewindow']=descriptor['type']=='timeseries'
        cfg['showLegend']=False
        if extra:
            for k,v in extra.items():cfg[k]=v
        wid=uid(language+'/'+tag)
        bundle,alias=upstream['fqn'].split('.',1)
        config['widgets'][wid]={'id':wid,'isSystemType':True,'typeFullFqn':'system.'+upstream['fqn'],
            'bundleAlias':bundle,'typeAlias':alias,'type':descriptor['type'],'title':title,'sizeX':w,'sizeY':h,'config':cfg}
        positions[wid]={'sizeX':w,'sizeY':h,'row':y,'col':x,'mobileOrder':len(positions)}
        return cfg
    banner=add('intro','html_card',title,0,0,24,3,extra={'showTitle':False})
    banner['settings']={'cardHtml':f'<div class="desk-header"><h1>{title}</h1><p>'+tr(
        'Dữ liệu GIẢ LẬP · Relay chỉ đổi trạng thái sau xác nhận · Nhiệt độ >30 °C tạo alarm, ≤29 °C clear.',
        'SIMULATED readings · Relay states update after acknowledgement · Alarm above 30 °C, clear at or below 29 °C.')+'</p></div>',
        'cardCss':'.desk-header {padding:8px 12px;color:#294d39}.desk-header h1 {font-size:28px;margin:0 0 9px;font-weight:500}.desk-header p {font-size:13px;line-height:1.6;margin:0;color:#72836b}'}
    metrics=[('temperature',tr('Nhiệt độ','Temperature'),'°C','#c18e60'),('humidity',tr('Độ ẩm','Humidity'),'%', '#6e9ca5'),
             ('light',tr('Ánh sáng','Light'),'%','#ae9c54'),('presence',tr('Hiện diện','Presence'),'','#5a855c')]
    for i,(metric,label,unit,color) in enumerate(metrics):
        boolean=(tr('Ở bàn','At desk'),tr('Rời bàn','Away')) if metric=='presence' else None
        cfg=add('metric/'+metric,'simple_card',label,i*6,3,6,4,'desk-main',[key(metric,label,color,unit,boolean)])
        cfg.update(units=unit,decimals=1 if metric in ('temperature','humidity') else 0)
        cfg['settings']={'labelPosition':'top'}
    for i,(metric,label,unit,color) in enumerate(metrics[:3]):
        x,y,w,h=(0,7,12,7) if i==0 else (12,7,12,7) if i==1 else (0,14,12,6)
        cfg=add('chart/'+metric,'timeseries_line_chart',label+' · '+tr('30 phút gần nhất','last 30 minutes'),x,y,w,h,'desk-main',[key(metric,label,color,unit)])
        cfg['settings']['yaxis']['title']=unit
        cfg['settings']['yaxis']['tickDecimals']=1 if metric!='light' else 0
        cfg['settings']['showLegend']=False
    for name,label,xx in [('gateway_online',tr('Gateway đang chạy','Gateway running'),12),('connected_devices',tr('Node đang online','Online nodes'),18)]:
        boolean=(tr('Đang chạy','Running'),tr('Đã dừng','Stopped')) if name=='gateway_online' else None
        cfg=add('gateway/'+name,'simple_card',label,xx,14,6,6,'DeskBuddy Gateway',[key(name,label,boolean=boolean)])
        cfg.update(units='',decimals=0);cfg['settings']={'labelPosition':'top'}
    for channel in range(1,5):
        col=(channel-1)*6
        label=tr(['Đèn bàn','Quạt bàn','Relay 3','Relay 4'][channel-1],['Desk lamp','Desk fan','Relay 3','Relay 4'][channel-1])
        cfg=add('relay-state/'+str(channel),'simple_card',label+' · '+tr('đã xác nhận','reported'),col,20,6,3,'relay-s3',
                [key('relay_'+str(channel),label,boolean=(tr('BẬT','ON'),tr('TẮT','OFF')))])
        cfg.update(units='',decimals=0);cfg['settings']={'labelPosition':'top'}
        for value in (True,False):
            action=tr('Bật','On') if value else tr('Tắt','Off')
            cfg=add('rpc/'+str(channel)+'/'+str(value),'rpc_button',label+' — '+action,col+(0 if value else 3),23,3,3,
                    extra={'showTitle':False,'targetDevice':{'type':'entity','entityAliasId':ALIASES['relay-s3']},
                           'targetDeviceAliasIds':[ALIASES['relay-s3']],'datasources':[]})
            cfg.pop('targetDeviceAliases',None)
            cfg['settings'].update(requestTimeout=10000,oneWayElseTwoWay=False,buttonText=label+' · '+action,
                methodName='setRelay',methodParams=json.dumps({'channel':channel,'value':value}),
                requestPersistent=False,showError=True,styleButton={'isRaised':True,'isPrimary':False,
                'bgColor':'#3e6c53' if value else '#edf1e7','textColor':'#ffffff' if value else '#3e6c53'})
    present, absent, unknown = tr('Có người','Present'), tr('Chưa phát hiện người','No person detected'), tr('Chưa xác định','Unknown')
    labels = json.dumps({'present':present, 'absent':absent, 'unknown':unknown}, ensure_ascii=False)
    for col, name, label in [(0,'webcam_presence_state',tr('Webcam trực tiếp','Live webcam'))]:
        data_key = key(name,label)
        data_key.update(usePostProcessing=True,postFuncBody=(
            'var labels = ' + labels + ';\n'
            'return ["present", "absent", "unknown"].indexOf(value) >= 0 ? labels[value] : labels.unknown;'))
        cfg=add('gateway/'+name,'simple_card',label,col,26,24,4,'DeskBuddy Gateway',[data_key])
        cfg.update(units='',decimals=0);cfg['settings']={'labelPosition':'top'}
    alarm=copy.deepcopy(next(iter(base['configuration']['widgets'].values())))
    aid=uid(language+'/alarms');alarm.update(id=aid,typeFullFqn='system.alarm_widgets.alarms_table',title=tr('Cảnh báo nhiệt độ','Temperature alarms'))
    alarm['config'].update(title=alarm['title'],backgroundColor='#ffffff',dropShadow=False,alarmSearchStatus='ANY',alarmsPollingInterval=5)
    alarm['config']['alarmSource']['entityAliasId']=ALIASES['desk-main']
    alarm['config']['settings'].update(allowClear=False,allowAcknowledgment=True)
    alarm['config']['alarmSource']['dataKeys']=[k for k in alarm['config']['alarmSource']['dataKeys'] if k['name'] not in ('details.count','details.clearedTemperature')]
    for k in alarm['config']['alarmSource']['dataKeys']:
        if k['name']=='details.temperature':k['label']=tr('Nhiệt độ sự kiện','Event temperature')
    config['widgets'][aid]=alarm;positions[aid]={'sizeX':24,'sizeY':9,'row':30,'col':0,'mobileOrder':len(positions)}
    config['states']={'default':{'name':title,'root':True,'layouts':{'main':{'widgets':positions,'gridSettings':{
        'backgroundColor':'#f4f6ef','color':'#263b30','columns':24,'margins':[10,10],'backgroundSizeMode':'100%'}}}}}
    config['timewindow']={'displayValue':'','selectedTab':0,'realtime':{'interval':2000,'timewindowMs':1800000},
                          'aggregation':{'type':'AVG','limit':1000}}
    config['settings'].update(showTitle=True,showDashboardTimewindow=True,showEntitiesSelect=False,toolbarAlwaysOpen=True)
    return {'title':title,'name':title,'configuration':config}

def chain():
    base=load('alarm_chain')
    result=copy.deepcopy(base)
    result['ruleChain'].update(name='Desk Buddy - Temperature alarm',root=False,debugMode=False)
    def node(name,kind,script,x,y):
        return {'name':name,'type':'org.thingsboard.rule.engine.filter.TbJsFilterNode','debugMode':False,
            'additionalInfo':{'layoutX':x,'layoutY':y},'configuration':{'scriptLang':'JS','jsScript':script}}
    nodes=[node('Desk Buddy sensor telemetry','filter',
        "return msgType === 'POST_TELEMETRY_REQUEST' && metadata.deviceName === 'desk-main' && typeof msg.temperature === 'number' && isFinite(msg.temperature);",220,160),
        node('Temperature above 30 C','filter','return msg.temperature > 30;',480,160),
        node('Temperature at or below 29 C','filter','return msg.temperature <= 29;',730,290)]
    create=copy.deepcopy(base['metadata']['nodes'][1])
    create.update(name='Create or update high temperature alarm',additionalInfo={'layoutX':770,'layoutY':80})
    create['configuration'].update(alarmType='DeskBuddy High Temperature',severity='MAJOR',propagate=False,
        alarmDetailsBuildJs="var details = {temperature: msg.temperature, createThreshold: 30, clearThreshold: 29, simulated: msg.simulated === true};\nvar previous = metadata.prevAlarmDetails ? JSON.parse(metadata.prevAlarmDetails) : {};\ndetails.count = (Number(previous.count) || 0) + 1;\nreturn details;")
    clear=copy.deepcopy(base['metadata']['nodes'][2])
    clear.update(name='Clear high temperature alarm',additionalInfo={'layoutX':1030,'layoutY':290})
    clear['configuration'].update(alarmType='DeskBuddy High Temperature',
        alarmDetailsBuildJs="var details = metadata.prevAlarmDetails ? JSON.parse(metadata.prevAlarmDetails) : {};\ndetails.clearedTemperature = msg.temperature;\ndetails.clearThreshold = 29;\nreturn details;")
    nodes.extend([create,clear])
    result['metadata'].update(firstNodeIndex=0,nodes=nodes,connections=[
        {'fromIndex':0,'toIndex':1,'type':'True'},
        {'fromIndex':1,'toIndex':3,'type':'True'},
        {'fromIndex':1,'toIndex':2,'type':'False'},
        {'fromIndex':2,'toIndex':4,'type':'True'}],ruleChainConnections=None)
    return result

for language in ('vi','en'):
    built=dashboard(language)
    write(f'desk_buddy_dashboard_{language}.json',built)
    fix=copy.deepcopy(built)
    fix['title']+=' · RPC v2'
    fix['name']=fix['title']
    fix['configuration']['states']['default']['name']=fix['title']
    write(f'desk_buddy_dashboard_{language}_rpc_fix.json',fix)
    status=copy.deepcopy(built)
    status['title']+=' · Status v3'
    status['name']=status['title']
    status['configuration']['states']['default']['name']=status['title']
    write(f'desk_buddy_dashboard_{language}_status_fix.json',status)
write('desk_buddy_temperature_rule_chain.json',chain())
manifest={'format':'CoreIOT / ThingsBoard JSON import','deployed':False,
          'aliases':{name:name for name in ALIASES},'createAlarmAbove':30,'clearAlarmAtOrBelow':29,
          'alarmType':'DeskBuddy High Temperature','routeFrom':'Existing Root Rule Chain: Save Timeseries / Success',
          'note':'Import and attach the new chain; do not replace Root or mark this chain as root.'}
write('manifest.json',manifest)
print('Created 2 dashboard languages and 1 non-root alarm chain in',OUT)
