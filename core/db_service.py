# -*- coding: utf-8 -*-
"""
Merkezi Oracle Veritabanı Servisi (MERNS, CMPDB, BSCS).
- get_Merns(): MERNS DB'den rastgele test müşterisi (TCKN, Doğum Tarihi, Ad, Soyad) üretir (Thin Mode).
- get_OTP(): CMPDB'den son SMS OTP kodunu çeker.
- get_imsi_by_msisdn(msisdn): BSCS DB'den MSISDN'e ait IMSI bilgisini sorgular (Thick Mode).
"""

import json
import os
import re
import sys
import oracledb

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)
from core import config

CLIENT_DIR = os.path.join(config.DRIVERS_DIR, "instantclient_19_25")
if not os.path.isdir(CLIENT_DIR):
    CLIENT_DIR = os.path.join(config.ROOT_DIR, "instantclient_19_25")


def _ensure_thick_mode():
    """BSCS DB bağlantısı için gerektiğinde Oracle Instant Client (Thick mode) başlatır."""
    try:
        oracledb.init_oracle_client(lib_dir=CLIENT_DIR)
    except Exception:
        pass


def _resolve_db_connection(db_id: str, default_dsn: str):
    """
    Öncelikli olarak DB Sorgu Merkezi'ndeki (config/db_profiles.json) bağlantı bilgilerini okur.
    Orada kullanıcı/şifre boşsa Ayarlar'daki (local_config.json) bilgilere düşer.
    """
    username = ""
    password = ""
    dsn = default_dsn

    candidate_paths = []
    if getattr(config, "SERVER_MODE", False):
        try:
            from flask import has_request_context, session
            if has_request_context():
                sicil = re.sub(r"[^A-Za-z0-9_.-]", "", str((session.get("user") or {}).get("user") or "").strip())
                if sicil:
                    candidate_paths.append(os.path.join(config.CONFIG_DIR, "user_profiles", sicil, "db_profiles.json"))
        except Exception:
            pass
    candidate_paths.append(os.path.join(config.CONFIG_DIR, "db_profiles.json"))

    # default_dsn'den (ör. 10.132.3.46:1535/BSPR) hedef host, port ve veritabanı adını çıkar
    def_host, def_port, def_db = "", 0, ""
    m_dsn = re.match(r"^\s*([^:/]+)(?::(\d+))?(?:/(.+))?\s*$", str(default_dsn or ""))
    if m_dsn:
        def_host = (m_dsn.group(1) or "").strip().lower()
        def_port = int(m_dsn.group(2) or 0)
        def_db = (m_dsn.group(3) or "").strip().lower()

    def _find_matching_profile(profiles_list):
        if not isinstance(profiles_list, list):
            return None
        # 1. Öncelik: id veya config_key birebir eşleşmesi (şifreli olan tercih edilir)
        by_id = [p for p in profiles_list if p.get("id") == db_id or p.get("config_key") == db_id]
        for p in by_id:
            if str(p.get("user") or "").strip() and str(p.get("pass") or ""):
                return p
        # 2. Öncelik: Host + Port + Database birebir eşleşmesi (DBeaver .dbp importları için)
        if def_host:
            for p in profiles_list:
                ph = str(p.get("host") or "").strip().lower()
                pp = int(p.get("port") or 0)
                pd = str(p.get("database") or "").strip().lower()
                if ph == def_host and (not def_port or pp == def_port) and (not def_db or pd == def_db):
                    if str(p.get("user") or "").strip() and str(p.get("pass") or ""):
                        return p
            # 3. Öncelik: Host + Database eşleşmesi (port farklıysa) veya aynı Host (BSCS gibi tekil IP)
            for p in profiles_list:
                ph = str(p.get("host") or "").strip().lower()
                pd = str(p.get("database") or "").strip().lower()
                if ph == def_host and (not def_db or pd == def_db or db_id == "bscs"):
                    if str(p.get("user") or "").strip() and str(p.get("pass") or ""):
                        return p
        return by_id[0] if by_id else None

    for profiles_path in candidate_paths:
        if not os.path.exists(profiles_path):
            continue
        try:
            with open(profiles_path, "r", encoding="utf-8") as f:
                profiles = json.load(f)
            prof = _find_matching_profile(profiles)
            if prof:
                host = str(prof.get("host") or "").strip()
                port = int(prof.get("port") or 1521)
                database = str(prof.get("database") or "").strip()
                if host:
                    dsn = f"{host}:{port}/{database}" if database else f"{host}:{port}"
                username = str(prof.get("user") or "").strip()
                password = str(prof.get("pass") or "")
                if username and password:
                    break
        except Exception as e:
            print(f"[DB_SERVICE] {profiles_path} okuma hatası ({db_id}): {e}")

    if not username or not password:
        creds = config.get_db_credentials(db_id)
        if not username:
            username = creds.get("username", "")
        if not password:
            password = creds.get("password", "")

    return username, password, dsn


def get_Merns():
    """MERNS veritabanından rastgele TCKN ve doğum tarihi çeker (DB Sorgu Merkezi'nden okur)."""
    username, password, dsn_string = _resolve_db_connection(
        'merns', config.MERNS_DB.get('dsn', "10.248.71.115:1521/MERNIST")
    )
    data = {}

    if not username or not password:
        print("MERNS veritabanı kullanıcı adı veya şifresi eksik (DB Sorgu Merkezi'nden girin).")
        return data
    try:
        with oracledb.connect(user=username, password=password, dsn=dsn_string) as connection:
            with connection.cursor() as cursor:
                cursor.callproc("dbms_output.enable")
                cursor.execute("BEGIN MERNS.CREATE_RANDOM_DATA_TCKK('T'); END;")

                status = cursor.var(oracledb.NUMBER)
                line = cursor.var(oracledb.STRING)

                print("--- Query Results ---")
                while True:
                    cursor.callproc("dbms_output.get_line", (line, status))
                    if status.getvalue() != 0:
                        break
                    val = line.getvalue()
                    if val and ":" in val:
                        key, value = val.split(":", 1)
                        data[key.strip()] = value.strip()
    except oracledb.DatabaseError as e:
        error, = e.args
        print(f"Oracle Database Error (MERNS): {error.message}")
    return data


def get_Merns_batch(count=1):
    """Tek Oracle bağlantısıyla MernsDB'den 'count' adet benzersiz (TCKN, DOĞUM TARİHİ) üretir."""
    username, password, dsn_string = _resolve_db_connection(
        'merns', config.MERNS_DB.get('dsn', "10.248.71.115:1521/MERNIST")
    )
    results = []
    if not username or not password:
        print("MERNS veritabanı kullanıcı adı veya şifresi eksik (DB Sorgu Merkezi'nden girin).")
        return results

    seen_tckns = set()
    max_attempts = max(count * 4, 6)
    try:
        with oracledb.connect(user=username, password=password, dsn=dsn_string) as connection:
            with connection.cursor() as cursor:
                cursor.callproc("dbms_output.enable", [100000])
                status = cursor.var(oracledb.NUMBER)
                line = cursor.var(oracledb.STRING)
                for _ in range(max_attempts):
                    if len(results) >= count:
                        break
                    try:
                        cursor.execute("BEGIN MERNS.CREATE_RANDOM_DATA_TCKK('T'); END;")
                        row_data = {}
                        while True:
                            cursor.callproc("dbms_output.get_line", (line, status))
                            if status.getvalue() != 0:
                                break
                            val = line.getvalue()
                            if val and ":" in val:
                                key, value = val.split(":", 1)
                                row_data[key.strip()] = value.strip()
                        tckn = str(row_data.get("TCKN") or "").strip()
                        if tckn and tckn not in seen_tckns:
                            seen_tckns.add(tckn)
                            results.append(row_data)
                    except oracledb.DatabaseError as inner_err:
                        err_obj, = inner_err.args
                        print(f"Oracle MERNS tekil deneme uyarısı: {err_obj.message}")
                        continue
    except oracledb.DatabaseError as e:
        error, = e.args
        print(f"Oracle Database Error (MERNS batch): {error.message}")
    return results


def get_OTP():
    """CMPDB veritabanından son doğrulama SMS içerisindeki OTP kodunu döndürür (DB Sorgu Merkezi'nden okur)."""
    username, password, dsn_string = _resolve_db_connection(
        'cmpdb', config.CMPDB_DB.get('dsn', "10.248.71.115:1521/CMPDBT")
    )

    if not username or not password:
        print("CMPDB kullanıcı adı veya şifresi eksik (DB Sorgu Merkezi'nden girin).")
        return ""
    try:
        with oracledb.connect(user=username, password=password, dsn=dsn_string) as connection:
            with connection.cursor() as cursor:
                cursor.callproc("dbms_output.enable")
                sql_select = (
                    "select CONTENT from CMP_MOBILE.sms_outgoing "
                    "where target_addres = '905333333333' "
                    "order by create_date DESC FETCH FIRST 1 ROWS ONLY"
                )
                cursor.execute(sql_select)
                row = cursor.fetchone()
                if row and row[0]:
                    match = re.search(r'\d+', str(row[0]))
                    return match.group(0) if match else ""
    except oracledb.DatabaseError as e:
        error, = e.args
        print(f"Oracle Database Error (CMPDB): {error.message}")
    return ""


def get_imsi_by_msisdn(msisdn):
    """BSCS veritabanından verilen MSISDN'e karşılık gelen IMSI numarasını döndürür (DB Sorgu Merkezi'nden okur)."""
    _ensure_thick_mode()
    username, password, dsn_string = _resolve_db_connection(
        'bscs', config.BSCS_DB.get('dsn', "10.132.3.46:1535/BSPR")
    )

    if not username or not password:
        return {
            'success': False,
            'error': 'BSCS Veritabanı kullanıcı adı veya şifresi ayarlanmamış. Lütfen DB Sorgu Merkezi veya Ayarlar sayfasından girin.'
        }

    try:
        with oracledb.connect(user=username, password=password, dsn=dsn_string) as connection:
            with connection.cursor() as cursor:
                cursor.callproc("dbms_output.enable")
                sql_select = "select IMSI from eu_rim.iccid_inv where MSISDN = :msisdn"
                cursor.execute(sql_select, msisdn=str(msisdn).strip())
                row = cursor.fetchone()
                if row:
                    return {'success': True, 'imsi': str(row[0])}
                return {'success': False, 'error': 'IMSI bulunamadı'}
    except oracledb.DatabaseError as e:
        error, = e.args
        print(f"Oracle Database Error (BSCS): {error.message}")
        return {'success': False, 'error': error.message}


# eu_rim.iccid_inv NMU_CODE -> Pos/Pre eşleştirmesi (BSCS stok kodları)
BSCS_PREPAID_NMU_CODES = {'101080', '104656', '109345', '112036'}
BSCS_POSTPAID_NMU_CODES = {
    '101083', '104659', '112373', '112856', '117414',
    '117415', '122102', '123837', '125067'
}


def get_line_info_from_bscs(msisdn=None, iccid=None):
    """BSCS (eu_rim.iccid_inv) tablosundan MSISDN veya ICCID ile MSISDN/IMSI/ICCID/Pos-Pre bilgilerini çeker."""
    _ensure_thick_mode()
    username, password, dsn_string = _resolve_db_connection(
        'bscs', config.BSCS_DB.get('dsn', "10.132.3.46:1535/BSPR")
    )

    if not username or not password:
        return {
            'success': False,
            'error': 'BSCS Veritabanı kullanıcı adı veya şifresi ayarlanmamış. Lütfen DB Sorgu Merkezi\'nden girin.'
        }

    try:
        with oracledb.connect(user=username, password=password, dsn=dsn_string) as connection:
            with connection.cursor() as cursor:
                row = None
                if msisdn:
                    clean = re.sub(r'\D', '', str(msisdn))
                    candidates = []
                    if len(clean) == 12 and clean.startswith('90'):
                        candidates.extend([clean[2:], clean])
                    elif len(clean) == 11 and clean.startswith('0'):
                        candidates.extend([clean[1:], '90' + clean[1:], clean])
                    elif len(clean) == 10:
                        candidates.extend([clean, '90' + clean])
                    else:
                        candidates.append(clean)

                    for cand in candidates:
                        cursor.execute(
                            "SELECT MSISDN, IMSI, ICCID, NMU_CODE FROM eu_rim.iccid_inv WHERE MSISDN = :val",
                            val=cand
                        )
                        row = cursor.fetchone()
                        if row:
                            break
                elif iccid:
                    cursor.execute(
                        "SELECT MSISDN, IMSI, ICCID, NMU_CODE FROM eu_rim.iccid_inv WHERE ICCID = :val",
                        val=str(iccid).strip()
                    )
                    row = cursor.fetchone()

                if row and row[2]:
                    nmu = str(row[3] or '').strip()
                    if nmu in BSCS_PREPAID_NMU_CODES:
                        pos_pre = 'Pre'
                    elif nmu in BSCS_POSTPAID_NMU_CODES:
                        pos_pre = 'Pos'
                    else:
                        pos_pre = ''
                    return {
                        'success': True,
                        'msisdn': str(row[0] or '').strip(),
                        'imsi': str(row[1] or '').strip(),
                        'iccid': str(row[2] or '').strip(),
                        'nmu_code': nmu,
                        'pos_pre': pos_pre,
                    }
                return {'success': False, 'error': 'BSCS (eu_rim.iccid_inv) tablosunda kayıt bulunamadı.'}
    except oracledb.DatabaseError as e:
        error, = e.args
        print(f"Oracle Database Error (BSCS): {error.message}")
        return {'success': False, 'error': error.message}
