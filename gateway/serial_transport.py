"""Bounded JSON Lines USB transport; no port scanning and no command replay after reconnect."""
import json
import math

MAX_LINE=512

def validate_frame(f):
    if not isinstance(f,dict) or type(f.get('v')) is not int or f['v']!=1:raise ValueError('Invalid frame version')
    if f.get('device') not in ('desk-main','relay-s3'):raise ValueError('Unknown device')
    kind=f.get('type')
    if kind not in ('hello','heartbeat','telemetry','ack'):raise ValueError('Unknown frame type')
    if 'simulated' in f and type(f['simulated']) is not bool:raise ValueError('Invalid simulated flag')
    if f['device']=='relay-s3':
        state=f.get('state')
        if not isinstance(state,dict) or set(state)!={'1','2','3','4'} or any(type(v) is not bool for v in state.values()):raise ValueError('Invalid relay state')
    if kind=='ack':
        if f['device']!='relay-s3' or not isinstance(f.get('id'),str) or not 1<=len(f['id'])<=36 or type(f.get('ok')) is not bool:raise ValueError('Invalid ACK')
    if kind=='telemetry' and f['device']=='desk-main':
        vals=f.get('values')
        if not isinstance(vals,dict) or not vals or set(vals)-{'temperature','humidity','light','presence'}:raise ValueError('Invalid sensors')
        for k,v in vals.items():
            if k=='presence':
                if type(v) is not bool:raise ValueError('Invalid presence')
            elif type(v) not in (int,float) or not math.isfinite(v):raise ValueError('Invalid measurement')
            elif k=='light' and not 0<=v<=100:raise ValueError('Invalid light level')

class LineDecoder:
    def __init__(self):self.buffer=bytearray();self.dropping=False;self.errors=0
    def feed(self,data):
        result=[]
        for byte in data:
            if byte==10:
                if not self.dropping and self.buffer:
                    try:
                        frame=json.loads(self.buffer.decode('utf-8'));validate_frame(frame);result.append(frame)
                    except (ValueError,UnicodeError,TypeError):self.errors+=1
                self.buffer.clear();self.dropping=False
            elif not self.dropping:
                self.buffer.append(byte)
                if len(self.buffer)>MAX_LINE:self.buffer.clear();self.dropping=True;self.errors+=1
        return result

class SerialTransport:
    def __init__(self,core,port,baud=115200,factory=None):
        if core.mode!='hardware':raise ValueError('Serial requires hardware mode')
        self.core=core;self.port=port;self.baud=baud;self.factory=factory
        self.serial=None;self.decoder=LineDecoder();self.sent=set();self.session=0;self.retry=0;self.ping=0
        self.core.transport.update(status='waiting',port=port)
    def write(self,frame):
        payload=(json.dumps(frame,separators=(',',':'))+'\n').encode()
        if len(payload)>MAX_LINE:raise ValueError('Frame too large')
        if self.serial.write(payload)!=len(payload):raise OSError('Short serial write')
    def tick(self):
        now=self.core.clock()
        try:
            if self.serial is None:
                if now<self.retry:return
                if self.factory:self.serial=self.factory(self.port,self.baud)
                else:
                    import serial
                    self.serial=serial.Serial(self.port,self.baud,timeout=0,write_timeout=.3)
                self.session=now;self.sent.clear();self.decoder=LineDecoder();self.ping=0
                self.core.transport['status']='connected'
            data=self.serial.read(min(self.serial.in_waiting,2048))
            for frame in self.decoder.feed(data):
                try:self.core.hardware_frame(frame)
                except (ValueError,TypeError):self.decoder.errors+=1
            if now-self.ping>=1:
                self.write({'v':1,'type':'ping','device':'desk-main'});self.ping=now
            with self.core.lock:
                rows=self.core.db.execute("SELECT * FROM commands WHERE status='pending' AND created>=? ORDER BY created",(self.session,)).fetchall()
                self.sent.intersection_update(row['id'] for row in rows)
                for row in rows:
                    if row['id'] in self.sent or now-row['created']>=8:continue
                    if self.core.online('relay-s3'):
                        self.write({'v':1,'type':'command','id':row['id'],'device':'relay-s3','method':row['method'],'params':json.loads(row['params'])})
                        self.sent.add(row['id'])
            self.core.transport['invalid_frames']=self.decoder.errors
        except (OSError,ValueError,ImportError):
            self.close();self.retry=now+2
            self.core.transport['status']='disconnected'
    def close(self):
        if self.serial:
            try:self.serial.close()
            except OSError:pass
        self.serial=None;self.core.hardware_disconnected()
