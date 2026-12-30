# -*- coding: utf-8 -*-
"""
Web DB Sorgu & Yönetim Merkezi (Oracle / MySQL-MariaDB / MSSQL).
- Kalıcı veritabanı profilleri ve hazır SQL scriptleri: config/db_profiles.json
- Ayarlar'daki bireysel DB'ler (BSCS, CMPDB, MERNS) local_config.json ile çift yönlü senkron çalışır.
- Dokümanlardan çıkarılan tüm DB bağlantıları (Argela MySQL, CMAS, BTK JRT, MNP Tone, RBT MSSQL,
  RADIUS/APN, MDM, Centrex/OIM, MOIM, Opera UNICORN) hazır sorgularıyla birlikte gelir.
- SELECT sonuçlarını tablo olarak döndürür, Oracle DBMS_OUTPUT yakalar, DML (INSERT/UPDATE/DELETE)
  için etkilenen satır sayısını döndürür ve ALM kanıtı (.txt) / CSV export sağlar.
"""

import copy
import csv
import io
import json
import os
import re
import threading
import time
import uuid
from datetime import datetime, date
from decimal import Decimal

from core import config

PROFILES_FILE = os.path.join(config.CONFIG_DIR, "db_profiles.json")
_PROFILES_LOCK = threading.Lock()
_THICK_INIT_LOCK = threading.Lock()
_THICK_INITIALIZED = False

MAX_ROWS_RETURN = 500


def _current_user_sicil(explicit_sicil=None):
    """Çok kullanıcılı sunucu modunda aktif oturumun sicil numarasını döndürür."""
    if explicit_sicil:
        return re.sub(r"[^A-Za-z0-9_.-]", "", str(explicit_sicil).strip())
    if not getattr(config, "SERVER_MODE", False):
        return ""
    try:
        from flask import has_request_context, session
        if has_request_context():
            u = (session.get("user") or {}).get("user") or ""
            return re.sub(r"[^A-Za-z0-9_.-]", "", str(u).strip())
    except Exception:
        pass
    return ""


def _profiles_file_path(explicit_sicil=None):
    """
    Linux merkezi sunucu modunda (SERVER_MODE=True) her kullanıcının DB profillerini
    kendi sicil klasöründe (config/user_profiles/<sicil>/db_profiles.json) izole tutar.
    """
    sicil = _current_user_sicil(explicit_sicil)
    if sicil:
        return os.path.join(config.CONFIG_DIR, "user_profiles", sicil, "db_profiles.json")
    return PROFILES_FILE


# ============================================================================
# VARSAYILAN VERİTABANI PROFİLLERİ (AYARLAR + DOKÜMANLAR)
# ============================================================================

# DB profilleri GitHub'a kaydedilmez; her kullanıcı kendi config/db_profiles.json dosyasına ekler.
DEFAULT_DB_PROFILES = []


# ============================================================================
# PROFİL YÖNETİMİ (config/db_profiles.json + local_config.json SENKRON)
# ============================================================================

def _save_profiles_unlocked(profiles, path=None):
    target = path or _profiles_file_path()
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = f"{target}.tmp.{os.getpid()}.{threading.get_ident()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)
    os.replace(tmp, target)


def _sync_from_local_config(profile: dict):
    """config_key (bscs/cmpdb/merns) olan DB'ler için Ayarlar'daki (local_config.json) bilgileri birleştirir."""
    cfg_key = profile.get("config_key")
    if not cfg_key:
        return profile
    try:
        creds = config.get_db_credentials(cfg_key)
        if creds.get("username") and not profile.get("user"):
            profile["user"] = creds["username"]
        if creds.get("password") and not profile.get("pass"):
            profile["pass"] = creds["password"]
    except Exception:
        pass
    return profile


def _sync_to_local_config(cfg_key: str, user: str, password: str):
    """bscs/cmpdb/merns DB bilgileri DB Konsolu'ndan değiştirilirse (tek kullanıcılı modda) local_config.json'u günceller."""
    if getattr(config, "SERVER_MODE", False):
        return
    if cfg_key not in ("bscs", "cmpdb", "merns"):
        return
    try:
        local_cfg = config.load_local_config()
        local_cfg.setdefault("db", {})
        local_cfg["db"].setdefault(cfg_key, {})
        local_cfg["db"][cfg_key]["username"] = user
        local_cfg["db"][cfg_key]["password"] = password
        config.save_local_config(local_cfg)
        config.apply_local_config()
    except Exception as e:
        print(f"[DB CONSOLE SYNC HATA] {e}")


def load_profiles():
    path = _profiles_file_path()
    with _PROFILES_LOCK:
        if not os.path.exists(path):
            defaults = copy.deepcopy(DEFAULT_DB_PROFILES)
            _save_profiles_unlocked(defaults, path=path)
            return defaults
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception as e:
            print(f"[DB PROFIL OKUMA HATASI] {e}")
        defaults = copy.deepcopy(DEFAULT_DB_PROFILES)
        _save_profiles_unlocked(defaults)
        return defaults


def get_public_profiles():
    profiles = load_profiles()
    out = []
    for p in profiles:
        pc = copy.deepcopy(p)
        _sync_from_local_config(pc)
        scripts_pub = []
        for sc in pc.get("scripts", []):
            sql_str = sc.get("sql", "")
            has_ph = any(ph in sql_str for ph in ("{MSISDN}", "{RAW_MSISDN}", "{PARAM}", "{TCKN}", "{IMSI}"))
            scripts_pub.append({
                "id": sc.get("id", ""),
                "name": sc.get("name", ""),
                "desc": sc.get("desc", ""),
                "sql": sql_str,
                "needs_param": bool(sc.get("needs_param", False)) or has_ph,
                "param_placeholder": sc.get("param_placeholder", "Parametre / MSISDN / TCKN giriniz..."),
                "is_write": bool(sc.get("is_write", False)),
            })
        out.append({
            "id": pc.get("id", ""),
            "name": pc.get("name", ""),
            "db_type": pc.get("db_type", "oracle"),
            "oracle_thick": bool(pc.get("oracle_thick", False)),
            "config_key": pc.get("config_key", ""),
            "badge": pc.get("badge", f"{pc.get('host', '')}:{pc.get('port', '')}"),
            "icon": pc.get("icon", "fa-database"),
            "description": pc.get("description", ""),
            "host": pc.get("host", ""),
            "port": int(pc.get("port", 1521) or 1521),
            "database": pc.get("database", ""),
            "user": pc.get("user", ""),
            "pass": pc.get("pass", ""),
            "scripts": scripts_pub,
        })
    return out


def upsert_db_profile(data: dict):
    name = str(data.get("name", "")).strip()
    if not name:
        return {"success": False, "error": "Veritabanı adı boş olamaz."}

    db_id = str(data.get("id", "")).strip()
    db_type = str(data.get("db_type", "oracle")).strip().lower()
    if db_type not in ("oracle", "mysql", "mssql"):
        db_type = "oracle"
    host = str(data.get("host", "")).strip()
    default_ports = {"oracle": 1521, "mysql": 3306, "mssql": 1433}
    port = int(data.get("port", default_ports[db_type]) or default_ports[db_type])
    database = str(data.get("database", "")).strip()
    user = str(data.get("user", "")).strip()
    password = str(data.get("pass", ""))
    oracle_thick = bool(data.get("oracle_thick", False))
    description = str(data.get("description", "")).strip()
    badge = str(data.get("badge", "")).strip() or (f"{host}:{port}/{database}" if host and database else host or db_type.upper())
    icon = str(data.get("icon", "")).strip() or "fa-database"

    with _PROFILES_LOCK:
        _pf = _profiles_file_path()
        profiles = json.load(open(_pf, "r", encoding="utf-8")) if os.path.exists(_pf) else copy.deepcopy(DEFAULT_DB_PROFILES)
        existing = next((x for x in profiles if x.get("id") == db_id), None) if db_id else None
        if existing:
            existing.update({
                "name": name,
                "db_type": db_type,
                "oracle_thick": oracle_thick,
                "badge": badge,
                "icon": icon,
                "description": description,
                "host": host,
                "port": port,
                "database": database,
                "user": user,
                "pass": password,
            })
            saved_id = existing["id"]
            cfg_key = existing.get("config_key", "")
        else:
            slug = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or "db"
            saved_id = f"{slug}_{uuid.uuid4().hex[:5]}"
            cfg_key = ""
            profiles.append({
                "id": saved_id,
                "name": name,
                "db_type": db_type,
                "oracle_thick": oracle_thick,
                "config_key": "",
                "badge": badge,
                "icon": icon,
                "description": description or f"{db_type.upper()} veritabanı bağlantısı",
                "host": host,
                "port": port,
                "database": database,
                "user": user,
                "pass": password,
                "scripts": []
            })
        _save_profiles_unlocked(profiles)

    if cfg_key:
        _sync_to_local_config(cfg_key, user, password)

    return {"success": True, "db_id": saved_id, "profiles": get_public_profiles()}


def delete_db_profile(db_id: str):
    with _PROFILES_LOCK:
        _pf = _profiles_file_path()
        profiles = json.load(open(_pf, "r", encoding="utf-8")) if os.path.exists(_pf) else copy.deepcopy(DEFAULT_DB_PROFILES)
        new_profiles = [x for x in profiles if x.get("id") != db_id]
        if len(new_profiles) == len(profiles):
            return {"success": False, "error": "Veritabanı profili bulunamadı."}
        _save_profiles_unlocked(new_profiles)
    return {"success": True, "profiles": get_public_profiles()}


def upsert_script(db_id: str, data: dict):
    name = str(data.get("name", "")).strip()
    sql = str(data.get("sql", "")).strip()
    if not name or not sql:
        return {"success": False, "error": "Script adı ve SQL sorgusu boş olamaz."}

    sc_id = str(data.get("id", "")).strip()
    desc = str(data.get("desc", "")).strip()
    has_ph = any(ph in sql for ph in ("{MSISDN}", "{RAW_MSISDN}", "{PARAM}", "{TCKN}", "{IMSI}"))
    needs_param = bool(data.get("needs_param", False)) or has_ph
    param_placeholder = str(data.get("param_placeholder", "")).strip() or "Parametre / MSISDN / TCKN giriniz..."
    is_write = bool(data.get("is_write", False)) or bool(re.match(r"^\s*(INSERT|UPDATE|DELETE|MERGE|ALTER|DROP|TRUNCATE)\b", sql, re.I))

    with _PROFILES_LOCK:
        _pf = _profiles_file_path()
        profiles = json.load(open(_pf, "r", encoding="utf-8")) if os.path.exists(_pf) else copy.deepcopy(DEFAULT_DB_PROFILES)
        target = next((x for x in profiles if x.get("id") == db_id), None)
        if not target:
            return {"success": False, "error": "Veritabanı profili bulunamadı."}

        scripts = target.setdefault("scripts", [])
        existing = next((s for s in scripts if s.get("id") == sc_id), None) if sc_id else None
        if existing:
            existing.update({
                "name": name,
                "desc": desc,
                "sql": sql,
                "needs_param": needs_param,
                "param_placeholder": param_placeholder,
                "is_write": is_write,
            })
            saved_id = existing["id"]
        else:
            slug = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or "sql"
            saved_id = f"{slug}_{uuid.uuid4().hex[:5]}"
            scripts.append({
                "id": saved_id,
                "name": name,
                "desc": desc,
                "sql": sql,
                "needs_param": needs_param,
                "param_placeholder": param_placeholder,
                "is_write": is_write,
            })
        _save_profiles_unlocked(profiles)
    return {"success": True, "script_id": saved_id, "profiles": get_public_profiles()}


def delete_script(db_id: str, script_id: str):
    with _PROFILES_LOCK:
        _pf = _profiles_file_path()
        profiles = json.load(open(_pf, "r", encoding="utf-8")) if os.path.exists(_pf) else copy.deepcopy(DEFAULT_DB_PROFILES)
        target = next((x for x in profiles if x.get("id") == db_id), None)
        if not target:
            return {"success": False, "error": "Veritabanı profili bulunamadı."}
        old_len = len(target.get("scripts", []))
        target["scripts"] = [s for s in target.get("scripts", []) if s.get("id") != script_id]
        if len(target["scripts"]) == old_len:
            return {"success": False, "error": "Script bulunamadı."}
        _save_profiles_unlocked(profiles)
    return {"success": True, "profiles": get_public_profiles()}


# ============================================================================
# VERİTABANI BAĞLANTI & SORGU ÇALIŞTIRMA MOTORU
# ============================================================================

def _ensure_oracle_thick():
    global _THICK_INITIALIZED
    if _THICK_INITIALIZED:
        return
    with _THICK_INIT_LOCK:
        if _THICK_INITIALIZED:
            return
        try:
            import oracledb
            client_dir = os.path.join(config.DRIVERS_DIR, "instantclient_19_25")
            if not os.path.isdir(client_dir):
                client_dir = os.path.join(config.ROOT_DIR, "instantclient_19_25")
            if os.path.isdir(client_dir):
                oracledb.init_oracle_client(lib_dir=client_dir)
                _THICK_INITIALIZED = True
        except Exception:
            _THICK_INITIALIZED = True


def _serialize_cell(val):
    if val is None:
        return None
    if isinstance(val, (datetime, date)):
        return val.isoformat(sep=" ")
    if isinstance(val, Decimal):
        return float(val) if val % 1 != 0 else int(val)
    if isinstance(val, (bytes, bytearray)):
        try:
            return val.decode("utf-8", errors="replace")
        except Exception:
            return str(val)
    # Oracle LOB
    if hasattr(val, "read") and callable(val.read):
        try:
            return str(val.read())
        except Exception:
            return str(val)
    return val


def _apply_sql_param(sql: str, param_value: str):
    p = (param_value or "").strip()
    # Basit tek tırnak kaçışı (parametre değerini bozmadan)
    p_safe = p.replace("'", "''")
    digits = re.sub(r"\D+", "", p)

    # 10 haneli MSISDN (5XXXXXXXXX)
    msisdn10 = digits
    if len(digits) == 12 and digits.startswith("90"):
        msisdn10 = digits[2:]
    elif len(digits) == 11 and digits.startswith("05"):
        msisdn10 = digits[1:]

    # 12 haneli RAW_MSISDN (905XXXXXXXXX)
    raw_msisdn = digits
    if len(digits) == 10 and digits.startswith("5"):
        raw_msisdn = "90" + digits
    elif len(digits) == 11 and digits.startswith("05"):
        raw_msisdn = "9" + digits

    res = sql
    res = res.replace("{MSISDN}", msisdn10 or p_safe)
    res = res.replace("{RAW_MSISDN}", raw_msisdn or p_safe)
    res = res.replace("{PARAM}", p_safe)
    res = res.replace("{TCKN}", digits or p_safe)
    res = res.replace("{IMSI}", digits or p_safe)
    return res


def _get_resolved_profile(db_id: str):
    profiles = load_profiles()
    p = next((copy.deepcopy(x) for x in profiles if x.get("id") == db_id), None)
    if not p:
        return None
    return _sync_from_local_config(p)


def _open_connection(profile: dict):
    db_type = (profile.get("db_type") or "oracle").lower()
    host = (profile.get("host") or "").strip()
    port = int(profile.get("port") or 0)
    database = (profile.get("database") or "").strip()
    user = (profile.get("user") or "").strip()
    password = profile.get("pass") or ""

    if not host:
        raise ValueError("Sunucu IP (Host) boş. Lütfen 'DB Ayarlarını Düzenle' kısmından IP girin.")
    if not user or not password:
        raise ValueError(f"{profile.get('name')} için Kullanıcı Adı ve Şifre gerekli. Lütfen 'DB Ayarlarını Düzenle'den girin.")

    if db_type == "oracle":
        import oracledb
        if profile.get("oracle_thick"):
            _ensure_oracle_thick()
        dsn = f"{host}:{port or 1521}/{database}" if database else f"{host}:{port or 1521}"
        try:
            conn = oracledb.connect(user=user, password=password, dsn=dsn)
        except Exception as e:
            # Eski Oracle şifre verifier (DPY-3015) hatası gelirse otomatik Thick Mode dene
            if "DPY-3015" in str(e) and not profile.get("oracle_thick"):
                _ensure_oracle_thick()
                conn = oracledb.connect(user=user, password=password, dsn=dsn)
            else:
                raise
        return conn, db_type

    if db_type == "mysql":
        import pymysql
        conn = pymysql.connect(
            host=host,
            port=port or 3306,
            user=user,
            password=password,
            database=database or None,
            connect_timeout=15,
            read_timeout=60,
            charset="utf8mb4",
            autocommit=False,
        )
        return conn, db_type

    if db_type == "mssql":
        import pymssql
        conn = pymssql.connect(
            server=host,
            port=port or 1433,
            user=user,
            password=password,
            database=database or None,
            login_timeout=15,
            timeout=60,
        )
        return conn, db_type

    raise ValueError(f"Desteklenmeyen DB türü: {db_type}")


def test_connection(db_id: str):
    profile = _get_resolved_profile(db_id)
    if not profile:
        return {"success": False, "error": "Veritabanı profili bulunamadı."}

    t0 = time.time()
    conn = None
    try:
        conn, db_type = _open_connection(profile)
        cur = conn.cursor()
        if db_type == "oracle":
            cur.execute("SELECT 1 FROM DUAL")
        else:
            cur.execute("SELECT 1")
        cur.fetchone()
        cur.close()
        elapsed_ms = int((time.time() - t0) * 1000)
        return {
            "success": True,
            "elapsed_ms": elapsed_ms,
            "message": f"Bağlantı başarılı ({profile['user']}@{profile['host']}:{profile['port']} — {elapsed_ms} ms)"
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        try:
            if conn:
                conn.close()
        except Exception:
            pass


def execute_query(db_id: str, sql: str = "", script_id: str = "", param_value: str = "", commit: bool = True):
    """Hazır bir script'i veya serbest SQL sorgusunu çalıştırıp yapılandırılmış sonuç döndürür."""
    profile = _get_resolved_profile(db_id)
    if not profile:
        return {"success": False, "error": "Veritabanı profili bulunamadı."}

    script_name = "Serbest SQL Sorgusu"
    raw_sql = (sql or "").strip()
    if script_id and not raw_sql:
        sc = next((s for s in profile.get("scripts", []) if s.get("id") == script_id), None)
        if not sc:
            return {"success": False, "error": "Seçilen script bulunamadı."}
        raw_sql = sc.get("sql", "").strip()
        script_name = sc.get("name", script_name)
        if sc.get("needs_param") and not (param_value or "").strip():
            return {"success": False, "error": "Bu sorgu için lütfen parametre (MSISDN / TCKN / ID) değerini girin."}

    if not raw_sql:
        return {"success": False, "error": "Çalıştırılacak SQL sorgusu boş olamaz."}

    final_sql = _apply_sql_param(raw_sql, param_value).strip()
    # Sondaki gereksiz ; karakterini temizle (Oracle PL/SQL BEGIN...END; hariç!)
    is_plsql = bool(re.match(r"^\s*(BEGIN|DECLARE)\b", final_sql, re.I))
    if not is_plsql and final_sql.endswith(";"):
        final_sql = final_sql[:-1].strip()

    t0 = time.time()
    conn = None
    try:
        conn, db_type = _open_connection(profile)
        cur = conn.cursor()

        dbms_lines = []
        if db_type == "oracle":
            try:
                cur.callproc("dbms_output.enable")
            except Exception:
                pass

        cur.execute(final_sql)

        columns = []
        rows = []
        truncated = False
        rowcount = cur.rowcount if cur.rowcount is not None else 0

        if cur.description:
            columns = [desc[0] for desc in cur.description]
            fetched = cur.fetchmany(MAX_ROWS_RETURN + 1)
            if len(fetched) > MAX_ROWS_RETURN:
                truncated = True
                fetched = fetched[:MAX_ROWS_RETURN]
            rows = [[_serialize_cell(c) for c in r] for r in fetched]
            rowcount = len(rows)
        else:
            if commit:
                conn.commit()

        if db_type == "oracle":
            try:
                import oracledb
                status_var = cur.var(oracledb.NUMBER)
                line_var = cur.var(oracledb.STRING)
                for _ in range(200):
                    cur.callproc("dbms_output.get_line", (line_var, status_var))
                    if status_var.getvalue() != 0:
                        break
                    val = line_var.getvalue()
                    if val is not None:
                        dbms_lines.append(str(val))
            except Exception:
                pass

        cur.close()
        elapsed_ms = int((time.time() - t0) * 1000)

        return {
            "success": True,
            "db_name": profile.get("name", ""),
            "db_type": db_type,
            "host": f"{profile.get('host')}:{profile.get('port')}/{profile.get('database', '')}",
            "script_name": script_name,
            "executed_sql": final_sql,
            "columns": columns,
            "rows": rows,
            "rowcount": rowcount,
            "truncated": truncated,
            "dbms_output": dbms_lines,
            "elapsed_ms": elapsed_ms,
            "executed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except Exception as e:
        try:
            if conn:
                conn.rollback()
        except Exception:
            pass
        return {
            "success": False,
            "error": str(e),
            "executed_sql": final_sql,
            "elapsed_ms": int((time.time() - t0) * 1000),
        }
    finally:
        try:
            if conn:
                conn.close()
        except Exception:
            pass


def format_alm_evidence(result: dict) -> str:
    """Sorgu sonucunu HP ALM kanıt (.txt) formatına dönüştürür."""
    lines = [
        "========================================================================",
        "  TELEKOM TEST OTOMASYONU - DB SORGU KANIT DOSYASI (ALM ATTACHMENT)",
        "========================================================================",
        f"  Veritabanı   : {result.get('db_name', '-')}",
        f"  Bağlantı     : {result.get('host', '-')} ({str(result.get('db_type', '')).upper()})",
        f"  Sorgu Adı    : {result.get('script_name', '-')}",
        f"  Tarih / Süre : {result.get('executed_at', '-')} ({result.get('elapsed_ms', 0)} ms)",
        "------------------------------------------------------------------------",
        "  SQL:",
        result.get("executed_sql", ""),
        "========================================================================",
        "",
    ]
    if result.get("dbms_output"):
        lines.append("--- DBMS_OUTPUT ---")
        lines.extend(result["dbms_output"])
        lines.append("")

    cols = result.get("columns") or []
    rows = result.get("rows") or []
    if cols:
        widths = [len(str(c)) for c in cols]
        for r in rows:
            for i, v in enumerate(r):
                widths[i] = min(60, max(widths[i], len(str(v if v is not None else "NULL"))))
        sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
        hdr = "| " + " | ".join(str(c).ljust(widths[i])[:widths[i]] for i, c in enumerate(cols)) + " |"
        lines.append(sep)
        lines.append(hdr)
        lines.append(sep)
        for r in rows:
            row_str = "| " + " | ".join(str(v if v is not None else "NULL").ljust(widths[i])[:widths[i]] for i, v in enumerate(r)) + " |"
            lines.append(row_str)
        lines.append(sep)
        lines.append(f"Toplam Satır: {len(rows)}" + (" (İlk 500 satır gösterildi)" if result.get("truncated") else ""))
    else:
        lines.append(f"Etkilenen Satır Sayısı: {result.get('rowcount', 0)}")
    return "\n".join(lines) + "\n"


# ============================================================================
# DBEAVER BAĞLANTI İÇE AKTARICI (data-sources.json + credentials-config.json)
# ============================================================================

_DBEAVER_LOCAL_KEY = bytes([
    0xBA, 0xBB, 0x4A, 0x9F, 0x77, 0x4A, 0xB8, 0x53,
    0xC9, 0x6C, 0x2D, 0x65, 0x3D, 0xFE, 0x54, 0x4A,
])
_DISCOVERED_DBEAVER_CREDS_LOCK = threading.Lock()
_DISCOVERED_DBEAVER_CREDS = {}


def decrypt_dbeaver_credentials_file(cred_path: str) -> dict:
    """
    DBeaver credentials-config.json dosyasını AES-128-CBC ile deşifre eder.
    Dönüş: { connection_id: {"user": str, "password": str}, ... }
    """
    if not cred_path or not os.path.isfile(cred_path):
        return {}
    raw = open(cred_path, "rb").read()
    if len(raw) < 32 or (len(raw) - 16) % 16 != 0:
        return {}

    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    iv = raw[:16]
    ciphertext = raw[16:]
    decryptor = Cipher(algorithms.AES(_DBEAVER_LOCAL_KEY), modes.CBC(iv)).decryptor()
    padded = decryptor.update(ciphertext) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    plaintext = unpadder.update(padded) + unpadder.finalize()
    data = json.loads(plaintext.decode("utf-8"))
    if not isinstance(data, dict):
        return {}

    creds = {}
    for cid, entry in data.items():
        if not isinstance(entry, dict):
            continue
        conn_sec = entry.get("#connection")
        if isinstance(conn_sec, dict):
            creds[str(cid)] = {
                "user": str(conn_sec.get("user") or "").strip(),
                "password": str(conn_sec.get("password") or ""),
            }
    return creds

def _map_dbeaver_type(provider: str, driver: str, url: str = "") -> str:
    txt = f"{provider} {driver} {url}".lower()
    if "oracle" in txt:
        return "oracle"
    if "mysql" in txt or "maria" in txt:
        return "mysql"
    if "mssql" in txt or "sqlserver" in txt or "microsoft" in txt:
        return "mssql"
    return ""


def _parse_url_fallback(url: str, db_type: str):
    """Host/port/database alanları boşsa JDBC URL'sinden (örn. jdbc:oracle:thin:@host:1521/sid) çıkarır."""
    host, port, db = "", 0, ""
    if not url:
        return host, port, db
    # jdbc:oracle:thin:@//host:1521/service veya @host:1521:sid
    m = re.search(r"@(?://)?([A-Za-z0-9._-]+):(\d+)[/:]([A-Za-z0-9._$-]+)", url)
    if m:
        return m.group(1), int(m.group(2)), m.group(3)
    # jdbc:mysql://host:3306/db
    m2 = re.search(r"://([A-Za-z0-9._-]+)(?::(\d+))?(?:/([A-Za-z0-9._$-]+))?", url)
    if m2:
        host = m2.group(1)
        port = int(m2.group(2)) if m2.group(2) else (3306 if db_type == "mysql" else 1433)
        db = m2.group(3) or ""
        if db_type == "mssql":
            dm = re.search(r"databaseName=([^;]+)", url, re.I)
            if dm:
                db = dm.group(1)
    return host, port, db


def parse_dbeaver_data_sources(raw_json: dict, workspace_name: str = "DBeaver") -> list:
    """DBeaver data-sources.json içeriğinden desteklenen (Oracle/MySQL/MSSQL) bağlantıları çıkarır."""
    conns = raw_json.get("connections") if isinstance(raw_json, dict) else None
    if not isinstance(conns, dict):
        return []

    existing = load_profiles()
    existing_keys = {
        (str(p.get("host", "")).strip().lower(), int(p.get("port", 0) or 0), str(p.get("database", "")).strip().lower())
        for p in existing
    }

    default_ports = {"oracle": 1521, "mysql": 3306, "mssql": 1433}
    out = []
    for cid, c in conns.items():
        if not isinstance(c, dict):
            continue
        provider = str(c.get("provider") or "")
        driver = str(c.get("driver") or "")
        cfg = c.get("configuration") or {}
        url = str(cfg.get("url") or "")
        db_type = _map_dbeaver_type(provider, driver, url)
        if not db_type:
            continue

        host = str(cfg.get("host") or "").strip()
        port_raw = cfg.get("port")
        port = int(port_raw) if str(port_raw or "").isdigit() else 0
        database = str(cfg.get("database") or "").strip()

        if not host:
            u_host, u_port, u_db = _parse_url_fallback(url, db_type)
            host = host or u_host
            port = port or u_port
            database = database or u_db

        port = port or default_ports[db_type]
        name = str(c.get("name") or f"{host}:{port}/{database}").strip()
        folder = str(c.get("folder") or "").strip()
        already = (host.lower(), port, database.lower()) in existing_keys if host else False

        out.append({
            "dbeaver_id": str(cid),
            "name": name,
            "db_type": db_type,
            "host": host,
            "port": port,
            "database": database,
            "folder": folder,
            "workspace": workspace_name,
            "already_exists": already,
        })
    return out


def discover_dbeaver_connections() -> dict:
    """Windows'ta %APPDATA%\\DBeaverData altındaki tüm data-sources.json ve credentials-config.json dosyalarını tarar."""
    search_roots = [
        os.path.expandvars(r"%APPDATA%\DBeaverData"),
        os.path.expandvars(r"%LOCALAPPDATA%\DBeaver"),
    ]
    found_files = []
    all_items = []
    seen_sig = set()
    creds_cache = {}

    for root in search_roots:
        if not root or not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            if "data-sources.json" in filenames:
                fpath = os.path.join(dirpath, "data-sources.json")
                found_files.append(fpath)
                # Proje adını klasör yolundan çıkar (örn. workspace6\General DB\.dbeaver -> General DB)
                parts = os.path.normpath(dirpath).split(os.sep)
                ws_name = parts[-2] if len(parts) >= 2 and parts[-1] == ".dbeaver" else parts[-1]

                ws_creds = {}
                if "credentials-config.json" in filenames:
                    cred_path = os.path.join(dirpath, "credentials-config.json")
                    try:
                        ws_creds = decrypt_dbeaver_credentials_file(cred_path)
                    except Exception as ce:
                        print(f"[DBEAVER CRED UYARI] {cred_path}: {ce}")

                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    for item in parse_dbeaver_data_sources(raw, workspace_name=ws_name):
                        cid = item.get("dbeaver_id", "")
                        cred = ws_creds.get(cid, {})
                        c_user = cred.get("user", "")
                        c_pass = cred.get("password", "")
                        item["user"] = c_user
                        item["has_password"] = bool(c_pass)
                        if c_user or c_pass:
                            creds_cache[(ws_name.lower(), cid)] = {"user": c_user, "password": c_pass}

                        sig = (item["name"].lower(), item["host"].lower(), item["port"], item["database"].lower())
                        if sig not in seen_sig:
                            seen_sig.add(sig)
                            all_items.append(item)
                except Exception as e:
                    print(f"[DBEAVER PARSE UYARI] {fpath}: {e}")

    with _DISCOVERED_DBEAVER_CREDS_LOCK:
        _DISCOVERED_DBEAVER_CREDS.clear()
        _DISCOVERED_DBEAVER_CREDS.update(creds_cache)

    all_items.sort(key=lambda x: (x["already_exists"], x["workspace"].lower(), x["name"].lower()))
    return {
        "success": True,
        "files_found": len(found_files),
        "connections": all_items,
    }


def parse_dbeaver_dbp_bytes(raw_bytes: bytes, filename: str = "export.dbp") -> dict:
    """
    DBeaver .dbp (ZIP) dışa aktarım paketinden tüm data-sources.json ve
    credentials-config.json dosyalarını okur, kayıtlı kullanıcı adı/şifreleri
    otomatik deşifre ederek içe aktarmaya hazır liste döndürür.
    """
    import tempfile
    import zipfile

    if not raw_bytes:
        return {"success": False, "error": "Yüklenen .dbp dosyası boş."}

    try:
        zf = zipfile.ZipFile(io.BytesIO(raw_bytes))
    except Exception as e:
        return {"success": False, "error": f"Geçersiz .dbp / ZIP dosyası: {e}"}

    all_items = []
    seen_sig = set()
    creds_cache = {}
    found_files = 0

    with zf:
        names = zf.namelist()
        ds_entries = [n for n in names if n.endswith("/data-sources.json") or n == "data-sources.json"]
        if not ds_entries:
            return {"success": False, "error": ".dbp paketi içinde data-sources.json bulunamadı."}

        for ds_name in ds_entries:
            found_files += 1
            dir_prefix = ds_name.rsplit("/", 1)[0] if "/" in ds_name else ""
            parts = [p for p in dir_prefix.split("/") if p]
            ws_name = parts[-2] if len(parts) >= 2 and parts[-1] == ".dbeaver" else (parts[-1] if parts else filename)

            # Aynı .dbeaver klasöründe credentials-config.json varsa deşifre et
            ws_creds = {}
            cred_entry = f"{dir_prefix}/credentials-config.json" if dir_prefix else "credentials-config.json"
            if cred_entry in names:
                tmp_path = None
                try:
                    fd, tmp_path = tempfile.mkstemp(prefix=".dbp_cred_", suffix=".json")
                    os.chmod(tmp_path, 0o600)
                    with os.fdopen(fd, "wb") as tf:
                        tf.write(zf.read(cred_entry))
                    ws_creds = decrypt_dbeaver_credentials_file(tmp_path)
                except Exception as ce:
                    print(f"[DBEAVER DBP CRED UYARI] {cred_entry}: {ce}")
                finally:
                    if tmp_path and os.path.exists(tmp_path):
                        try:
                            os.remove(tmp_path)
                        except Exception:
                            pass

            try:
                raw_json = json.loads(zf.read(ds_name).decode("utf-8"))
                for item in parse_dbeaver_data_sources(raw_json, workspace_name=ws_name):
                    cid = item.get("dbeaver_id", "")
                    cred = ws_creds.get(cid, {})
                    c_user = cred.get("user", "")
                    c_pass = cred.get("password", "")
                    item["user"] = c_user
                    item["has_password"] = bool(c_pass)
                    if c_user or c_pass:
                        creds_cache[(ws_name.lower(), cid)] = {"user": c_user, "password": c_pass}

                    sig = (item["name"].lower(), item["host"].lower(), item["port"], item["database"].lower())
                    if sig not in seen_sig:
                        seen_sig.add(sig)
                        all_items.append(item)
            except Exception as e:
                print(f"[DBEAVER DBP PARSE UYARI] {ds_name}: {e}")

    with _DISCOVERED_DBEAVER_CREDS_LOCK:
        _DISCOVERED_DBEAVER_CREDS.update(creds_cache)

    all_items.sort(key=lambda x: (x["already_exists"], x["workspace"].lower(), x["name"].lower()))
    return {
        "success": True,
        "files_found": found_files,
        "connections": all_items,
    }


def import_dbeaver_connections(items: list) -> dict:
    """Seçilen DBeaver bağlantılarını DB Sorgu Merkezi'ne ekler (kayıtlı kullanıcı adı ve şifreleri deşifre ederek aktarır)."""
    if not isinstance(items, list) or not items:
        return {"success": False, "error": "İçe aktarılacak bağlantı seçilmedi."}

    added = 0
    default_sql_map = {
        "oracle": ("Tabloları Listele", "SELECT table_name FROM user_tables ORDER BY table_name"),
        "mysql": ("Tabloları Listele", "SHOW TABLES"),
        "mssql": ("Tabloları Listele (İlk 50)", "SELECT TOP 50 TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES ORDER BY TABLE_NAME"),
    }

    with _DISCOVERED_DBEAVER_CREDS_LOCK:
        creds_snapshot = dict(_DISCOVERED_DBEAVER_CREDS)

    with _PROFILES_LOCK:
        _pf = _profiles_file_path()
        profiles = json.load(open(_pf, "r", encoding="utf-8")) if os.path.exists(_pf) else copy.deepcopy(DEFAULT_DB_PROFILES)
        for it in items:
            name = str(it.get("name") or "").strip()
            host = str(it.get("host") or "").strip()
            db_type = str(it.get("db_type") or "oracle").lower()
            if db_type not in ("oracle", "mysql", "mssql") or not name:
                continue
            default_ports = {"oracle": 1521, "mysql": 3306, "mssql": 1433}
            port = int(it.get("port") or default_ports[db_type])
            database = str(it.get("database") or "").strip()
            ws = str(it.get("workspace") or "DBeaver").strip()
            cid = str(it.get("dbeaver_id") or "").strip()

            cached_cred = creds_snapshot.get((ws.lower(), cid), {})
            resolved_user = str(it.get("user") or cached_cred.get("user") or "").strip()
            resolved_pass = str(it.get("password") or cached_cred.get("password") or "")

            slug = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or "db"
            new_id = f"dbeaver_{slug}_{uuid.uuid4().hex[:5]}"
            sc_name, sc_sql = default_sql_map[db_type]
            if resolved_user and resolved_pass:
                desc = f"DBeaver ({ws}) üzerinden kullanıcı adı ve şifresiyle birlikte içe aktarıldı."
            else:
                desc = f"DBeaver ({ws}) üzerinden içe aktarıldı. Kullanıcı adı ve şifrenizi DB Ayarları'ndan girin."
            profiles.append({
                "id": new_id,
                "name": name,
                "db_type": db_type,
                "oracle_thick": False,
                "config_key": "",
                "badge": f"{host}:{port}/{database}" if host and database else (f"{host}:{port}" if host else db_type.upper()),
                "icon": "fa-database",
                "description": desc,
                "host": host,
                "port": port,
                "database": database,
                "user": resolved_user,
                "pass": resolved_pass,
                "scripts": [
                    {
                        "id": f"tbl_{uuid.uuid4().hex[:6]}",
                        "name": sc_name,
                        "desc": "Veritabanındaki tabloları listeler.",
                        "sql": sc_sql,
                        "needs_param": False,
                        "is_write": False,
                    }
                ],
            })
            added += 1
        _save_profiles_unlocked(profiles)

    return {
        "success": True,
        "added": added,
        "profiles": get_public_profiles(),
    }
