# -*- coding: utf-8 -*-
"""
Domain Paylaşımındaki JSON Kayıtlarından Otomatik Excel Özeti (Otomasyon_Kayitlari.xlsx) Üretici.
- Asıl kaynak her zaman _OtomasyonData/locks/*.json ve _OtomasyonData/logs/*.json dosyalarıdır (%0 çakışma).
- Bu modül merak edip Excel'den bakmak isteyenler için arka planda (non-blocking) Otomasyon_Kayitlari.xlsx dosyasını günceller.
- Dosya biri tarafından Excel'de açık tutuluyorsa (PermissionError), sessizce atlar ve asıl işlemi asla engellemez.
"""

import json
import os
import threading
import time
from datetime import datetime

from core import config

_SYNC_LOCK = threading.Lock()
_PENDING_TIMER = None
EXCEL_FILENAME = "Otomasyon_Kayitlari.xlsx"
MAX_EXCEL_LOGS = 500


def _shared_dir():
    return str(getattr(config, "SHARED_DATA_DIR", "") or "").strip()


def _is_expired(entry: dict) -> bool:
    exp_str = str(entry.get("expires_at") or "").strip()
    if not exp_str:
        return False
    try:
        return datetime.now() > datetime.strptime(exp_str, "%Y-%m-%d %H:%M")
    except Exception:
        return False


def sync_excel_now() -> bool:
    """locks/*.json ve logs/*.json dosyalarını okuyup Otomasyon_Kayitlari.xlsx olarak yazar."""
    base = _shared_dir()
    if not base:
        return False

    try:
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill
    except Exception:
        return False

    with _SYNC_LOCK:
        try:
            locks_dir = os.path.join(base, "locks")
            logs_dir = os.path.join(base, "logs")
            os.makedirs(base, exist_ok=True)

            # 1. Aktif kilitleri oku
            locks_rows = []
            if os.path.isdir(locks_dir):
                for fname in os.listdir(locks_dir):
                    if not fname.endswith(".json"):
                        continue
                    try:
                        with open(os.path.join(locks_dir, fname), "r", encoding="utf-8") as f:
                            d = json.load(f)
                        if isinstance(d, dict) and not _is_expired(d):
                            locks_rows.append(d)
                    except Exception:
                        continue
            locks_rows.sort(key=lambda x: str(x.get("locked_at") or ""), reverse=True)

            # 2. Son işlem loglarını oku
            logs_rows = []
            if os.path.isdir(logs_dir):
                fnames = sorted(
                    [fn for fn in os.listdir(logs_dir) if fn.endswith(".json")],
                    reverse=True,
                )[:MAX_EXCEL_LOGS]
                for fname in fnames:
                    try:
                        with open(os.path.join(logs_dir, fname), "r", encoding="utf-8") as f:
                            d = json.load(f)
                        if isinstance(d, dict):
                            logs_rows.append(d)
                    except Exception:
                        continue
            logs_rows.sort(key=lambda x: str(x.get("time") or x.get("id") or ""), reverse=True)

            # 3. Fiziksel hat envanterini oku (physical_lines/*.json)
            phys_dir = os.path.join(base, "physical_lines")
            phys_rows = []
            if os.path.isdir(phys_dir):
                for fname in os.listdir(phys_dir):
                    if not fname.endswith(".json"):
                        continue
                    try:
                        with open(os.path.join(phys_dir, fname), "r", encoding="utf-8") as f:
                            d = json.load(f)
                        if isinstance(d, dict):
                            phys_rows.append(d)
                    except Exception:
                        continue
            phys_rows.sort(key=lambda x: (str(x.get("owner") or ""), str(x.get("msisdn") or "")))

            wb = openpyxl.Workbook()
            header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True, size=10)
            header_align = Alignment(horizontal="left", vertical="center")
            clean_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
            clean_font = Font(color="166534", bold=True)
            dirty_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
            dirty_font = Font(color="991B1B", bold=True)
            cleaning_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
            cleaning_font = Font(color="92400E", bold=True)

            # Sayfa 1: Kullanımdaki Hatlar
            ws1 = wb.active
            ws1.title = "Kullanimdaki_Hatlar"
            cols1 = ["MSISDN", "Kullanıcı", "Sicil", "Not", "Başlangıç", "Bitiş", "Kaynak"]
            ws1.append(cols1)
            for cell in ws1[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_align
            ws1.freeze_panes = "A2"

            for r in locks_rows:
                ws1.append([
                    str(r.get("msisdn") or "-"),
                    str(r.get("user_name") or "-"),
                    str(r.get("user_sicil") or "-"),
                    str(r.get("note") or ""),
                    str(r.get("locked_at") or "-"),
                    str(r.get("expires_at") or "-"),
                    str(r.get("source") or "manual"),
                ])

            widths1 = [16, 26, 12, 32, 18, 18, 16]
            for i, w in enumerate(widths1, start=1):
                ws1.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

            # Sayfa 2: Ekip İşlem Logu (MSISDN Bazlı)
            ws2 = wb.create_sheet(title="Islem_Logu")
            cols2 = ["Saat", "MSISDN", "Kullanıcı", "Sicil", "Kategori", "İşlem", "Detay"]
            ws2.append(cols2)
            for cell in ws2[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_align
            ws2.freeze_panes = "A2"

            for r in logs_rows:
                ws2.append([
                    str(r.get("time") or "-"),
                    str(r.get("msisdn") or "-"),
                    str(r.get("user_name") or "-"),
                    str(r.get("user_sicil") or "-"),
                    str(r.get("category") or "-"),
                    str(r.get("action") or "-"),
                    str(r.get("detail") or ""),
                ])

            widths2 = [20, 15, 26, 12, 12, 22, 78]
            for i, w in enumerate(widths2, start=1):
                ws2.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

            # Sayfa 3: Fiziksel Hat Envanteri
            ws3 = wb.create_sheet(title="Fiziksel_Hatlar")
            cols3 = [
                "MSISDN", "ICCID", "IMSI", "Kimin Üzerinde", "Tip (Pos/Pre)",
                "Durum", "BSCS", "OCS", "OPERA", "HLR", "CUDB", "SIEBEL", "Son Kontrol"
            ]
            ws3.append(cols3)
            for cell in ws3[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_align
            ws3.freeze_panes = "A2"

            def _sys_lbl(det, key):
                if not isinstance(det, dict) or key not in det:
                    return "-"
                return "Kirli" if det.get(key) else "Temiz"

            for r in phys_rows:
                raw_st = str(r.get("status") or "pending").lower()
                if raw_st == "clean":
                    st_lbl = "Temiz"
                elif raw_st == "cleaning" or r.get("next_check_at"):
                    st_lbl = "Temizlemede"
                elif raw_st == "dirty":
                    st_lbl = "Kirli"
                else:
                    st_lbl = "Kontrol Edilmedi"
                det = r.get("details") if isinstance(r.get("details"), dict) else {}
                ws3.append([
                    str(r.get("msisdn") or "-"),
                    str(r.get("iccid") or "-"),
                    str(r.get("imsi") or "-"),
                    str(r.get("owner") or "-"),
                    str(r.get("pos_pre") or "-"),
                    st_lbl,
                    _sys_lbl(det, "BSCS"),
                    _sys_lbl(det, "OCS"),
                    _sys_lbl(det, "OPERA"),
                    _sys_lbl(det, "HLR"),
                    _sys_lbl(det, "CUDB"),
                    _sys_lbl(det, "SIEBEL"),
                    str(r.get("checked_at") or "-"),
                ])
                st_cell = ws3.cell(row=ws3.max_row, column=6)
                if st_lbl == "Temiz":
                    st_cell.fill = clean_fill
                    st_cell.font = clean_font
                elif st_lbl == "Kirli":
                    st_cell.fill = dirty_fill
                    st_cell.font = dirty_font
                elif st_lbl == "Temizlemede":
                    st_cell.fill = cleaning_fill
                    st_cell.font = cleaning_font

            widths3 = [15, 23, 18, 28, 13, 16, 9, 9, 9, 9, 9, 9, 20]
            for i, w in enumerate(widths3, start=1):
                ws3.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

            target_xlsx = os.path.join(base, EXCEL_FILENAME)
            tmp_xlsx = os.path.join(base, f".tmp_{os.getpid()}_{int(time.time() * 1000)}.xlsx")
            wb.save(tmp_xlsx)
            try:
                os.replace(tmp_xlsx, target_xlsx)
                return True
            except PermissionError:
                # Birisi Excel'i açık tutuyorsa sessizce geç; bir sonraki işlemde güncellenir
                try:
                    if os.path.exists(tmp_xlsx):
                        os.remove(tmp_xlsx)
                except Exception:
                    pass
                return False
        except Exception as e:
            print(f"[EXCEL MIRROR UYARI] {e}")
            return False


def trigger_excel_sync(delay_sec: float = 0.8):
    """Arka planda kısa gecikmeli (debounced) Excel güncellemesini tetikler."""
    global _PENDING_TIMER
    if not _shared_dir():
        return
    try:
        if _PENDING_TIMER is not None:
            _PENDING_TIMER.cancel()
    except Exception:
        pass
    t = threading.Timer(delay_sec, sync_excel_now)
    t.daemon = True
    _PENDING_TIMER = t
    t.start()


def sync_physical_lines(lines: list) -> int:
    """
    Verilen hat listesindeki Fiziksel hatları domain paylaşımındaki
    SHARED_DATA_DIR/physical_lines/<MSISDN>.json dosyalarına yazar ve Excel'i tetikler.
    """
    base = _shared_dir()
    if not base or not isinstance(lines, list):
        return 0
    phys_items = [
        it for it in lines
        if isinstance(it, dict) and "fizik" in str(it.get("type") or "").lower() and str(it.get("msisdn") or "").strip()
    ]
    if not phys_items:
        return 0

    try:
        pdir = os.path.join(base, "physical_lines")
        os.makedirs(pdir, exist_ok=True)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        count = 0
        for it in phys_items:
            msisdn = str(it.get("msisdn") or "").strip()
            record = {
                "msisdn": msisdn,
                "iccid": str(it.get("iccid") or "").strip(),
                "imsi": str(it.get("imsi") or "").strip(),
                "owner": str(it.get("owner") or "").strip(),
                "pos_pre": str(it.get("pos_pre") or "-").strip(),
                "type": str(it.get("type") or "Fiziksel").strip(),
                "status": str(it.get("status") or "pending").strip(),
                "details": it.get("details") if isinstance(it.get("details"), dict) else {},
                "checked_at": str(it.get("checked_at") or "").strip(),
                "next_check_at": str(it.get("next_check_at") or "").strip(),
                "updated_at": now_str,
            }
            target = os.path.join(pdir, f"{msisdn}.json")
            # Gereksiz ağ yazımını önle: içerik (updated_at hariç) birebir aynıysa atla
            if os.path.exists(target):
                try:
                    with open(target, "r", encoding="utf-8") as ef:
                        prev = json.load(ef)
                    if all(prev.get(k) == record.get(k) for k in ("iccid", "imsi", "owner", "pos_pre", "status", "details", "checked_at", "next_check_at")):
                        continue
                except Exception:
                    pass
            tmp = os.path.join(pdir, f".{msisdn}.{os.getpid()}.{threading.get_ident()}.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(record, f, ensure_ascii=False, indent=2)
            os.replace(tmp, target)
            count += 1

        if count > 0:
            trigger_excel_sync()
        return count
    except Exception as e:
        print(f"[PHYSICAL LINES SYNC UYARI] {e}")
        return 0


def sync_physical_lines_async(lines: list):
    """Fiziksel hat senkronizasyonunu ana isteği bloklamadan arka planda çalıştırır."""
    if not _shared_dir() or not isinstance(lines, list):
        return
    snapshot = [dict(it) for it in lines if isinstance(it, dict) and "fizik" in str(it.get("type") or "").lower()]
    if not snapshot:
        return
    threading.Thread(target=sync_physical_lines, args=(snapshot,), daemon=True).start()
