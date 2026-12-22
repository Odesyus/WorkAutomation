# -*- coding: utf-8 -*-
"""
Ekip İşlem Logu (Activity / Audit Log) Modülü — Şirket İçi Domain Paylaşımı.
- Her işlem SHARED_DATA_DIR/logs/<YYYYMMDDHHMMSS>_<sicil>_<rand>.json olarak ayrı dosyaya yazılır (%0 çakışma).
- Yerel data/activity_log.json dosyası da çevrimdışı yedek olarak tutulur.
- Arka planda SHARED_DATA_DIR/Otomasyon_Kayitlari.xlsx dosyası otomatik güncellenir.
"""

import json
import os
import re
import threading
import time
import uuid
from datetime import datetime

from core import config
from modules import shared_excel_mirror

LOCAL_LOG_FILE = os.path.join(config.DATA_DIR, "activity_log.json")
MAX_LOCAL_ITEMS = 150
MAX_SHARED_READ = 200

_LOCAL_LOCK = threading.Lock()
_SHARED_CACHE_LOCK = threading.Lock()
_SHARED_CACHE_ITEMS = []
_SHARED_CACHE_TS = 0.0
SHARED_CACHE_TTL_SEC = 5.0


def _shared_logs_dir():
    base = str(getattr(config, "SHARED_DATA_DIR", "") or "").strip()
    if not base:
        return ""
    try:
        d = os.path.join(base, "logs")
        os.makedirs(d, exist_ok=True)
        return d
    except Exception:
        return ""


def _load_local_unlocked():
    if not os.path.exists(LOCAL_LOG_FILE):
        return []
    try:
        with open(LOCAL_LOG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_local_unlocked(items):
    os.makedirs(os.path.dirname(LOCAL_LOG_FILE), exist_ok=True)
    tmp_path = f"{LOCAL_LOG_FILE}.tmp.{os.getpid()}.{threading.get_ident()}"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(items[:MAX_LOCAL_ITEMS], f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, LOCAL_LOG_FILE)


def _write_shared_async(entry: dict):
    def _run():
        global _SHARED_CACHE_TS
        sdir = _shared_logs_dir()
        if not sdir:
            return
        try:
            fname = f"{entry['id']}.json"
            target = os.path.join(sdir, fname)
            tmp = os.path.join(sdir, f".{entry['id']}.{os.getpid()}.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(entry, f, ensure_ascii=False, indent=2)
            os.replace(tmp, target)
            with _SHARED_CACHE_LOCK:
                _SHARED_CACHE_TS = 0.0
            shared_excel_mirror.trigger_excel_sync()
        except Exception as e:
            print(f"[ACTIVITY LOG SHARED WRITE UYARI] {e}")

    threading.Thread(target=_run, daemon=True).start()


def log_activity(user_name: str, user_sicil: str, category: str, action: str, detail: str = "", status: str = "info", msisdn: str = ""):
    """Yeni bir ekip işlem kaydı ekler (yerel + arka planda domain paylaşımı + Excel özeti)."""
    now = datetime.now()
    safe_sicil = re.sub(r"[^a-zA-Z0-9_-]", "", str(user_sicil or "usr")) or "usr"
    entry_id = f"{now.strftime('%Y%m%d%H%M%S')}_{safe_sicil}_{uuid.uuid4().hex[:6]}"
    entry = {
        "id": entry_id,
        "time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "ts": int(now.timestamp()),
        "msisdn": str(msisdn or "").strip(),
        "user_name": str(user_name or user_sicil or "Operatör").strip(),
        "user_sicil": str(user_sicil or "").strip(),
        "category": str(category or "other").strip().lower(),
        "action": str(action or "").strip(),
        "detail": str(detail or "").strip()[:260],
        "status": str(status or "info").strip().lower(),
    }

    with _LOCAL_LOCK:
        items = _load_local_unlocked()
        items.insert(0, entry)
        _save_local_unlocked(items[:MAX_LOCAL_ITEMS])

    _write_shared_async(entry)
    return entry


def log_msisdn_activities(user_name: str, user_sicil: str, category: str, action: str, records: list, status: str = "info"):
    """
    Birden fazla MSISDN için her MSISDN'e ayrı satır olacak şekilde toplu log kaydı ekler.
    records: [{'msisdn': '501...', 'detail': '...'}, ...] veya ['501...', ...]
    """
    if not records:
        return []
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    now_ts = int(now.timestamp())
    prefix = now.strftime("%Y%m%d%H%M%S")
    safe_sicil = re.sub(r"[^a-zA-Z0-9_-]", "", str(user_sicil or "usr")) or "usr"
    uname = str(user_name or user_sicil or "Operatör").strip()
    usicil = str(user_sicil or "").strip()
    cat = str(category or "other").strip().lower()
    act = str(action or "").strip()
    st = str(status or "info").strip().lower()

    entries = []
    for idx, rec in enumerate(records):
        if isinstance(rec, dict):
            m = str(rec.get("msisdn") or "").strip()
            det = str(rec.get("detail") or "").strip()[:260]
        else:
            m = str(rec or "").strip()
            det = ""
        if not m:
            continue
        entry_id = f"{prefix}_{idx:03d}_{safe_sicil}_{uuid.uuid4().hex[:5]}"
        entries.append({
            "id": entry_id,
            "time": now_str,
            "ts": now_ts,
            "msisdn": m,
            "user_name": uname,
            "user_sicil": usicil,
            "category": cat,
            "action": act,
            "detail": det,
            "status": st,
        })

    if not entries:
        return []

    with _LOCAL_LOCK:
        items = _load_local_unlocked()
        items = list(reversed(entries)) + items
        _save_local_unlocked(items[:MAX_LOCAL_ITEMS])

    def _write_batch():
        global _SHARED_CACHE_TS
        sdir = _shared_logs_dir()
        if not sdir:
            return
        try:
            for e in entries:
                target = os.path.join(sdir, f"{e['id']}.json")
                tmp = os.path.join(sdir, f".{e['id']}.{os.getpid()}.tmp")
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(e, f, ensure_ascii=False, indent=2)
                os.replace(tmp, target)
            with _SHARED_CACHE_LOCK:
                _SHARED_CACHE_TS = 0.0
            shared_excel_mirror.trigger_excel_sync()
        except Exception as ex:
            print(f"[ACTIVITY LOG BATCH WRITE UYARI] {ex}")

    threading.Thread(target=_write_batch, daemon=True).start()
    return entries


def _read_shared_items(force_refresh: bool = False):
    global _SHARED_CACHE_ITEMS, _SHARED_CACHE_TS
    sdir = _shared_logs_dir()
    if not sdir:
        return None

    with _SHARED_CACHE_LOCK:
        if not force_refresh and _SHARED_CACHE_ITEMS and (time.time() - _SHARED_CACHE_TS) < SHARED_CACHE_TTL_SEC:
            return list(_SHARED_CACHE_ITEMS)

    try:
        fnames = sorted(
            [fn for fn in os.listdir(sdir) if fn.endswith(".json")],
            reverse=True,
        )[:MAX_SHARED_READ]
        items = []
        for fn in fnames:
            try:
                with open(os.path.join(sdir, fn), "r", encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    d.setdefault("id", fn[:-5])
                    items.append(d)
            except Exception:
                continue
        items.sort(key=lambda x: str(x.get("time") or x.get("id") or ""), reverse=True)
        with _SHARED_CACHE_LOCK:
            _SHARED_CACHE_ITEMS = items
            _SHARED_CACHE_TS = time.time()
        return list(items)
    except Exception:
        return None


def list_activities(limit: int = 50, category: str = "all", user_filter: str = "all", force_refresh: bool = False):
    """Ekip işlem loglarını (domain paylaşımı + yerel birleşik) en yeniden eskiye döndürür."""
    shared_items = _read_shared_items(force_refresh=force_refresh)
    with _LOCAL_LOCK:
        local_items = _load_local_unlocked()

    merged_map = {}
    for it in (shared_items or []) + local_items:
        if isinstance(it, dict):
            key = str(it.get("id") or f"{it.get('time')}_{it.get('action')}")
            merged_map[key] = it

    all_items = sorted(
        merged_map.values(),
        key=lambda x: str(x.get("time") or x.get("id") or ""),
        reverse=True,
    )

    users = sorted({
        str(x.get("user_name") or "").strip()
        for x in all_items
        if str(x.get("user_name") or "").strip()
    })

    cat_low = str(category or "all").strip().lower()
    usr_low = str(user_filter or "all").strip().lower()

    filtered = []
    for x in all_items:
        if cat_low not in ("", "all") and str(x.get("category") or "").lower() != cat_low:
            continue
        if usr_low not in ("", "all") and str(x.get("user_name") or "").strip().lower() != usr_low:
            continue
        filtered.append(x)
        if len(filtered) >= max(1, min(200, int(limit or 50))):
            break

    return {
        "items": filtered,
        "users": users,
        "total": len(all_items),
        "cloud_enabled": shared_items is not None,
    }


def clear_activities():
    """Yerel ve domain paylaşımındaki işlem loglarını temizler."""
    global _SHARED_CACHE_ITEMS, _SHARED_CACHE_TS
    with _LOCAL_LOCK:
        _save_local_unlocked([])
    sdir = _shared_logs_dir()
    if sdir:
        for fn in os.listdir(sdir):
            if fn.endswith(".json"):
                try:
                    os.remove(os.path.join(sdir, fn))
                except Exception:
                    pass
    with _SHARED_CACHE_LOCK:
        _SHARED_CACHE_ITEMS = []
        _SHARED_CACHE_TS = 0.0
    shared_excel_mirror.trigger_excel_sync()
    return True
