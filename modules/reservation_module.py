# -*- coding: utf-8 -*-
"""
Ekip İçi Ortak Hat Rezervasyon / Kullanımda Kilidi Modülü (Firebase Realtime Database).
- MSISDN'ler buluta açık telefon numarası olarak değil, SHA-256 hash anahtarıyla (h_<16hex>) yazılır.
- Süresi dolan kilitler otomatik düşer.
- Temizliğe gönderme öncesi başka ekip üyesinin kullandığı hatlar için çakışma kontrolü sağlar.
"""

import hashlib
import re
import threading
import time
from datetime import datetime, timedelta

import requests
import urllib3

from core import config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

LOCKS_NODE = "line_locks"
_CACHE_LOCK = threading.Lock()
_CACHE_DATA = {}
_CACHE_TS = 0.0
CACHE_TTL_SEC = 5.0


def _base_url():
    return str(getattr(config, "FIREBASE_RTDB_URL", "") or "").rstrip("/")


def normalize_msisdn(msisdn: str) -> str:
    digits = re.sub(r"\D+", "", str(msisdn or "").strip())
    if len(digits) == 12 and digits.startswith("90"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("05"):
        digits = digits[1:]
    return digits or str(msisdn or "").strip()


def msisdn_key(msisdn: str) -> str:
    """MSISDN'i gizlilik için tek yönlü kısa hash anahtarına çevirir."""
    norm = normalize_msisdn(msisdn)
    digest = hashlib.sha256(f"tt_otm_lock::{norm}".encode("utf-8")).hexdigest()[:16]
    return f"h_{digest}"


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


def _cleanup_expired_async(expired_keys: list):
    if not expired_keys or not _base_url():
        return

    def _run():
        try:
            patch_body = {k: None for k in expired_keys}
            requests.patch(
                f"{_base_url()}/{LOCKS_NODE}.json",
                json=patch_body,
                timeout=8,
                verify=False,
            )
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


def get_all_locks(force_refresh: bool = False) -> dict:
    """
    Firebase'den tüm aktif hat kilitlerini çeker.
    Dönüş: { 'h_...': { 'user_name': ..., 'user_sicil': ..., 'note': ..., 'locked_at': ..., 'expires_at': ... }, ... }
    """
    global _CACHE_DATA, _CACHE_TS
    base = _base_url()
    if not base:
        return {}

    now = time.time()
    with _CACHE_LOCK:
        if not force_refresh and (now - _CACHE_TS) < CACHE_TTL_SEC:
            return dict(_CACHE_DATA)

    try:
        resp = requests.get(f"{base}/{LOCKS_NODE}.json", timeout=8, verify=False)
        if resp.status_code != 200:
            return dict(_CACHE_DATA)
        raw = resp.json()
        if not isinstance(raw, dict):
            raw = {}

        active = {}
        expired = []
        for k, v in raw.items():
            if not isinstance(v, dict) or _is_expired(v):
                expired.append(k)
            else:
                active[k] = v

        if expired:
            _cleanup_expired_async(expired)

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
    """Bir veya daha fazla hattı mevcut kullanıcı adına rezerve eder."""
    global _CACHE_TS
    base = _base_url()
    if not base:
        return {"success": False, "error": "Firebase RTDB adresi yapılandırılmamış."}

    clean_msisdns = [str(m).strip() for m in (msisdns or []) if str(m).strip()]
    if not clean_msisdns:
        return {"success": False, "error": "Kilitlenecek hat seçilmedi."}

    hours = max(1, min(int(hours or 8), 168))  # 1 saat - 7 gün
    now_dt = datetime.now()
    exp_dt = now_dt + timedelta(hours=hours)

    entry = {
        "user_name": (user_name or user_sicil or "Ekip Üyesi").strip(),
        "user_sicil": str(user_sicil or "").strip(),
        "note": str(note or "").strip()[:120],
        "source": source,
        "locked_at": now_dt.strftime("%Y-%m-%d %H:%M"),
        "expires_at": exp_dt.strftime("%Y-%m-%d %H:%M"),
    }

    patch_payload = {msisdn_key(m): entry for m in clean_msisdns}
    try:
        resp = requests.patch(
            f"{base}/{LOCKS_NODE}.json",
            json=patch_payload,
            timeout=10,
            verify=False,
        )
        if resp.status_code not in (200, 204):
            return {"success": False, "error": f"Firebase yazma hatası (HTTP {resp.status_code})"}

        with _CACHE_LOCK:
            _CACHE_DATA.update(patch_payload)
            _CACHE_TS = time.time()

        return {"success": True, "count": len(clean_msisdns), "lock": entry}
    except Exception as e:
        return {"success": False, "error": f"Firebase bağlantı hatası: {e}"}


def unlock_lines(msisdns: list) -> dict:
    """Bir veya daha fazla hattın rezervasyon kilidini kaldırır."""
    global _CACHE_TS
    base = _base_url()
    if not base:
        return {"success": False, "error": "Firebase RTDB adresi yapılandırılmamış."}

    clean_msisdns = [str(m).strip() for m in (msisdns or []) if str(m).strip()]
    if not clean_msisdns:
        return {"success": False, "error": "Serbest bırakılacak hat seçilmedi."}

    patch_payload = {msisdn_key(m): None for m in clean_msisdns}
    try:
        resp = requests.patch(
            f"{base}/{LOCKS_NODE}.json",
            json=patch_payload,
            timeout=10,
            verify=False,
        )
        if resp.status_code not in (200, 204):
            return {"success": False, "error": f"Firebase silme hatası (HTTP {resp.status_code})"}

        with _CACHE_LOCK:
            for k in patch_payload:
                _CACHE_DATA.pop(k, None)
            _CACHE_TS = time.time()

        return {"success": True, "count": len(clean_msisdns)}
    except Exception as e:
        return {"success": False, "error": f"Firebase bağlantı hatası: {e}"}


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
