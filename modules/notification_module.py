# -*- coding: utf-8 -*-
"""
Canlı Bildirim Merkezi Modülü.
- Opera aktivasyon bitiş/hata ve Temizlik Monitörü sonuçlarını bildirim olarak kaydeder.
- Web arayüzündeki 🔔 Bildirim Zili bu listeyi periyodik çeker ve yeni bildirimde masaüstü/toast uyarısı verir.
"""

import threading
import uuid
from datetime import datetime

_LOCK = threading.Lock()
_NOTIFICATIONS = []
MAX_NOTIFICATIONS = 40


def push_notification(title: str, message: str, level: str = "info", link: str = ""):
    """Yeni bir canlı bildirim ekler. level: 'success' | 'warning' | 'error' | 'info'"""
    entry = {
        "id": uuid.uuid4().hex[:10],
        "title": str(title or "").strip(),
        "message": str(message or "").strip(),
        "level": level if level in ("success", "warning", "error", "info") else "info",
        "link": str(link or "").strip(),
        "created_at": datetime.now().strftime("%H:%M:%S"),
        "read": False,
    }
    with _LOCK:
        _NOTIFICATIONS.insert(0, entry)
        if len(_NOTIFICATIONS) > MAX_NOTIFICATIONS:
            del _NOTIFICATIONS[MAX_NOTIFICATIONS:]
    return entry


def list_notifications():
    with _LOCK:
        items = [dict(x) for x in _NOTIFICATIONS]
    unread = sum(1 for x in items if not x.get("read"))
    return {"items": items, "unread": unread}


def mark_all_read():
    with _LOCK:
        for x in _NOTIFICATIONS:
            x["read"] = True
    return True


def clear_all():
    with _LOCK:
        _NOTIFICATIONS.clear()
    return True
