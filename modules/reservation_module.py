# -*- coding: utf-8 -*-
"""
Ekip İçi Ortak Hat Rezervasyon / Kullanımda Kilidi Modülü (Şirket İçi Domain Paylaşımı).
- Her kilitli hat SHARED_DATA_DIR/locks/<msisdn>.json olarak ayrı bir dosyada tutulur (%0 çakışma).
- Süresi dolan kilit dosyaları otomatik silinir.
- Her güncellemede arka planda SHARED_DATA_DIR/Otomasyon_Kayitlari.xlsx özeti yenilenir.
"""

import json
import os
import re
import threading
import time
from datetime import datetime, timedelta

from core import config
from modules import shared_excel_mirror

_CACHE_LOCK = threading.Lock()
_CACHE_DATA = {}
_CACHE_TS = 0.0
CACHE_TTL_SEC = 4.0


def _locks_dir():
    base = str(getattr(config, "SHARED_DATA_DIR", "") or "").strip()
    if base:
        try:
            d = os.path.join(base, "locks")
            os.makedirs(d, exist_ok=True)
            return d
        except Exception:
            pass
    # Ağ paylaşımına geçici erişim yoksa yerel yedek klasöre düş
    local_d = os.path.join(config.DATA_DIR, "shared_fallback", "locks")
    os.makedirs(local_d, exist_ok=True)
    return local_d


def normalize_msisdn(msisdn: str) -> str:
    digits = re.sub(r"\D+", "", str(msisdn or "").strip())
    if len(digits) == 12 and digits.startswith("90"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("05"):
        digits = digits[1:]
    return digits or str(msisdn or "").strip()


def msisdn_key(msisdn: str) -> str:
    """Dosya adı için güvenli normalize MSISDN anahtarı döndürür."""
    return normalize_msisdn(msisdn)


def _is_expired(entry: dict) -> bool:
    if not isinstance(entry, dict):
        return True
    exp_str = str(entry.get("expires_at") or "").strip()
    if not exp_str:
        return False
    try:
        exp_dt = datetime.strptime(exp_str, "%Y-%m-%d %H:%M")
        return datetime.now() > exp_dt
    except Exception:
        return False


def get_all_locks(force_refresh: bool = False) -> dict:
    """
    Domain paylaşımındaki (locks/*.json) tüm aktif hat kilitlerini okur.
    Dönüş: { '<norm_msisdn>': { 'msisdn': ..., 'user_name': ..., 'user_sicil': ..., 'note': ..., 'locked_at': ..., 'expires_at': ... }, ... }
    """
    global _CACHE_DATA, _CACHE_TS
    now = time.time()
    with _CACHE_LOCK:
        if not force_refresh and (now - _CACHE_TS) < CACHE_TTL_SEC:
            return dict(_CACHE_DATA)

    try:
        ldir = _locks_dir()
        active = {}
        expired_files = []
        for fname in os.listdir(ldir):
            if not fname.endswith(".json"):
                continue
            fpath = os.path.join(ldir, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    entry = json.load(f)
                if not isinstance(entry, dict) or _is_expired(entry):
                    expired_files.append(fpath)
                else:
                    k = msisdn_key(entry.get("msisdn") or fname[:-5])
                    entry.setdefault("msisdn", k)
                    active[k] = entry
            except Exception:
                continue

        if expired_files:
            for ep in expired_files:
                try:
                    os.remove(ep)
                except Exception:
                    pass
            shared_excel_mirror.trigger_excel_sync()

        with _CACHE_LOCK:
            _CACHE_DATA = active
            _CACHE_TS = time.time()
        return dict(active)
    except Exception as e:
        print(f"[RESERVATION GET HATA] {e}")
        with _CACHE_LOCK:
            return dict(_CACHE_DATA)


def map_locks_for_msisdns(msisdns: list, force_refresh: bool = False) -> dict:
    """Verilen MSISDN listesi için { msisdn: lock_info } sözlüğü döndürür."""
    all_locks = get_all_locks(force_refresh=force_refresh)
    out = {}
    for m in (msisdns or []):
        m_str = str(m or "").strip()
        if not m_str:
            continue
        k = msisdn_key(m_str)
        if k in all_locks:
            out[m_str] = all_locks[k]
    return out


def lock_lines(msisdns: list, user_name: str, user_sicil: str = "", note: str = "", hours: int = 8, source: str = "manual") -> dict:
    """Bir veya daha fazla hattı mevcut kullanıcı adına domain klasöründe rezerve eder."""
    global _CACHE_TS
    clean_msisdns = [str(m).strip() for m in (msisdns or []) if str(m).strip()]
    if not clean_msisdns:
        return {"success": False, "error": "Kilitlenecek hat seçilmedi."}

    hours = max(1, min(int(hours or 8), 168))
    now_dt = datetime.now()
    exp_dt = now_dt + timedelta(hours=hours)

    try:
        ldir = _locks_dir()
        written = {}
        for m in clean_msisdns:
            k = msisdn_key(m)
            entry = {
                "msisdn": k,
                "user_name": (user_name or user_sicil or "Ekip Üyesi").strip(),
                "user_sicil": str(user_sicil or "").strip(),
                "note": str(note or "").strip()[:120],
                "source": source,
                "locked_at": now_dt.strftime("%Y-%m-%d %H:%M"),
                "expires_at": exp_dt.strftime("%Y-%m-%d %H:%M"),
            }
            target = os.path.join(ldir, f"{k}.json")
            tmp = os.path.join(ldir, f".{k}.{os.getpid()}.{threading.get_ident()}.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(entry, f, ensure_ascii=False, indent=2)
            os.replace(tmp, target)
            written[k] = entry

        with _CACHE_LOCK:
            _CACHE_DATA.update(written)
            _CACHE_TS = time.time()

        shared_excel_mirror.trigger_excel_sync()
        return {"success": True, "count": len(clean_msisdns), "lock": next(iter(written.values()))}
    except Exception as e:
        return {"success": False, "error": f"Ortak klasöre yazma hatası: {e}"}


def unlock_lines(msisdns: list) -> dict:
    """Bir veya daha fazla hattın rezervasyon kilidini kaldırır."""
    global _CACHE_TS
    clean_msisdns = [str(m).strip() for m in (msisdns or []) if str(m).strip()]
    if not clean_msisdns:
        return {"success": False, "error": "Serbest bırakılacak hat seçilmedi."}

    try:
        ldir = _locks_dir()
        removed_keys = []
        for m in clean_msisdns:
            k = msisdn_key(m)
            target = os.path.join(ldir, f"{k}.json")
            if os.path.exists(target):
                try:
                    os.remove(target)
                except Exception:
                    pass
            removed_keys.append(k)

        with _CACHE_LOCK:
            for k in removed_keys:
                _CACHE_DATA.pop(k, None)
            _CACHE_TS = time.time()

        shared_excel_mirror.trigger_excel_sync()
        return {"success": True, "count": len(clean_msisdns)}
    except Exception as e:
        return {"success": False, "error": f"Kilit silme hatası: {e}"}


def check_conflicts(msisdns: list, current_user_sicil: str = "", current_user_name: str = "") -> list:
    """
    Temizliğe gönderilmek istenen MSISDN listesinde şu an rezerve edilmiş hatları bulur.
    Her çakışma için { msisdn, user_name, user_sicil, note, locked_at, expires_at, is_mine } döndürür.
    """
    locks_map = map_locks_for_msisdns(msisdns, force_refresh=True)
    conflicts = []
    cur_sicil = str(current_user_sicil or "").strip()
    cur_name = str(current_user_name or "").strip().lower()

    for m, info in locks_map.items():
        lk_sicil = str(info.get("user_sicil") or "").strip()
        lk_name = str(info.get("user_name") or "").strip().lower()
        is_mine = (cur_sicil and lk_sicil and cur_sicil == lk_sicil) or (cur_name and lk_name and cur_name == lk_name)
        conflicts.append({
            "msisdn": m,
            "user_name": info.get("user_name", "Bilinmiyor"),
            "user_sicil": lk_sicil,
            "note": info.get("note", ""),
            "locked_at": info.get("locked_at", ""),
            "expires_at": info.get("expires_at", ""),
            "is_mine": bool(is_mine),
        })
    return conflicts
