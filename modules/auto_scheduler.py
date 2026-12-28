# -*- coding: utf-8 -*-
"""
7/24 Otomatik Saatlik Data Temiz/Kirli Kontrol Zamanlayıcısı.
- Her gün 07:00 ile 16:00 arasında her saat başı (07:00, 08:00, ..., 16:00)
  önbellekteki tüm hatları paralel (10x) kontrol eder ve sonuçları
  merkezi önbellek + Excel + (yetkili kullanıcı varsa) ortak alana yazar.
- Kullanıcı istediğinde Dashboard'dan manuel olarak da anında tetikleyebilir.
"""

import threading
import time
from datetime import datetime, timedelta

from core import config
from modules import iccid_module, shared_excel_mirror

START_HOUR = 7   # 07:00 dahil
END_HOUR = 16    # 16:00 dahil

_RUN_LOCK = threading.Lock()
_STARTED = False
_STATE_LOCK = threading.Lock()
_STATE = {
    "enabled": True,
    "running": False,
    "schedule": "07:00 - 16:00 (Her saat başı)",
    "last_run_at": None,
    "last_trigger": None,
    "last_summary": "",
    "last_error": "",
    "total_checked": 0,
    "clean_count": 0,
    "dirty_count": 0,
}
_LAST_SLOT_KEY = None  # "YYYY-MM-DD HH"


def _compute_next_run_str(now: datetime = None) -> str:
    now = now or datetime.now()
    # Bugün içinde sıradaki saat başını bul (07:00 .. 16:00)
    for h in range(START_HOUR, END_HOUR + 1):
        cand = now.replace(hour=h, minute=0, second=0, microsecond=0)
        if cand > now:
            return cand.strftime("%Y-%m-%d %H:%M")
    # Bugünün 16:00'ı geçtiyse yarın 07:00
    tomorrow = (now + timedelta(days=1)).replace(hour=START_HOUR, minute=0, second=0, microsecond=0)
    return tomorrow.strftime("%Y-%m-%d %H:%M")


def get_status() -> dict:
    with _STATE_LOCK:
        st = dict(_STATE)
    st["next_run_at"] = _compute_next_run_str()
    st["smb_sync"] = shared_excel_mirror.get_smb_sync_status()
    return st


def _ensure_tp_creds() -> bool:
    """TestPortal kimlik bilgisi local_config'de yoksa RAM'deki aktif oturumdan tamamlar."""
    if config.TESTPORTAL.get("user") and config.TESTPORTAL.get("password"):
        return True
    sess = config.get_session_creds()
    if sess.get("sicil") and sess.get("password"):
        config.TESTPORTAL["user"] = sess["sicil"]
        config.TESTPORTAL["password"] = sess["password"]
        return True
    return False


def run_check_once(trigger: str = "manual") -> dict:
    """Önbellekteki tüm hatları (Temiz/Kirli) paralel olarak kontrol eder."""
    if not _RUN_LOCK.acquire(blocking=False):
        return {"success": False, "error": "Otomatik/toplu kontrol şu an zaten çalışıyor."}

    try:
        with _STATE_LOCK:
            _STATE["running"] = True
            _STATE["last_error"] = ""

        if not _ensure_tp_creds():
            err = "TestPortal giriş bilgisi henüz tanımlı değil (bir kullanıcı giriş yaptığında otomatik aktifleşir)."
            with _STATE_LOCK:
                _STATE["last_error"] = err
                _STATE["last_run_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                _STATE["last_trigger"] = trigger
            return {"success": False, "error": err}

        lines = iccid_module.load_cached_lines()
        msisdns = [str(it.get("msisdn") or "").strip() for it in lines if str(it.get("msisdn") or "").strip()]
        if not msisdns:
            msg = "Kontrol edilecek kayıtlı hat bulunamadı."
            with _STATE_LOCK:
                _STATE["last_summary"] = msg
                _STATE["last_run_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                _STATE["last_trigger"] = trigger
            return {"success": True, "message": msg}

        res = iccid_module.check_iccids_batch(msisdns, concurrency=10)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not res.get("success"):
            err = res.get("error") or "Bilinmeyen kontrol hatası"
            with _STATE_LOCK:
                _STATE["last_error"] = err
                _STATE["last_run_at"] = now_str
                _STATE["last_trigger"] = trigger
            return {"success": False, "error": err}

        items = res.get("data") or []
        ok_items = [r for r in items if r.get("success")]
        clean_cnt = sum(1 for r in ok_items if r.get("status") == "clean")
        dirty_cnt = sum(1 for r in ok_items if r.get("status") == "dirty")
        summary = f"{len(ok_items)}/{len(msisdns)} hat kontrol edildi ({clean_cnt} Temiz, {dirty_cnt} Kirli)"

        # Excel ve (yetkili oturum varsa) ortak alan SMB senkronizasyonu
        shared_excel_mirror.trigger_excel_sync(delay_sec=0.5)

        with _STATE_LOCK:
            _STATE["last_run_at"] = now_str
            _STATE["last_trigger"] = trigger
            _STATE["last_summary"] = summary
            _STATE["last_error"] = ""
            _STATE["total_checked"] = len(ok_items)
            _STATE["clean_count"] = clean_cnt
            _STATE["dirty_count"] = dirty_cnt

        print(f"[AUTO-CHECK:{trigger.upper()}] {summary}")
        return {"success": True, "message": summary, "clean": clean_cnt, "dirty": dirty_cnt, "total": len(ok_items)}
    except Exception as e:
        err = str(e)
        with _STATE_LOCK:
            _STATE["last_error"] = err
            _STATE["last_run_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            _STATE["last_trigger"] = trigger
        return {"success": False, "error": err}
    finally:
        with _STATE_LOCK:
            _STATE["running"] = False
        _RUN_LOCK.release()


def trigger_manual_check_async() -> dict:
    """Kullanıcının manuel kontrol isteğini arka planda başlatır."""
    with _STATE_LOCK:
        if _STATE["running"]:
            return {"success": False, "error": "Kontrol şu an zaten çalışıyor."}
    threading.Thread(target=run_check_once, kwargs={"trigger": "manual"}, daemon=True).start()
    return {"success": True, "message": "Tüm hatların toplu kontrolü arka planda başlatıldı."}


def _scheduler_loop():
    global _LAST_SLOT_KEY
    while True:
        try:
            now = datetime.now()
            if START_HOUR <= now.hour <= END_HOUR and now.minute < 3:
                slot_key = now.strftime("%Y-%m-%d %H")
                if slot_key != _LAST_SLOT_KEY:
                    _LAST_SLOT_KEY = slot_key
                    run_check_once(trigger="auto")
        except Exception as e:
            print(f"[AUTO-CHECK LOOP UYARI] {e}")
        time.sleep(25)


def start_hourly_scheduler():
    """07:00-16:00 saatlik otomatik kontrol döngüsünü tek sefer başlatır."""
    global _STARTED
    if _STARTED:
        return
    _STARTED = True
    t = threading.Thread(target=_scheduler_loop, daemon=True)
    t.start()
    print(f"[AUTO-CHECK] 07:00-16:00 saatlik otomatik data kontrolü aktif (Sıradaki: {_compute_next_run_str()})")
