// Thử phần tự xóa báo lỗi quá hạn trong thu-log/Code.gs bằng Google Sheet giả.
const fs = require("fs"), path = require("path"), vm = require("vm"), dung = require("assert");
const NGAY = 86400000, truoc = n => new Date(Date.now() - n * NGAY);
function bang(rows, trong = 0) {
  let r = rows.map(x => [...x]), t = trong;
  return { rows: () => r, getLastRow: () => r.length, getMaxRows: () => r.length + t,
    getRange: (d, c, n, m) => ({ getValues: () => r.slice(d - 1, d - 1 + n).map(x => x.slice(c - 1, c - 1 + m)) }),
    insertRowAfter: () => { t++; },
    deleteRow: d => { dung(d > 1, "không được xóa dòng tiêu đề"); dung(r.length + t > 2, "không được xóa hết dòng dưới tiêu đề"); r.splice(d - 1, 1); } };
}
const log = bang([["Thời gian", "App"], [truoc(400), "ghidau"], [truoc(400), "mobile"], [truoc(361), "ghidau"], [truoc(359), "ghidau"], ["", "ghidau"], [truoc(1), "pc"]]);
const gd = bang([["Mã lỗi", "App", "Loại", "Vị trí", "Số lần", "Lần đầu", "Lần cuối"], ["a", "ghidau", "", "", 3, truoc(500), truoc(2)], ["b", "ghidau", "", "", 1, truoc(361), truoc(361)]]);
const th = bang([["Mã lỗi", "App", "Loại", "Vị trí", "Số lần", "Lần đầu"], ["c", "mobile", "", "", 1, truoc(900)]]);
let khoa = 0, lich = [{ getHandlerFunction: () => "xoaCu" }, { getHandlerFunction: () => "khac" }];
const moi = { timeBased: () => moi, everyDays: () => moi, atHour: () => moi, create: () => lich.push({ getHandlerFunction: () => "xoaCu" }) };
const g = vm.createContext({
  LockService: { getScriptLock: () => ({ waitLock: () => khoa++, releaseLock: () => khoa-- }) },
  SpreadsheetApp: { flush: () => dung.equal(khoa, 1), getActive: () => ({ getSheetByName: t => ({ Log: log, GhiDau: gd, TongHop: th })[t] }) },
  ScriptApp: { getProjectTriggers: () => [...lich], deleteTrigger: t => { lich = lich.filter(x => x !== t); }, newTrigger: t => { dung.equal(t, "xoaCu"); return moi; } },
});
vm.runInContext(fs.readFileSync(path.join(__dirname, "../thu-log/Code.gs"), "utf8"), g);
g.batTuXoa(); g.batTuXoa();
dung.deepEqual(log.rows().slice(1).map(x => x[1]), ["mobile", "ghidau", "ghidau", "pc"]);
dung.equal(gd.rows().length, 1); dung.equal(th.rows().length, 2);
dung.equal(khoa, 0); dung.equal(lich.length, 2);
console.log("Tự xóa báo lỗi quá hạn: đạt");
