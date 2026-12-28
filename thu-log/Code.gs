/**
 * Nhận báo lỗi của Nhẹ Tênh và Vivuzo Stamp, ghi vào Google Sheet và gộp các lỗi giống nhau.
 * Mỗi ứng dụng có tab tổng hợp riêng để hai tác vụ sửa lỗi không lẫn nhau.
 * Địa chỉ này công khai, nên mọi nội dung nhận được đều là dữ liệu chưa tin cậy.
 */
var COT_LOG = ['Thời gian', 'App', 'Phiên bản', 'Hệ điều hành', 'Máy', 'Loại', 'Vị trí', 'Mã lỗi', 'Chi tiết'];
var COT_TH = ['Mã lỗi', 'App', 'Loại', 'Vị trí', 'Số lần', 'Lần đầu', 'Lần cuối', 'Phiên bản mới nhất', 'Máy gặp gần nhất', 'Trạng thái', 'Ghi chú sửa', 'Chi tiết'];
var TAB = { mobile: 'TongHop', pc: 'TongHop', ghidau: 'GhiDau' };
var TOI_DA_MOI_GIO = 300, TOI_DA_LOG = 5000;
var LUU_NGAY = 360;   // Chính sách quyền riêng tư: báo lỗi của Vivuzo Stamp giữ tối đa 12 tháng

/** Chạy hàm này MỘT LẦN trước khi triển khai. */
function caiDat() {
  var ss = SpreadsheetApp.getActive();
  [['Log', COT_LOG], ['TongHop', COT_TH], ['GhiDau', COT_TH]].forEach(function (x) {
    var sh = ss.getSheetByName(x[0]) || ss.insertSheet(x[0]);
    sh.getRange(1, 1, 1, x[1].length).setValues([x[1]]).setFontWeight('bold');
    sh.setFrozenRows(1);
  });
}

/** Chạy hàm này MỘT LẦN để bật tự xóa mỗi đêm. Chạy lại cũng không tạo thêm lịch thứ hai. */
function batTuXoa() {
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === 'xoaCu') ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('xoaCu').timeBased().everyDays(1).atHour(3).create();
  xoaCu();
}

/** Xóa báo lỗi của Vivuzo Stamp đã quá hạn. Không đụng tới dòng của ứng dụng khác.
 *  Tab GhiDau tính theo Lần đầu, vì cột Chi tiết giữ nội dung của lần đầu. Lỗi còn xảy ra sẽ tự ghi lại thành dòng mới. */
function xoaCu() {
  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    var ss = SpreadsheetApp.getActive(), han = Date.now() - LUU_NGAY * 86400000;
    xoaDong(ss.getSheetByName('Log'), 0, 1, han);
    xoaDong(ss.getSheetByName(TAB.ghidau), 5, 1, han);
    SpreadsheetApp.flush();   // xóa xong hẳn rồi mới nhả khóa cho doPost
  } finally {
    lock.releaseLock();
  }
}

/** Xóa các dòng của app ghidau có ngày ở cột cotNgay cũ hơn han. Ô không phải ngày thì giữ lại. Số cột tính từ 0. */
function xoaDong(sh, cotNgay, cotApp, han) {
  var last = sh.getLastRow();
  if (last < 2) return;
  var ds = sh.getRange(2, 1, last - 1, Math.max(cotNgay, cotApp) + 1).getValues();
  // Google Sheet không cho xóa hết các dòng dưới dòng tiêu đề cố định
  if (sh.getMaxRows() === last) sh.insertRowAfter(last);
  for (var i = ds.length - 1; i >= 0; i--) {
    var d = ds[i][cotNgay];
    if (ds[i][cotApp] === 'ghidau' && Object.prototype.toString.call(d) === '[object Date]' && d.getTime() < han) sh.deleteRow(i + 2);
  }
}

function sach(v, dai) {
  var s = String(v === undefined || v === null ? '' : v).slice(0, dai);
  return /^[=+\-@\t\r]/.test(s) ? "'" + s : s;   // chặn chèn công thức vào Sheet
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    if (!e || !e.postData || e.postData.contents.length > 20000) return tra('qua lon');
    var o = JSON.parse(e.postData.contents);
    if (!Object.prototype.hasOwnProperty.call(TAB, o.app) || !/^[0-9a-f]{12}$/.test(o.fingerprint || '')) return tra('sai dinh dang');
    if (!/^\d+\.\d+\.\d+$/.test(o.version || '')) return tra('sai phien ban');

    // Dấu ' trước phiên bản: nếu không, Sheet tiếng Việt đọc 1.1.0 thành ngày 1/1/2000
    lock.waitLock(10000);
    var cache = CacheService.getScriptCache(), gio = 'h' + Math.floor(Date.now() / 3600000);
    var n = Number(cache.get(gio) || 0);
    if (n >= TOI_DA_MOI_GIO) return tra('qua nhieu');
    cache.put(gio, String(n + 1), 3700);

    var ss = SpreadsheetApp.getActive(), log = ss.getSheetByName('Log'), th = ss.getSheetByName(TAB[o.app]), now = new Date();
    var r = { ma: o.fingerprint, app: o.app, ver: o.version, os: sach(o.os, 80), may: sach(o.device, 80), loai: sach(o.type, 20), vt: sach(o.where, 200), ct: sach(o.detail, 6000) };
    log.appendRow([now, r.app, "'" + r.ver, r.os, r.may, r.loai, r.vt, "'" + r.ma, r.ct]);
    if (log.getLastRow() > TOI_DA_LOG) log.deleteRows(2, 500);

    var last = th.getLastRow(), dong = 0;
    if (last > 1) {
      var ds = th.getRange(2, 1, last - 1, 1).getDisplayValues();
      for (var i = 0; i < ds.length; i++) if (ds[i][0] === r.ma) { dong = i + 2; break; }
    }
    if (!dong) {
      th.appendRow(["'" + r.ma, r.app, r.loai, r.vt, 1, now, now, "'" + r.ver, r.may + ' / ' + r.os, 'Mới', '', r.ct]);
    } else {
      var v = th.getRange(dong, 1, 1, COT_TH.length).getDisplayValues()[0];
      th.getRange(dong, 5).setValue(Number(v[4] || 0) + 1);
      th.getRange(dong, 7).setValue(now);
      if (soSanh(r.ver, v[7]) >= 0) th.getRange(dong, 8, 1, 2).setValues([["'" + r.ver, r.may + ' / ' + r.os]]);
      // Đã sửa ở bản X mà bản >= X vẫn gặp: mở lại
      var m = /^Đã sửa (\d+\.\d+\.\d+)$/.exec(v[9]);
      if (m && soSanh(r.ver, m[1]) >= 0) { th.getRange(dong, 10).setValue('Tái phát'); th.getRange(dong, 12).setValue(r.ct); }
    }
    return tra('ok');
  } catch (err) {
    return tra('loi');
  } finally {
    try { lock.releaseLock(); } catch (x) {}
  }
}

function soSanh(a, b) {
  var x = String(a).split('.').map(Number), y = String(b).split('.').map(Number);
  for (var i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0);
  return 0;
}

function tra(s) { return ContentService.createTextOutput(s); }
