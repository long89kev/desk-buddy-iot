// Run the actual language module with a minimal document fixture, no browser/dependencies.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
function boot(saved,storageBlocked=false){
  const texts=['  Bàn làm việc,  ','trong tầm kiểm soát.','Nhiệt độ','CHẾ ĐỘ GIẢ LẬP'].map(nodeValue=>({nodeValue,parentElement:{closest:()=>null}}));
  function element(attrs){return {attrs:{...attrs},dataset:{language:attrs['data-language'],languageContent:attrs['data-language-content']},setAttribute(k,v){this.attrs[k]=v;},getAttribute(k){return this.attrs[k];},hasAttribute(k){return k in this.attrs;},addEventListener(){}};}
  const buttons=[element({'data-language':'vi','aria-label':'Tiếng Việt'}),element({'data-language':'en','aria-label':'Tiếng Anh'})];
  const sections=[element({'data-language-content':'vi'}),element({'data-language-content':'en'})];
  const attr=element({'aria-label':'Đặt lại Pomodoro'}), store=new Map(saved?[['deskbuddy.language',saved]]:[]);
  const listeners={};let switches=0;
  const document={body:{},title:'Desk Buddy · Bàn làm việc của bạn',documentElement:{lang:'vi'},
    createTreeWalker(){let i=-1;return {nextNode(){return ++i<texts.length;},get currentNode(){return texts[i];}};},
    querySelectorAll(selector){return selector==='[data-language]'?buttons:selector==='[data-language-content]'?sections:[attr,...buttons];}};
  const window={addEventListener(name,fn){listeners[name]=fn;},dispatchEvent(){switches++;}};
  const localStorage={getItem(k){if(storageBlocked)throw Error('blocked');return store.get(k)||null;},setItem(k,v){if(storageBlocked)throw Error('blocked');store.set(k,v);}};
  const context={document,window,localStorage,NodeFilter:{SHOW_TEXT:4},CustomEvent:class {constructor(type){this.type=type;}}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../gateway/static/i18n.js'),'utf8'),context);
  return {i18n:window.DeskI18n,texts,buttons,sections,store,document,attr,listeners,get switches(){return switches;}};
}
const app=boot();
assert.equal(app.i18n.language,'vi');
app.i18n.setLanguage('en');
assert.equal(app.document.documentElement.lang,'en');
assert.equal(app.document.title,'Desk Buddy · Your workspace');
assert.equal(app.texts[0].nodeValue,'  Your workspace,  ');
assert.equal(app.attr.attrs['aria-label'],'Reset Pomodoro');
assert.equal(app.buttons[1].attrs['aria-pressed'],'true');
assert.equal(app.sections[0].hidden,true);
assert.equal(app.store.get('deskbuddy.language'),'en');
assert.equal(app.i18n.t('Relay 2: bật · đã xác nhận'),'Relay 2: on · acknowledged');
assert.equal(app.i18n.t('relay-s3: ngắt giả lập'),'relay-s3: simulator paused');
assert.equal(app.i18n.t('Thiết bị đang offline; chưa gửi lệnh'),'Device is offline; command was not sent');
const html=fs.readFileSync(path.join(__dirname,'../gateway/static/index.html'),'utf8');
const untranslated=html.split(/<[^>]+>/).map(s=>s.trim()).filter(s=>s&&/[À-ỹĐđ]/u.test(s)&&app.i18n.t(s)===s);
assert.deepEqual(untranslated,[],'Every Vietnamese static dashboard phrase must have an English translation');
assert.equal(boot(app.store.get('deskbuddy.language')).i18n.language,'en');
app.i18n.setLanguage('vi');
assert.equal(app.texts[0].nodeValue,'  Bàn làm việc,  ');
assert.equal(app.i18n.t('Đèn bàn'),'Đèn bàn');
app.i18n.setLanguage('xx');assert.equal(app.i18n.language,'vi');
app.listeners.storage({key:'deskbuddy.language',newValue:'en'});assert.equal(app.i18n.language,'en');
const locked=boot(null,true);locked.i18n.setLanguage('en');assert.equal(locked.i18n.t('Nhiệt độ'),'Temperature');
console.log('Language checks passed: VI/EN round-trip, persistent choice, static text, accessibility, help content, dynamic events and blocked-storage fallback.');
