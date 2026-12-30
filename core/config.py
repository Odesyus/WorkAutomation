# -*- coding: utf-8 -*-
"""
Yapılandırma Modülü (Shared vs Personal Configuration)
- ORTAKLAR: DB IP/DSN'leri, SSH bilgileri, Sistem URL'leri, Opera/MDM/ES kullanıcıları
- ORTAK OLMAYANLAR (Bireysel): DB kullanıcı/şifreleri, TestPortal kullanıcı/şifresi, TestPortal kullanıcı listesi
Bireysel veriler 'local_config.json' ve 'users.json' içinde tutulur, Git'e aktarılmaz (.gitignore).
"""

import os
import sys
import json
import threading

APP_VERSION = "2.0"
GITHUB_REPO = "Odesyus/WorkAutomation"
IS_FROZEN = getattr(sys, "frozen", False)
SERVER_MODE = os.environ.get("SERVER_MODE", "1" if os.name != "nt" else "0") == "1"
PHONE_BRIDGE_PORT = int(os.environ.get("PHONE_BRIDGE_PORT", "8080"))

_VERSION_CACHE = None


def get_app_version_info():
    """Git commit sayisi ve kisa hash'ten otomatik guncellenen surum bilgisini dondurur."""
    global _VERSION_CACHE
    if _VERSION_CACHE is not None:
        return _VERSION_CACHE

    info = {
        "short": f"v{APP_VERSION}.0",
        "commit": "",
        "date": "",
        "subject": "",
        "display": f"v{APP_VERSION}.0",
    }
    try:
        import subprocess
        kw = {"capture_output": True, "text": True, "timeout": 3, "cwd": ROOT_DIR}
        if os.name == "nt":
            kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        rc_cnt = subprocess.run(["git", "rev-list", "--count", "HEAD"], **kw)
        rc_log = subprocess.run(["git", "log", "-1", "--format=%h|%cd|%s", "--date=format:%d.%m.%Y %H:%M"], **kw)
        if rc_cnt.returncode == 0 and rc_log.returncode == 0:
            cnt = (rc_cnt.stdout or "").strip()
            parts = (rc_log.stdout or "").strip().split("|", 2)
            sha = parts[0] if len(parts) > 0 else ""
            dt = parts[1] if len(parts) > 1 else ""
            subj = parts[2] if len(parts) > 2 else ""
            if cnt.isdigit():
                info["short"] = f"v{APP_VERSION}.{cnt}"
            info["commit"] = sha
            info["date"] = dt
            info["subject"] = subj
            info["display"] = f"{info['short']} • {sha}" if sha else info["short"]
    except Exception:
        pass

    _VERSION_CACHE = info
    return info

ROOT_DIR = os.path.dirname(sys.executable) if IS_FROZEN else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE_DIR = getattr(sys, "_MEIPASS", ROOT_DIR)
CONFIG_DIR = os.path.join(ROOT_DIR, "config")
DATA_DIR = os.path.join(ROOT_DIR, "data")
DRIVERS_DIR = os.path.join(ROOT_DIR, "drivers")
os.makedirs(CONFIG_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

# Paketlenmis (bundled) Playwright Chromium varsa otomatik kullan
_BUNDLED_PW_DIR = os.path.join(DRIVERS_DIR, "ms-playwright")
if os.path.isdir(_BUNDLED_PW_DIR) and "PLAYWRIGHT_BROWSERS_PATH" not in os.environ:
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = _BUNDLED_PW_DIR

LOCAL_CONFIG_FILE = os.path.join(CONFIG_DIR, "local_config.json")
LOCAL_CONFIG_EXAMPLE = os.path.join(CONFIG_DIR, "local_config.example.json")

# Eski kök dizin konumundan otomatik taşıma (geriye dönük uyumluluk)
_LEGACY_LOCAL_CONFIG = os.path.join(ROOT_DIR, "local_config.json")
if not os.path.exists(LOCAL_CONFIG_FILE) and os.path.exists(_LEGACY_LOCAL_CONFIG):
    try:
        os.replace(_LEGACY_LOCAL_CONFIG, LOCAL_CONFIG_FILE)
    except Exception:
        pass

# =============================================================================
# 1. ORTAK BİLGİLER (SHARED CONFIGURATION - TÜM KULLANICILAR İÇİN AYNI)
# =============================================================================

# Veritabanı DSN ve IP Bilgileri (Ortak)
BSCS_DB = {
    'dsn': '10.132.3.46:1535/BSPR',
    'username': '',  # local_config.json'dan doldurulur
    'password': ''   # local_config.json'dan doldurulur
}

CMPDB_DB = {
    'dsn': '10.248.71.115:1521/CMPDBT'
}

MERNS_DB = {
    'dsn': '10.248.71.115:1521/MERNIST'
}

# SSH Sunucu Bilgileri (Kullanıcı tarafından yerel config'e eklenir)
SSH_CONFIG = {
    'host': '',
    'port': 22,
    'username': '',
    'password': '',
    'timeout': 15
}

# Ortak Sistem URL'leri
URLS = {
    'opera': 'http://10.248.67.23:8001/MTS/faces/index',
    'mdm': 'https://test-cdp.turktelekom.com.tr/ui/home.html#/dashboard',
    'mdm_device_add': 'https://test-cdp.turktelekom.com.tr/ui/home.html#/deviceAdd',
    'es': 'http://10.132.1.11:8080/ui/#/dashboard',
    'es_device_add': 'http://10.132.1.11:8080/ui/#/deviceAdd',
    'testportal': 'https://testportal'
}

# Ekip İçi Ortak Domain Paylaşım Klasörü (Hat Kilitleri, Ekip İşlem Logu & Otomatik Excel Özeti)
# Windows'ta doğrudan UNC paylaşımına yazar; Linux sunucuda yerel merkezi klasöre (data/shared_store)
# yazar ve yetkili bir kullanıcı giriş yaptığında SMB üzerinden ortak alana da senkronize eder.
SMB_SHARE_HOST = os.environ.get("SMB_SHARE_HOST", "s0002stgc.turktelekom.intra")
SMB_SHARE_NAME = os.environ.get("SMB_SHARE_NAME", "Urun_Servis_Test$")
SMB_SHARE_SUBPATH = os.environ.get("SMB_SHARE_SUBPATH", "Urun_Servis_Test/_OtomasyonData")
SMB_DOMAIN = os.environ.get("SMB_DOMAIN", "TURKTELEKOM")

if os.name == "nt":
    SHARED_DATA_DIR = os.environ.get(
        "SHARED_DATA_DIR",
        r"\\s0002stgc.turktelekom.intra\Urun_Servis_Test$\Urun_Servis_Test\_OtomasyonData",
    )
else:
    SHARED_DATA_DIR = os.environ.get(
        "SHARED_DATA_DIR",
        os.path.join(DATA_DIR, "shared_store"),
    )
    os.makedirs(SHARED_DATA_DIR, exist_ok=True)

# Opera Kullanıcıları (Ortak / Koda gömülü)
OPERA_USERS = {
    '61044774': {
        'username': '61044774',
        'password': 'aa1234',
        'label': '61044774 (Varsayılan)'
    },
    'CC51': {
        'username': 'CC51',
        'password': 'aa1234',
        'label': 'CC51'
    }
}

# Opera MTS (Geriye dönük uyumluluk)
OPERA_MTS = {
    'url': URLS['opera'],
    'user': '61044774',
    'password': 'aa1234'
}

# MDM ve ES Yapılandırması (Ortak)
MDM_ES = {
    'mdm_url': URLS['mdm'],
    'mdm_device_add_url': URLS['mdm_device_add'],
    'es_url': URLS['es'],
    'es_device_add_url': URLS['es_device_add'],
    'user': 'superadmin',
    'password': 'superadmin'
}

# TestPortal Genel Bilgileri (URL Ortak, Kullanıcı local_config'den gelir)
TESTPORTAL = {
    'url': URLS['testportal'],
    'user': '',
    'password': ''
}

# Hazır Test Müşterileri (MernsDB yedeği)
TEST_CUSTOMERS = [
    {'dt': '10/10/1970', 'tckn': '38411559398', 'ad': 'YELDA', 'soyad': 'BURAK'},
    {'dt': '24/4/1941',  'tckn': '77373753710', 'ad': 'ÖMER',  'soyad': 'YUSUF'},
    {'dt': '25/6/1989',  'tckn': '76662341690', 'ad': 'FERHAN','soyad': 'REŞAT'},
]

# =============================================================================
# 2. ORTAK OLMAYAN / BİREYSEL YAPILANDIRMA (LOCAL_CONFIG YÖNETİMİ)
# =============================================================================

def load_local_config():
    """
    Yerel kullanıcı yapılandırmasını (local_config.json) okur.
    Dosya yoksa local_config.example.json şablonunu kopyalayarak oluşturur.
    """
    if not os.path.exists(LOCAL_CONFIG_FILE):
        default_data = {
            "db": {
                "bscs": {"username": "", "password": ""},
                "cmpdb": {"username": "", "password": ""},
                "merns": {"username": "", "password": ""}
            },
            "testportal": {"user": "", "password": ""},
            "credentials": {"sicil": "", "password": "", "name": ""},
            "default_opera_user": "61044774"
        }
        if os.path.exists(LOCAL_CONFIG_EXAMPLE):
            try:
                with open(LOCAL_CONFIG_EXAMPLE, "r", encoding="utf-8") as f:
                    default_data = json.load(f)
            except Exception:
                pass
        save_local_config(default_data)
        return default_data

    try:
        with open(LOCAL_CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[CONFIG] local_config.json okuma hatası: {e}")
        return {}


def save_local_config(data):
    """Bireysel yapılandırmayı local_config.json dosyasına kaydeder ve bellekteki değerleri yeniler."""
    try:
        with open(LOCAL_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        if '_sync_runtime_config' in globals():
            _sync_runtime_config(data)
        return True
    except Exception as e:
        print(f"[CONFIG] local_config.json kaydetme hatası: {e}")
        return False


def get_secret_key():
    """
    Her kurulum için makineye özel, güvenli ve rastgele bir SECRET_KEY üretir ve saklar.
    """
    cfg = load_local_config()
    secret = cfg.get("secret_key")
    if not secret:
        import secrets
        secret = secrets.token_hex(32)
        cfg["secret_key"] = secret
        save_local_config(cfg)
    return secret

# Flask Gizli Anahtarı (Makineye özel dinamik)
SECRET_KEY = get_secret_key()


def _sync_runtime_config(local_cfg=None):
    """local_config.json'dan okunan değerleri global config değişkenleriyle senkronize eder."""
    if local_cfg is None:
        local_cfg = load_local_config()

    db_cfg = local_cfg.get("db", {})
    bscs = db_cfg.get("bscs", {})
    BSCS_DB['username'] = bscs.get('username', '')
    BSCS_DB['password'] = bscs.get('password', '')

    tp = local_cfg.get("testportal", {})
    TESTPORTAL['user'] = tp.get('user', '')
    TESTPORTAL['password'] = tp.get('password', '')


def get_db_credentials(service='bscs'):
    """
    İlgili veritabanı servisi için kullanıcı adı ve şifresini döndürür.
    service: 'bscs' | 'cmpdb' | 'merns'
    """
    cfg = load_local_config()
    db_group = cfg.get("db", {})
    return db_group.get(service, {})


def get_testportal_credentials():
    """TestPortal için kullanıcının bireysel kullanıcı adı ve şifresini döndürür."""
    cfg = load_local_config()
    return cfg.get("testportal", {})


def get_user_credentials():
    """Giriş yapmış kullanıcının sicil ve şifre bilgilerini döndürür."""
    cfg = load_local_config()
    return cfg.get("credentials", {})


def save_user_session_credentials(sicil, password, full_name):
    """
    Giriş yapan kullanıcının sicil ve şifresini hem genel 'credentials'
    hem de 'testportal' altına kaydeder; diğer sistemlerde doğrudan kullanılmasını sağlar.
    """
    cfg = load_local_config()
    cfg['credentials'] = {
        'sicil': str(sicil).strip(),
        'password': str(password).strip(),
        'name': str(full_name).strip()
    }
    cfg.setdefault('testportal', {})
    cfg['testportal']['user'] = str(sicil).strip()
    cfg['testportal']['password'] = str(password).strip()

    # Eğer BSCS kullanıcısı boş ise sicil numarasından varsayılan oluştur
    cfg.setdefault('db', {})
    cfg['db'].setdefault('bscs', {})
    if not cfg['db']['bscs'].get('username'):
        cfg['db']['bscs']['username'] = f"U{str(sicil).strip()}"

    save_local_config(cfg)
    return cfg


# Çok kullanıcılı sunucu modu için RAM içi oturum kimlik deposu (diske/Git'e yazılmaz)
_SESSION_CREDS_LOCK = threading.Lock()
_SESSION_CREDS = {}  # { sicil: { 'sicil': ..., 'password': ..., 'name': ..., 'last_seen': float } }


def register_session_creds(sicil, password, full_name=""):
    """Giriş yapan kullanıcının domain/TestPortal bilgisini yalnızca RAM'de tutar."""
    import time as _t
    key = str(sicil or "").strip()
    if not key or not password:
        return
    with _SESSION_CREDS_LOCK:
        _SESSION_CREDS[key] = {
            "sicil": key,
            "password": str(password),
            "name": str(full_name or key).strip(),
            "last_seen": _t.time(),
        }


def get_session_creds(sicil=None):
    """Belirli bir sicilin (veya en son giriş yapan kullanıcının) RAM'deki bilgisini döndürür."""
    with _SESSION_CREDS_LOCK:
        if sicil:
            return dict(_SESSION_CREDS.get(str(sicil).strip()) or {})
        if not _SESSION_CREDS:
            return {}
        latest = max(_SESSION_CREDS.values(), key=lambda x: x.get("last_seen", 0))
        return dict(latest)


def get_all_session_creds():
    """SMB senkronizasyonu için en güncel olandan başlayarak tüm aktif oturum bilgilerini döndürür."""
    with _SESSION_CREDS_LOCK:
        return sorted([dict(v) for v in _SESSION_CREDS.values()], key=lambda x: x.get("last_seen", 0), reverse=True)


# Modül yüklendiğinde yerel yapılandırmayı bağla
_sync_runtime_config()
