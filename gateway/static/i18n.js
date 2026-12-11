/* Static copy is captured once; runtime state is translated while rendering. */
(() => {
  const en = {
    'ESP32-S3 · cảm biến':'ESP32-S3 · sensors', 'ESP32-S3 · điều khiển':'ESP32-S3 · controls',
    'Bo relay đã kết nối':'Relay board connected', 'Bo relay đang offline':'Relay board offline',
    'NODE RELAY · GIẢ LẬP':'RELAY NODE · SIMULATED',
    'ACK xác nhận GPIO của bo relay; chưa đo trạng thái tải.':'ACK confirms relay board GPIO state; load state is not measured.',
    'Bo relay đã xác nhận GPIO':'Relay board confirmed GPIO state', 'Bo relay từ chối lệnh':'Relay board rejected command',
    'Desk Buddy · Bàn làm việc của bạn':'Desk Buddy · Your workspace',
    'Desk Buddy · Hướng dẫn':'Desk Buddy · Getting started',
    'Desk Buddy trang chủ':'Desk Buddy home',
    'KHÔNG GIAN LÀM VIỆC':'YOUR WORKSPACE', 'BÀN CỦA BẠN':'YOUR DESK',
    'Tổng quan':'Overview', 'Điều khiển':'Controls', 'Thiết bị':'Devices', 'Hoạt động':'Activity',
    'Gateway cục bộ':'Local gateway', 'Đang kết nối…':'Connecting…',
    'Hướng dẫn chạy thử ↗':'Getting started ↗', 'Bàn làm việc':'My workspace',
    'CHẾ ĐỘ GIẢ LẬP':'SIMULATION MODE', 'Ngôn ngữ':'Language', 'Tiếng Việt':'Vietnamese', 'Tiếng Anh':'English',
    'Chưa liên lạc được với gateway. Đang thử kết nối lại…':'Gateway is unavailable. Reconnecting…',
    'MỘT GÓC NHỎ, MỘT NGÀY TẬP TRUNG':'A LITTLE SPACE FOR A FOCUSED DAY',
    'Bàn làm việc,':'Your workspace,', 'trong tầm kiểm soát.':'in a good place.',
    'Theo dõi không gian. Điều khiển thiết bị. Dành chỗ cho sự tập trung.':'Know your space. Control your devices. Make room for focus.',
    'Đang kết nối':'Connecting', 'Gateway đang hoạt động':'Gateway is running', 'Mất kết nối':'Connection lost',
    'Chưa liên lạc được':'Gateway unavailable', 'Đang chạy':'Running',
    'Bàn học 3D':'3D study desk', 'Điều khiển trên bàn':'Desk controls',
    'Mô hình 3D của bàn học, đèn bàn và quạt bàn':'3D model of the study desk, lamp and fan',
    'Vuốt ngang để xoay bàn':'Swipe sideways to rotate',
    'Chạm đèn hoặc quạt trên mô hình để bật tắt.':'Tap the lamp or fan on the model to switch it on or off.',
    'Không thể hiển thị bàn 3D. Bạn vẫn có thể dùng các công tắc.':'The 3D desk is unavailable. You can still use the switches.',
    'Góc nhìn':'View angle', 'Xoay trái':'Rotate left', 'Xoay phải':'Rotate right',
    'Các công tắc đang điều khiển thiết bị giả lập.':'The switches control simulated devices.',
    'Dữ liệu cảm biến giả lập':'Simulated sensor data', 'Đang chờ dữ liệu':'Waiting for data',
    'Nhiệt độ':'Temperature', 'Độ ẩm':'Humidity', 'Ánh sáng':'Light', 'Hiện diện':'Presence',
    'KHÔNG GIAN QUANH BẠN':'THE SPACE AROUND YOU', 'Nhịp điệu của bàn làm việc':'The rhythm of your workspace',
    'Nhiệt độ · °C':'Temperature · °C', 'Độ ẩm · %':'Humidity · %', 'Ánh sáng · %':'Light · %',
    'Chỉ số biểu đồ':'Chart metric', 'Lịch sử gần nhất · lưu trên máy':'Recent history · saved locally',
    'Biểu đồ dữ liệu giả lập theo thời gian':'Simulated readings over time', 'Chưa có mẫu':'No samples yet',
    'THỜI GIAN CHO BẠN':'TIME FOR YOURSELF', 'Một phiên tập trung':'A moment to focus',
    '0 phiên':'0 sessions', 'Sẵn sàng tập trung':'Ready to focus', 'Thời lượng tập trung':'Focus duration',
    '25 phút':'25 minutes', '50 phút':'50 minutes', '1 phút · thử nhanh':'1 minute · quick test',
    'Bắt đầu':'Start', 'Tạm dừng':'Pause', 'Tiếp tục':'Resume', 'Đặt lại Pomodoro':'Reset Pomodoro',
    'Tập trung vào điều quan trọng':'Focus on what matters', 'Đang tạm dừng':'Paused',
    'Hoàn thành. Nghỉ một chút nhé!':'Done. Time for a little break!',
    'ĐIỀU KHIỂN TỪ GÓC BÀN':'CONTROL YOUR CORNER', 'Thiết bị của bạn':'Your devices', 'NODE RELAY · GIẢ LẬP':'RELAY NODE · SIMULATED',
    'Trạng thái chỉ đổi sau khi thiết bị giả xác nhận lệnh.':'State changes only after the simulated device acknowledges the command.',
    'THỬ MỘT TÌNH HUỐNG':'TRY A SCENARIO', 'Không gian thay đổi':'A change of scene',
    'Chọn kịch bản để xem dữ liệu, cảnh báo và quy tắc hoạt động.':'Choose a scenario to see readings, alerts and rules in action.',
    'Kịch bản mô phỏng':'Simulation scenario', 'Một ngày bình thường':'An ordinary day',
    'Nóng lên · vượt 30 °C':'Warming up · above 30 °C', 'Rời bàn · không có người':'Away · nobody at the desk',
    'Tự tắt khi rời bàn':'Switch off while away', 'Tắt các relay đang bật sau 10 giây vắng mặt.':'Turn off active relays after 10 seconds of absence.',
    'KẾT NỐI & TRẠNG THÁI':'CONNECTIONS & STATUS', 'Từng phần, cùng hoạt động':'Working together',
    'Chưa cấu hình':'Not configured', 'Tải mẫu MQTT ↓':'Download MQTT examples ↓', 'Cách kết nối ↗':'Connection guide ↗',
    'TỪ GỬI LỆNH ĐẾN XÁC NHẬN':'FROM REQUEST TO ACKNOWLEDGEMENT', 'Lịch sử điều khiển':'Command history',
    'THỜI GIAN':'TIME', 'LỆNH':'COMMAND', 'TRẠNG THÁI':'STATUS', 'NHỮNG ĐIỀU CẦN BIẾT':'GOOD TO KNOW',
    'Nhật ký góc bàn':'Workspace journal', 'Chăm chút góc bàn, từng chút một.':'A little care for your corner, every day.',
    'Xuất dữ liệu CSV ↓':'Export readings as CSV ↓', 'Đèn bàn':'Desk lamp', 'Quạt bàn':'Desk fan', 'Thiết bị 3':'Device 3', 'Thiết bị 4':'Device 4',
    'Đã gửi lệnh. Đang chờ thiết bị giả xác nhận.':'Command sent. Waiting for the simulated device to acknowledge.',
    'Không gửi được yêu cầu':'Could not send the request', 'Đang offline':'Offline',
    'Thiết bị đang offline':'Device is offline', 'Vượt ngưỡng cảnh báo 30 °C':'Above the 30 °C alert threshold',
    'Dưới ngưỡng cảnh báo 30 °C':'Below the 30 °C alert threshold', 'Đang ở bàn':'At the desk', 'Đã rời bàn':'Away from desk',
    'Chờ thiết bị kết nối lại':'Waiting for the device to reconnect', 'Chúc bạn một phiên làm việc tốt':'Here’s to a good work session',
    'Một chút nghỉ ngơi cũng cần thiết':'A little break is good, too', 'Offline · trạng thái gần nhất':'Offline · last confirmed state',
    'Đang chờ xác nhận…':'Waiting for acknowledgement…', 'Đang bật':'On', 'Đang tắt':'Off',
    'Ngắt giả lập':'Pause simulator', 'Bật giả lập':'Resume simulator', 'giả lập':'simulated',
    'Yolo UNO · cảm biến':'Yolo UNO · sensors', 'ESP32-S3 · điều khiển':'ESP32-S3 · controls',
    'Bật':'Turn on', 'Tắt':'Turn off', 'tự động':'automatic', 'Chờ xác nhận':'Pending', 'Đã xác nhận':'Acknowledged', 'Hết thời gian':'Timed out',
    'Chưa có lệnh. Thử bật đèn bàn ở phía trên.':'No commands yet. Try switching on the desk lamp above.',
    'Gateway khởi động ở chế độ giả lập. Chưa kết nối phần cứng.':'Gateway started in simulation mode. No hardware is connected.',
    'Nhiệt độ vượt 30 °C. Kiểm tra thông gió tại bàn.':'Temperature is above 30 °C. Check ventilation around your desk.',
    'Lệnh relay hết thời gian chờ; giữ trạng thái đã xác nhận gần nhất.':'Relay command timed out; keeping the last confirmed state.',
    'Hoàn thành một phiên tập trung. Đến lúc nghỉ ngắn!':'Focus session complete. Time for a short break!',
    'Gateway đã khởi động lại':'Gateway restarted', 'Đang chờ thiết bị xác nhận':'Waiting for device acknowledgement',
    'Thiết bị giả đã xác nhận':'Simulated device acknowledged', 'Hết 8 giây chờ xác nhận':'No acknowledgement within 8 seconds',
    'Đang kết nối MQTT':'Connecting to MQTT', 'MQTT đã kết nối':'MQTT connected', 'MQTT mất kết nối; đang thử lại':'MQTT disconnected; retrying',
    'Broker từ chối kết nối MQTT':'MQTT broker rejected the connection', 'Đã ngắt MQTT':'MQTT disconnected',
    'Cần COREIOT_HOST dạng hostname và COREIOT_TOKEN':'Set a hostname in COREIOT_HOST and provide COREIOT_TOKEN',
    'Thiếu paho-mqtt; xem hướng dẫn cài MQTT tùy chọn':'paho-mqtt is missing; see the optional MQTT setup guide',
    'Không khởi tạo được MQTT; kiểm tra cấu hình và chứng chỉ':'Could not initialize MQTT; check configuration and certificates',
    'Kết nối tài khoản CoreIOT':'Connect to CoreIOT', 'Kết nối CoreIOT':'Connect CoreIOT', 'Ngắt kết nối':'Disconnect',
    'Tạo thiết bị gateway trên CoreIOT, bật Is gateway và nhập access token của thiết bị đó. Đăng nhập web chưa tự kết nối gateway MQTT.':'Create a device on CoreIOT, enable Is gateway and enter its access token. Signing into the website does not connect the MQTT gateway.',
    'Cổng MQTT':'MQTT port', 'Access token của gateway':'Gateway access token', 'Dùng TLS':'Use TLS',
    'Token chỉ giữ trong bộ nhớ gateway đến khi ngắt kết nối hoặc khởi động lại; không lưu vào mã nguồn hay trình duyệt. Nếu lab dùng cổng 1883, bỏ TLS và chọn đúng cổng.':'The token stays in gateway memory until disconnect or restart; it is not saved in source files or browser storage. If your lab uses port 1883, disable TLS and select that port.',
    'Mở Devices trên CoreIOT ↗':'Open CoreIOT Devices ↗', 'Đã nhận cấu hình. Đang chờ broker kết nối.':'Configuration received. Waiting for the broker connection.',
    'Cần host, port, tls và token':'Provide host, port, tls and token', 'Hostname MQTT không hợp lệ':'Invalid MQTT hostname',
    'Cổng hoặc TLS không hợp lệ':'Invalid MQTT port or TLS setting', 'Access token không hợp lệ':'Invalid access token',
    'Cloud adapter chưa sẵn sàng':'Cloud adapter is not ready', 'Không cần tham số cho ngắt kết nối':'Disconnect does not take parameters',
    'params phải gồm channel và value':'params must contain channel and value', 'channel phải là số nguyên từ 1 đến 4':'channel must be an integer from 1 to 4',
    'value phải là true hoặc false':'value must be true or false', 'Chỉ hỗ trợ relay-s3 / setRelay':'Only relay-s3 / setRelay is supported',
    'request_id không hợp lệ':'Invalid request_id', 'request_id đã được dùng cho lệnh khác':'request_id is already used for another command',
    'Thiết bị đang offline; chưa gửi lệnh':'Device is offline; command was not sent', 'Kênh này đang chờ thiết bị xác nhận':'This channel is waiting for device acknowledgement',
    'Cấu hình giả lập không hợp lệ':'Invalid simulation settings', 'Kịch bản không hợp lệ':'Invalid scenario', 'Cần cả device và enabled':'Both device and enabled are required',
    'Thiết bị hoặc enabled không hợp lệ':'Invalid device or enabled value', 'auto_off phải là boolean':'auto_off must be boolean',
    'Thao tác Pomodoro không hợp lệ':'Invalid Pomodoro action', 'Thời lượng phải từ 1 đến 120 phút':'Duration must be between 1 and 120 minutes',
    'Host không hợp lệ':'Invalid Host', 'Origin không hợp lệ':'Invalid Origin', 'Yêu cầu không hợp lệ':'Invalid request', 'Lỗi gateway; kiểm tra log':'Gateway error; check the log',
    'Không tìm thấy lệnh':'Command not found', 'Không tìm thấy đường dẫn':'Path not found', 'Kích thước yêu cầu không hợp lệ':'Invalid request size',
    'Cần Content-Type application/json':'Content-Type must be application/json', 'Nội dung phải là JSON object':'Body must be a JSON object',
    'Trường lệnh không hợp lệ':'Invalid command field', 'Trường Pomodoro không hợp lệ':'Invalid Pomodoro field',
    '← Về góc bàn':'← Back to your workspace',
    'CHẾ ĐỘ PHẦN CỨNG':'HARDWARE MODE', 'phần cứng':'hardware', 'Chưa có dữ liệu':'No data yet',
    'Đã gửi lệnh. Đang chờ bo relay xác nhận.':'Command sent. Waiting for relay board acknowledgement.',
    'Thất bại':'Failed', 'Simulation controls are disabled in hardware mode':'Simulation controls are disabled in hardware mode',
    'Chế độ phần cứng: đang chờ USB Serial.':'Hardware mode: waiting for USB Serial.',
    'Dữ liệu cảm biến từ board':'Sensor data from board', 'Biểu đồ dữ liệu theo thời gian':'Data chart over time',
    'AI TRÊN LAPTOP':'AI ON YOUR LAPTOP', 'AI tại gateway':'Gateway AI', 'Nhận diện người trong khung hình':'People detection in the frame',
    'Chưa bật AI':'AI is off',
    'Camera chỉ mở khi bạn chọn Webcam và bấm Bắt đầu AI. Hình ảnh xử lý trên máy; chỉ kết quả nhận diện được gửi lên CoreIOT.':'The camera opens only after you select Webcam and start AI. Frames are processed locally; only detection results are sent to CoreIOT.',
    'Nguồn hình':'Video source', 'Video thử':'Test video', 'Video trong data/videos':'Video in data/videos',
    'Chưa có video':'No videos available', 'Camera số':'Camera index', 'Bắt đầu AI':'Start AI', 'Dừng AI':'Stop AI',
    'Tải lại danh sách video':'Refresh video list', 'Ngưỡng không phát hiện người (giây)':'No-detection threshold (seconds)',
    'Tự tắt relay khi vượt ngưỡng':'Switch relays off after the threshold', 'Lưu quy tắc AI':'Save AI policy', 'Đã lưu quy tắc AI':'AI policy saved',
    'Video thử không kích hoạt tự tắt relay. Lỗi hoặc mất hình không được tính là vắng người. Mô hình có thể bỏ sót người ngồi gần hoặc bị che khuất.':'Test videos never trigger relay auto-off. Errors or missing frames mean unknown presence. The model may miss seated, close-up or occluded people.',
    'Khung hình AI xử lý trên laptop':'AI frame processed on the laptop', 'Chưa có khung hình AI':'No AI frame yet',
    'Nhận diện':'Detection', 'Số vùng phát hiện':'Detection regions', 'Thời gian suy luận':'Inference time',
    'Liên tục chưa phát hiện':'Continuous no-detection time', 'Mô hình HOG + SVM đã huấn luyện sẵn':'Pretrained HOG + SVM model',
    'Sự kiện AI và cảm biến':'AI and sensor events', 'Tải nhật ký sự kiện ↓':'Download event log ↓',
    'Thông báo CoreIOT: chọn kênh Web trong Notification center. Cần cấu hình và xác minh nhận thông báo; alarm chưa đồng nghĩa thông báo đã đến.':'CoreIOT notifications: choose Web in Notification center. Setup and receipt verification are required; an alarm does not confirm notification delivery.',
    'Cần chạy gateway có AI':'Start the gateway version with AI', 'Đang mở nguồn hình':'Opening video source',
    'AI đang chạy':'AI running', 'Mất khung hình mới':'No fresh frames', 'Đã hết video':'Video completed',
    'AI đã dừng':'AI stopped', 'Đang dừng nguồn hình':'Stopping video source', 'Lỗi nguồn hình AI':'AI source error', 'Chưa xác định':'Unknown',
    'Có người được phát hiện':'Person detected', 'Chưa phát hiện người':'No person detected',
    'Video phát lại':'Recorded video', 'Webcam trực tiếp':'Live webcam', 'Chưa chọn nguồn':'No source selected', 'Ngưỡng xác nhận':'Confirmation window',
    'mẫu liên tiếp':'consecutive samples', 'Bắt đầu phiên AI':'AI session started', 'Đã dừng phiên AI':'AI session stopped',
    'Vượt ngưỡng không phát hiện người':'No-detection threshold exceeded', 'Nhiệt độ vượt ngưỡng':'Temperature threshold exceeded',
    'Nhiệt độ đã về bình thường':'Temperature returned to normal', 'Chưa có sự kiện AI':'No AI events yet',
    'AI adapter chưa sẵn sàng':'AI adapter is not ready',
    'AI không đọc được nguồn hình. Kiểm tra camera, video và requirements-ai.txt.':'AI could not read the source. Check the camera, video and requirements-ai.txt.',
    'Invalid AI source':'Invalid AI source', 'Camera index must be 0..9':'Camera index must be 0..9',
    'Choose a video from data/videos':'Choose a video from data/videos', 'AI is already running or stopping':'AI is already running or stopping'
  };
  let language = 'vi';
  try { if (localStorage.getItem('deskbuddy.language') === 'en') language = 'en'; } catch {}
  function t(value) {
    const s=String(value);
    if (language==='vi') return s;
    if (Object.hasOwn(en,s)) return en[s];
    let m;
    if ((m=s.match(/^Relay (\d): (bật|tắt) · đã xác nhận$/))) return `Relay ${m[1]}: ${m[2]==='bật'?'on':'off'} · acknowledged`;
    if ((m=s.match(/^(.+): (bật|ngắt) giả lập$/))) return `${m[1]}: simulator ${m[2]==='bật'?'enabled':'paused'}`;
    return s;
  }
  const texts=[],attrs=[];
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while(walker.nextNode()) {
    const node=walker.currentNode;
    if(!node.parentElement.closest('script,style,pre,code,[data-language-content]') && node.nodeValue.trim()) texts.push([node,node.nodeValue]);
  }
  document.querySelectorAll('[aria-label],[title]').forEach(node=>{
    for(const attr of ['aria-label','title']) if(node.hasAttribute(attr)) attrs.push([node,attr,node.getAttribute(attr)]);
  });
  const title=document.title;
  function setLanguage(next,persist=true) {
    if(!['vi','en'].includes(next)) return;
    language=next;
    if(persist) try{localStorage.setItem('deskbuddy.language',next);}catch{}
    document.documentElement.lang=next;
    document.title=t(title);
    for(const [node,original] of texts) node.nodeValue=original.replace(/\S[\s\S]*\S|\S/,v=>t(v));
    for(const [node,attr,original] of attrs) node.setAttribute(attr,t(original));
    document.querySelectorAll('[data-language]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.language===next)));
    document.querySelectorAll('[data-language-content]').forEach(section=>section.hidden=section.dataset.languageContent!==next);
    window.dispatchEvent(new CustomEvent('deskbuddy:languagechange'));
  }
  window.DeskI18n={t,setLanguage,get language(){return language;},get locale(){return language==='vi'?'vi-VN':'en-GB';}};
  document.querySelectorAll('[data-language]').forEach(btn=>btn.addEventListener('click',()=>setLanguage(btn.dataset.language)));
  window.addEventListener('storage',e=>{if(e.key==='deskbuddy.language')setLanguage(e.newValue==='en'?'en':'vi',false);});
  setLanguage(language,false);
})();
