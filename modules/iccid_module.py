# -*- coding: utf-8 -*-
"""
ICCID modülü.
- load_cached_lines(): iccid_cache.json dosyasından kalıcı hat ve kontrol sonuçlarını yükler.
- fetch_iccids(): TestPortal'daki seçili kullanıcıların hatlarını çeker ve iccid_cache.json'a kaydeder.
- check_iccid_status(msisdn): MusteriBilgisi.aspx sayfasında MSISDN sorgular ve sonucu iccid_cache.json'a yazar.
"""

import sys
import os
import json
import threading
import time
from datetime import datetime, timedelta

# Proje kök dizinini path'e ekle
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from core import config

TIMEOUT = 60000
MUSTERI_BILGISI_URL = f"{config.TESTPORTAL['url']}/Otomasyon/Ortak/MusteriBilgisi.aspx"
DATA_DIR = config.DATA_DIR
CACHE_FILE = os.path.join(DATA_DIR, "iccid_cache.json")
CLEANING_QUEUE_FILE = os.path.join(DATA_DIR, "cleaning_queue.json")
for _legacy_name, _new_path in [("iccid_cache.json", CACHE_FILE), ("cleaning_queue.json", CLEANING_QUEUE_FILE)]:
    _legacy_path = os.path.join(ROOT, _legacy_name)
    if not os.path.exists(_new_path) and os.path.exists(_legacy_path):
        try:
            os.replace(_legacy_path, _new_path)
        except Exception:
            pass
_cache_lock = threading.Lock()
_queue_lock = threading.Lock()
_monitor_thread = None

# Alan içinde bu metinlerden biri varsa veya hata/boş ise "bilgi yok (temiz)" kabul edilir
BOS_DEGERLER = {
    '', '-', 'yok', 'kayıt yok', 'kayit yok', 'kayıt bulunamadı',
    'bulunamadı', 'veri yok', 'no data', 'null', 'none'
}


CACHE_BACKUP_FILE = CACHE_FILE + ".bak"


def _read_cache_unlocked():
    """iccid_cache.json dosyasını güvenli okur; bozulmuşsa .bak yedeğinden kurtarır ve ana dosyayı onarır."""
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and len(data) > 0:
                return data
        except Exception as e:
            print(f"[ICCID CACHE OKUMA HATASI (iccid_cache.json)] {e}")
    if os.path.exists(CACHE_BACKUP_FILE):
        try:
            with open(CACHE_BACKUP_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and len(data) > 0:
                # Bozuk ana dosyayı otomatik onar
                try:
                    tmp_path = f"{CACHE_FILE}.heal.{os.getpid()}.{threading.get_ident()}"
                    with open(tmp_path, "w", encoding="utf-8") as hf:
                        json.dump(data, hf, ensure_ascii=False, indent=2)
                    os.replace(tmp_path, CACHE_FILE)
                    print(f"[ICCID CACHE ONARILDI] {len(data)} hat .bak yedeğinden kurtarıldı.")
                except Exception:
                    pass
                return data
        except Exception as e:
            print(f"[ICCID CACHE OKUMA HATASI (iccid_cache.json.bak)] {e}")
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return [dict(item) for item in getattr(config, 'TEST_LINES', [])]


def load_cached_lines():
    """iccid_cache.json dosyasından kayıtlı hatları ve kontrol durumlarını yükler."""
    with _cache_lock:
        if not os.path.exists(CACHE_FILE) and not os.path.exists(CACHE_BACKUP_FILE):
            initial = [dict(item) for item in getattr(config, 'TEST_LINES', [])]
            _save_cached_lines_unlocked(initial)
            return initial
        return _read_cache_unlocked()


def _save_cached_lines_unlocked(lines):
    """Atomic write (temp + os.replace) + otomatik .bak yedeği ile cache bozulmasını engeller."""
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    tmp_path = f"{CACHE_FILE}.tmp.{os.getpid()}.{threading.get_ident()}"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(lines, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, CACHE_FILE)
    if isinstance(lines, list) and len(lines) > 0:
        try:
            bak_tmp = f"{CACHE_BACKUP_FILE}.tmp.{os.getpid()}.{threading.get_ident()}"
            with open(bak_tmp, "w", encoding="utf-8") as bf:
                json.dump(lines, bf, ensure_ascii=False, indent=2)
            os.replace(bak_tmp, CACHE_BACKUP_FILE)
        except Exception:
            pass
        try:
            from modules import shared_excel_mirror
            shared_excel_mirror.sync_physical_lines_async(lines)
        except Exception:
            pass


def save_cached_lines(lines):
    """Hat listesini thread-safe olarak iccid_cache.json dosyasına kaydeder."""
    with _cache_lock:
        _save_cached_lines_unlocked(lines)


def update_line_status_in_cache(msisdn, status, details):
    """Kontrol edilen bir MSISDN'in Temiz/Kirli sonucunu iccid_cache.json içinde kalıcı olarak günceller."""
    msisdn_str = str(msisdn).strip()
    with _cache_lock:
        lines = _read_cache_unlocked()

        updated = False
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for item in lines:
            if str(item.get('msisdn', '')).strip() == msisdn_str:
                item['status'] = status
                item['details'] = details
                item['checked_at'] = now_str
                if status in ('clean', 'dirty'):
                    item.pop('next_check_at', None)
                    item.pop('cleaned_at', None)
                updated = True

        if updated:
            _save_cached_lines_unlocked(lines)


def mark_iccid_dirty_in_cache(iccid):
    """Opera aktivasyonu tamamlanan veya kullanımda olduğu tespit edilen ICCID'yi iccid_cache.json içinde 'dirty' olarak işaretler."""
    iccid_str = str(iccid).strip()
    if not iccid_str:
        return
    with _cache_lock:
        try:
            lines = _read_cache_unlocked()
            updated = False
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for item in lines:
                if str(item.get('iccid', '')).strip() == iccid_str:
                    item['status'] = 'dirty'
                    details = item.get('details') if isinstance(item.get('details'), dict) else {}
                    details['OPERA'] = True
                    item['details'] = details
                    item['checked_at'] = now_str
                    updated = True
            if updated:
                _save_cached_lines_unlocked(lines)
        except Exception as e:
            print(f"[ICCID DIRTY İŞARETLEME HATASI] {e}")


def remove_owner_lines_from_cache(owner_name):
    """Silinen bir kullanıcının hatlarını önbellekten temizler."""
    if not owner_name:
        return
    with _cache_lock:
        if not os.path.exists(CACHE_FILE):
            return
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                lines = json.load(f)
            lines = [item for item in lines if item.get('owner') != owner_name]
            _save_cached_lines_unlocked(lines)
        except Exception:
            pass


def _login(page):
    """TestPortal girişi (ICCID.py ve Test.py ile aynı seçiciler)."""
    page.goto(f"{config.TESTPORTAL['url']}/Login.aspx", wait_until="domcontentloaded", timeout=TIMEOUT)
    page.get_by_role("textbox", name="Domain ID").click()
    page.get_by_role("textbox", name="Domain ID").fill(config.TESTPORTAL['user'])
    page.get_by_role("textbox", name="******").fill(config.TESTPORTAL['password'])
    page.get_by_role("textbox", name="******").press("Enter", no_wait_after=True)
    page.locator("[id=bilgilendirme]").wait_for(state="visible", timeout=15000)


def _has_real_data(text):
    """Dönen metin boş değilse ve anlamlı müşteri/hat verisi içeriyorsa True döner."""
    if not text:
        return False
    cleaned = text.strip().lower()
    if cleaned in BOS_DEGERLER:
        return False
    # Sadece hata/boş mesajı ("bulunamadı", "kayıt yok", "cudb de profil yok" vb.) dönmüşse temiz say
    if any(k in cleaned for k in (
        'bulunamadı', 'bulunamadi', 'kayıt yok', 'kayit yok',
        'not found', 'no record', 'cudb de profil yok', 'profil yok'
    )):
        return False
    return True


def _check_hlr_data(text):
    """
    HLR (EMA) sekmesini kontrol eder:
    - 'RESP 1001;' veya 'RESP\t1001;' gelmişse HLR kirli değil, HLR DB'de sıkıntı var demektir -> 'db_error'
    - Gerçek veri varsa -> True
    - Boşsa -> False
    """
    if not text:
        return False
    cleaned = text.strip()
    if re_match_resp_1001(cleaned):
        return 'db_error'
    return _has_real_data(cleaned)


def re_match_resp_1001(text):
    import re
    return bool(re.search(r'RESP\s+1001\s*;', text, re.IGNORECASE))


def fetch_iccids(user_ids=None):
    """
    ICCID.py'deki get_ICCID() ile seçilen kullanıcıların (tekil veya çoklu liste)
    üzerindeki MSISDN'i olan dataların ICCID'lerini ve Sanal/Fiziksel tiplerini çeker.
    Daha önce kontrol edilmiş hatların Temiz/Kirli durumlarını koruyarak iccid_cache.json'a kaydeder.
    """
    try:
        from playwright.sync_api import sync_playwright
        from core import ICCID as ICCID_Func

        fetched_data = []
        fetched_owners = set()
        users_map = ICCID_Func.load_users()

        with sync_playwright() as p:
            if not user_ids or user_ids == 'all':
                target_ids = [
                    uid for uid, u in users_map.items()
                    if u.get('User') and u.get('Password')
                ]
            elif isinstance(user_ids, (list, tuple)):
                target_ids = [int(uid) for uid in user_ids if int(uid) in users_map]
            else:
                target_ids = [int(user_ids)]

            for uid in target_ids:
                owner_name = users_map[uid]['Name']
                raw = ICCID_Func.get_ICCID(p, user_id=uid)
                user_rows = []
                for r in raw:
                    if r.get('MSISDN') and r.get('ICCID'):
                        user_rows.append({
                            'msisdn': r['MSISDN'],
                            'imsi': r['IMSI'],
                            'iccid': r['ICCID'],
                            'owner': r.get('OWNER', owner_name),
                            'type': r.get('TYPE', '-'),
                            'pos_pre': r.get('POS_PRE', '-'),
                        })
                # Sadece gerçekten veri çekilebildiyse bu kullanıcının eski cache'ini güncelle (boş/timeout durumunda silme!)
                if user_rows:
                    fetched_owners.add(owner_name)
                    fetched_data.extend(user_rows)
                else:
                    print(f"[ICCID UYARI] {owner_name} için 0 hat döndü; mevcut cache korunuyor.")

        # Mevcut önbellekle birleştir (daha önce kontrol edilmiş MSISDN'lerin status/details bilgisini koru)
        with _cache_lock:
            existing_lines = _read_cache_unlocked()

            status_map = {
                str(item.get('msisdn', '')).strip(): {
                    'status': item.get('status'),
                    'details': item.get('details'),
                    'checked_at': item.get('checked_at'),
                }
                for item in existing_lines
                if item.get('status')
            }

            # Çekilen hatlara varsa eski kontrol durumlarını ekle
            for item in fetched_data:
                m = str(item['msisdn']).strip()
                if m in status_map:
                    item['status'] = status_map[m]['status']
                    item['details'] = status_map[m]['details']
                    item['checked_at'] = status_map[m].get('checked_at')

            # Çekilmeyen diğer kullanıcıların hatlarını koru, çekilen kullanıcıların hatlarını yenileriyle değiştir
            other_lines = [item for item in existing_lines if item.get('owner') not in fetched_owners]
            merged_lines = other_lines + fetched_data
            merged_lines.sort(key=lambda x: str(x.get('msisdn', '')).strip())
            _save_cached_lines_unlocked(merged_lines)

        print(f"[ICCID] {len(fetched_data)} hat çekildi ve önbelleğe kaydedildi (user_ids={target_ids}).")
        return {'success': True, 'data': fetched_data, 'all_lines': merged_lines}
    except Exception as e:
        print(f"[ICCID HATA] {e}")
        return {'success': False, 'error': f'ICCID listesi çekilemedi: {str(e).splitlines()[0] if str(e) else e}'}


def check_iccid_status(msisdn):
    """
    MSISDN'i MusteriBilgisi.aspx'te sorgular (Test.py'deki gerçek seçicilerle).
    Dönüş data.status: 'clean' | 'dirty'
    data.details: {'BSCS': True/False, 'OCS': ..., 'OPERA': ..., 'HLR': ..., 'CUDB': ..., 'SIEBEL': ...}
    Sonucu iccid_cache.json dosyasına kalıcı olarak kaydeder.
    """
    msisdn = str(msisdn or '').strip()
    if not msisdn:
        return {'success': False, 'error': 'MSISDN boş olamaz.'}

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(ignore_https_errors=True)
            page = context.new_page()
            try:
                _login(page)
                page.goto(MUSTERI_BILGISI_URL, timeout=TIMEOUT)

                # BSCS Server seçimi ve MSISDN sorgulama (Test.py satır 26-29)
                if page.locator("#BodyCenter_ddlBSCSServer").count() > 0:
                    page.locator("#BodyCenter_ddlBSCSServer").select_option("1")
                page.locator("#BodyCenter_txtMSISDN").click()
                page.locator("#BodyCenter_txtMSISDN").fill(msisdn)
                page.locator("#BodyCenter_txtMSISDN").press("Enter")
                page.wait_for_load_state('networkidle', timeout=TIMEOUT)

                main_div = "#BodyCenter_tcMusteriBilgisi_tab"
                details = {
                    'BSCS': False,
                    'OCS': False,
                    'OPERA': False,
                    'HLR': False,
                    'CUDB': False,
                    'SIEBEL': False,
                }

                # 1. BSCS
                if page.is_visible(main_div + "BSCS_pBSCS"):
                    txt = page.locator(main_div + "BSCS_pBSCS").inner_text()
                    details['BSCS'] = _has_real_data(txt)

                # 2. OCS
                page.get_by_role("link", name="OCS").click()
                if page.is_visible(main_div + "OCS_pOCS"):
                    txt = page.locator(main_div + "OCS_pOCS").inner_text()
                    details['OCS'] = _has_real_data(txt)

                # 3. OPERA
                page.get_by_role("link", name="OPERA").click()
                if page.is_visible(main_div + "OPERA_pOPERA"):
                    loc = page.locator(main_div + "OPERA_pOPERA")
                    txt = loc.inner_text()
                    details['OPERA'] = _has_real_data(txt)

                # 4. HLR (EMA)
                page.get_by_role("link", name="HLR").click()
                if page.is_visible(main_div + "EMA_pEMA"):
                    txt = page.locator(main_div + "EMA_pEMA").inner_text()
                    details['HLR'] = _check_hlr_data(txt)

                # 5. CUDB
                page.get_by_role("link", name="CUDB").click()
                if page.is_visible(main_div + "CUDB_pCUDB") or page.is_visible(main_div + "CUDB_CUDBErrorDiv"):
                    txt = page.locator(main_div + "CUDB_pCUDB," + main_div + "CUDB_CUDBErrorDiv").first.inner_text()
                    details['CUDB'] = _has_real_data(txt)

                # 6. SIEBEL
                page.get_by_role("link", name="SIEBEL").click()
                if page.is_visible(main_div + "SIEBEL_pSIEBEL"):
                    txt = page.locator(main_div + "SIEBEL_pSIEBEL").inner_text()
                    details['SIEBEL'] = _has_real_data(txt)

                # Sadece True olanlar kirli sayılır ('db_error' veya False kirli yapmaz)
                status = 'dirty' if any(v is True for v in details.values()) else 'clean'
            finally:
                context.close()
                browser.close()

        # Kalıcı önbelleğe yaz
        update_line_status_in_cache(msisdn, status, details)

        print(f"[ICCID] {msisdn}: {status} {details}")
        return {'success': True, 'data': {'msisdn': msisdn, 'status': status, 'details': details}}

    except Exception as e:
        print(f"[ICCID HATA] {msisdn}: {e}")
        return {'success': False, 'error': f'Kontrol hatası: {str(e).splitlines()[0] if str(e) else e}'}


def check_iccids_batch(msisdns, concurrency=10):
    """
    Tek Chromium tarayıcı içinde en fazla `concurrency` (varsayılan 10) adet
    izole oturumlu (ayrı ASP.NET Session) worker ile hatları paralel kontrol eder.
    ASP.NET Session Lock engelini aşar (~0.78 sn/hat, %100 stabil).
    """
    import asyncio
    clean_list = [str(m).strip() for m in (msisdns or []) if str(m).strip()]
    if not clean_list:
        return {'success': False, 'error': 'Kontrol edilecek MSISDN listesi boş.'}

    concurrency = max(1, min(int(concurrency or 10), 20))

    async def _run_batch():
        from playwright.async_api import async_playwright
        q = asyncio.Queue()
        for m in clean_list:
            q.put_nowait(m)

        results_map = {}

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                async def _worker():
                    context = await browser.new_context(ignore_https_errors=True)
                    page = await context.new_page()
                    try:
                        # Her worker kendi ayrı ASP.NET session'ı ile 1 kez giriş yapar
                        await page.goto(f"{config.TESTPORTAL['url']}/Login.aspx", wait_until="domcontentloaded", timeout=TIMEOUT)
                        await page.get_by_role("textbox", name="Domain ID").click()
                        await page.get_by_role("textbox", name="Domain ID").fill(config.TESTPORTAL['user'])
                        await page.get_by_role("textbox", name="******").fill(config.TESTPORTAL['password'])
                        await page.get_by_role("textbox", name="******").press("Enter", no_wait_after=True)
                        await page.locator("[id=bilgilendirme]").wait_for(state="visible", timeout=20000)

                        while True:
                            try:
                                msisdn = q.get_nowait()
                            except asyncio.QueueEmpty:
                                break

                            try:
                                await page.goto(MUSTERI_BILGISI_URL, wait_until="domcontentloaded", timeout=TIMEOUT)
                                if await page.locator("#BodyCenter_ddlBSCSServer").count() > 0:
                                    await page.locator("#BodyCenter_ddlBSCSServer").select_option("1")
                                await page.locator("#BodyCenter_txtMSISDN").click()
                                await page.locator("#BodyCenter_txtMSISDN").fill(msisdn)
                                await page.locator("#BodyCenter_txtMSISDN").press("Enter")
                                await page.wait_for_load_state('networkidle', timeout=TIMEOUT)

                                main_div = "#BodyCenter_tcMusteriBilgisi_tab"
                                details = {
                                    'BSCS': False, 'OCS': False, 'OPERA': False,
                                    'HLR': False, 'CUDB': False, 'SIEBEL': False,
                                }

                                if await page.is_visible(main_div + "BSCS_pBSCS"):
                                    txt = await page.locator(main_div + "BSCS_pBSCS").inner_text()
                                    details['BSCS'] = _has_real_data(txt)

                                await page.get_by_role("link", name="OCS").click()
                                if await page.is_visible(main_div + "OCS_pOCS"):
                                    txt = await page.locator(main_div + "OCS_pOCS").inner_text()
                                    details['OCS'] = _has_real_data(txt)

                                await page.get_by_role("link", name="OPERA").click()
                                if await page.is_visible(main_div + "OPERA_pOPERA"):
                                    txt = await page.locator(main_div + "OPERA_pOPERA").inner_text()
                                    details['OPERA'] = _has_real_data(txt)

                                await page.get_by_role("link", name="HLR").click()
                                if await page.is_visible(main_div + "EMA_pEMA"):
                                    txt = await page.locator(main_div + "EMA_pEMA").inner_text()
                                    details['HLR'] = _check_hlr_data(txt)

                                await page.get_by_role("link", name="CUDB").click()
                                if await page.is_visible(main_div + "CUDB_pCUDB") or await page.is_visible(main_div + "CUDB_CUDBErrorDiv"):
                                    txt = await page.locator(main_div + "CUDB_pCUDB," + main_div + "CUDB_CUDBErrorDiv").first.inner_text()
                                    details['CUDB'] = _has_real_data(txt)

                                await page.get_by_role("link", name="SIEBEL").click()
                                if await page.is_visible(main_div + "SIEBEL_pSIEBEL"):
                                    txt = await page.locator(main_div + "SIEBEL_pSIEBEL").inner_text()
                                    details['SIEBEL'] = _has_real_data(txt)

                                status = 'dirty' if any(v is True for v in details.values()) else 'clean'
                                results_map[msisdn] = {'msisdn': msisdn, 'success': True, 'status': status, 'details': details}
                            except Exception as ex:
                                err_s = str(ex).splitlines()[0] if str(ex) else str(ex)
                                results_map[msisdn] = {'msisdn': msisdn, 'success': False, 'error': err_s}
                    except Exception as login_err:
                        err_s = str(login_err).splitlines()[0] if str(login_err) else str(login_err)
                        # Bu worker giriş yapamadıysa kuyrukta kalanları diğer worker'lara bırak
                        print(f"[ICCID WORKER LOGIN HATA] {err_s}")
                    finally:
                        try:
                            await context.close()
                        except Exception:
                            pass

                worker_count = min(concurrency, len(clean_list))
                await asyncio.gather(*[_worker() for _ in range(worker_count)])
            finally:
                await browser.close()

        return [
            results_map.get(m, {'msisdn': m, 'success': False, 'error': 'Kontrol tamamlanamadı'})
            for m in clean_list
        ]

    try:
        results = asyncio.run(_run_batch())
        # Tüm başarılı sonuçları tek seferde önbelleğe yaz
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        res_map = {r['msisdn']: r for r in results if r.get('success')}
        if res_map:
            with _cache_lock:
                lines = _read_cache_unlocked()
                changed = False
                for item in lines:
                    m = str(item.get('msisdn', '')).strip()
                    if m in res_map:
                        r = res_map[m]
                        item['status'] = r['status']
                        item['details'] = r['details']
                        item['checked_at'] = now_str
                        if r['status'] in ('clean', 'dirty'):
                            item.pop('next_check_at', None)
                            item.pop('cleaned_at', None)
                        changed = True
                if changed:
                    _save_cached_lines_unlocked(lines)

        ok_cnt = sum(1 for r in results if r.get('success'))
        print(f"[ICCID BATCH {concurrency}x] {ok_cnt}/{len(results)} hat kontrol edildi.")
        return {'success': True, 'data': results}
    except Exception as e:
        print(f"[ICCID BATCH HATA] {e}")
        return {'success': False, 'error': f'Toplu kontrol hatası: {str(e).splitlines()[0] if str(e) else e}'}


def get_next_cleaning_check_time(from_dt=None):
    """
    TestPortal temizlik sistemi her saatin 00, 15, 30 ve 45. dakikalarında job olarak çalışır.
    Bu fonksiyon, job çalışmasından 5 dakika sonrasını (05, 20, 35, 50) hesaplar:
    - 00:00 - 14:59 arası: sonraki job 15'te -> kontrol 20'de
    - 15:00 - 29:59 arası: sonraki job 30'da -> kontrol 35'te
    - 30:00 - 44:59 arası: sonraki job 45'te -> kontrol 50'de
    - 45:00 - 59:59 arası: sonraki job sonraki saat 00'da -> kontrol sonraki saat 05'te
    """
    if from_dt is None:
        from_dt = datetime.now()
    m = from_dt.minute
    if m < 15:
        target = from_dt.replace(minute=20, second=0, microsecond=0)
    elif m < 30:
        target = from_dt.replace(minute=35, second=0, microsecond=0)
    elif m < 45:
        target = from_dt.replace(minute=50, second=0, microsecond=0)
    else:
        next_hour = from_dt + timedelta(hours=1)
        target = next_hour.replace(minute=5, second=0, microsecond=0)
    return target


def load_cleaning_queue():
    """Temizlik kontrol kuyruğunu cleaning_queue.json dosyasından okur."""
    with _queue_lock:
        if not os.path.exists(CLEANING_QUEUE_FILE):
            return []
        try:
            with open(CLEANING_QUEUE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception as e:
            print(f"[CLEANING QUEUE OKUMA HATASI] {e}")
        return []


def save_cleaning_queue(queue):
    """Temizlik kontrol kuyruğunu cleaning_queue.json dosyasına kaydeder."""
    with _queue_lock:
        try:
            with open(CLEANING_QUEUE_FILE, "w", encoding="utf-8") as f:
                json.dump(queue, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[CLEANING QUEUE YAZMA HATASI] {e}")


def add_to_cleaning_queue(msisdns):
    """
    Temizliğe gönderilen hatları kuyruğa ekler ve en yakın job'dan 5 dk sonraya kontrol zamanı atar.
    Ayrıca iccid_cache.json dosyasını da günceller.
    """
    if not msisdns:
        return
    queue = load_cleaning_queue()
    existing_map = {str(item.get('msisdn', '')).strip(): item for item in queue}

    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    next_check = get_next_cleaning_check_time(now)
    next_check_str = next_check.strftime("%Y-%m-%d %H:%M:%S")

    for m in msisdns:
        m_str = str(m).strip()
        if not m_str:
            continue
        if m_str in existing_map:
            existing_map[m_str]['next_check_at'] = next_check_str
            existing_map[m_str]['updated_at'] = now_str
        else:
            existing_map[m_str] = {
                'msisdn': m_str,
                'added_at': now_str,
                'next_check_at': next_check_str,
                'retry_count': 0
            }

    save_cleaning_queue(list(existing_map.values()))

    # iccid_cache.json dosyasını güncelle
    with _cache_lock:
        try:
            lines = _read_cache_unlocked()
            updated = False
            for item in lines:
                m = str(item.get('msisdn', '')).strip()
                if m in existing_map:
                    item['status'] = 'cleaning'
                    item['next_check_at'] = next_check_str
                    item['cleaned_at'] = now_str
                    updated = True
            if updated:
                _save_cached_lines_unlocked(lines)
        except Exception as e:
            print(f"[CACHE NEXT_CHECK GÜNCELLEME HATASI] {e}")

    start_cleaning_monitor_if_needed()


def _process_pending_cleaning_checks():
    """
    Zamanı gelmiş hatların temizlik durumunu kontrol eder:
    - Temizlenmişse ('clean') kuyruktan çıkarır ve kontrolü sonlandırır.
    - Temizlenmemişse ('dirty') bir sonraki job'dan 5 dakika sonraya öteler.
    """
    queue = load_cleaning_queue()
    if not queue:
        return

    now = datetime.now()
    due_items = []
    remaining_items = []

    for item in queue:
        chk_str = item.get('next_check_at', '')
        try:
            chk_dt = datetime.strptime(chk_str, "%Y-%m-%d %H:%M:%S")
            if now >= chk_dt:
                due_items.append(item)
            else:
                remaining_items.append(item)
        except Exception:
            due_items.append(item)

    if not due_items:
        return

    print(f"[TEMIZLIK MONITORU] {len(due_items)} hat icin kontrol zamani geldi ({now.strftime('%H:%M:%S')}). Kontroller yapiliyor...")

    for item in due_items:
        msisdn = item.get('msisdn')
        if not msisdn:
            continue
        try:
            print(f"[TEMIZLIK MONITORU] Otomatik kontrol: {msisdn}")
            res = check_iccid_status(msisdn)
            st = res.get('data', {}).get('status') if res.get('success') else None

            if st == 'clean':
                print(f"[TEMIZLIK MONITORU] >>> {msisdn} TEMIZLENDI! Kuyruktan cikarildi.")
                try:
                    from modules import notification_module
                    notification_module.push_notification(
                        title="Hat Temizlendi",
                        message=f"{msisdn} hattı TestPortal'da temizlendi ve kullanıma hazır.",
                        level="success",
                        link="/iccid",
                    )
                except Exception:
                    pass
                with _cache_lock:
                    try:
                        lines = _read_cache_unlocked()
                        for it in lines:
                            if str(it.get('msisdn', '')).strip() == str(msisdn):
                                it.pop('next_check_at', None)
                        _save_cached_lines_unlocked(lines)
                    except Exception:
                        pass
            else:
                # Temizlenmemişse bir sonraki job'dan 5 dk sonraya planla
                next_chk = get_next_cleaning_check_time(datetime.now())
                next_chk_str = next_chk.strftime("%Y-%m-%d %H:%M:%S")
                item['next_check_at'] = next_chk_str
                item['retry_count'] = item.get('retry_count', 0) + 1
                item['last_status'] = st or 'error'
                remaining_items.append(item)
                print(f"[TEMIZLIK MONITORU] >>> {msisdn} henuz temizlenmemis ({st}). Bir sonraki kontrol zamani: {next_chk_str}")

                with _cache_lock:
                    try:
                        lines = _read_cache_unlocked()
                        for it in lines:
                            if str(it.get('msisdn', '')).strip() == str(msisdn):
                                it['status'] = 'cleaning'
                                it['next_check_at'] = next_chk_str
                        _save_cached_lines_unlocked(lines)
                    except Exception:
                        pass
        except Exception as err:
            print(f"[TEMIZLIK MONITORU HATA] {msisdn}: {err}")
            next_chk = get_next_cleaning_check_time(datetime.now())
            item['next_check_at'] = next_chk.strftime("%Y-%m-%d %H:%M:%S")
            remaining_items.append(item)

    save_cleaning_queue(remaining_items)


def _cleaning_monitor_loop():
    while True:
        try:
            _process_pending_cleaning_checks()
        except Exception as e:
            print(f"[TEMIZLIK DONGUSU HATASI] {e}")
        time.sleep(20)


def start_cleaning_monitor_if_needed():
    global _monitor_thread
    if _monitor_thread is None or not _monitor_thread.is_alive():
        _monitor_thread = threading.Thread(target=_cleaning_monitor_loop, daemon=True, name="CleaningMonitorThread")
        _monitor_thread.start()
        print("[TEMIZLIK MONITORU] Arka plan kontrol thread'i baslatildi.")


def clean_iccids(msisdn_list):
    """
    Seçilen MSISDN listesini sahiplerine (owner) göre gruplayarak
    ilgili kullanıcının TestPortal hesabı ile TestHattiTemizleme.aspx sayfasına girer,
    ilgili hatların kutucuklarını işaretler ve 'Temizleme Talebini Gönder' (#BodyCenter_temizleme) butonuna basar.
    """
    if not msisdn_list or not isinstance(msisdn_list, (list, tuple)):
        return {'success': False, 'error': 'Temizliğe gönderilecek en az bir hat seçilmelidir.'}

    target_msisdns = [str(m).strip() for m in msisdn_list if str(m).strip()]
    if not target_msisdns:
        return {'success': False, 'error': 'Geçerli MSISDN bulunamadı.'}

    try:
        from playwright.sync_api import sync_playwright, expect
        from core import ICCID as ICCID_Func

        cached_lines = load_cached_lines()
        msisdn_to_owner = {
            str(item.get('msisdn', '')).strip(): item.get('owner', '')
            for item in cached_lines
        }

        users_map = ICCID_Func.load_users()
        name_to_user = {u['Name']: u for u in users_map.values()}
        default_user = {
            'Name': 'Varsayılan',
            'User': config.TESTPORTAL['user'],
            'Password': config.TESTPORTAL['password']
        }

        # MSISDN'leri sahibine göre grupla
        owner_groups = {}
        for m in target_msisdns:
            owner_name = msisdn_to_owner.get(m, '')
            owner_groups.setdefault(owner_name, []).append(m)

        cleaned_msisdns = []
        not_found_msisdns = []
        portal_messages = []
        login_errors = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                for owner_name, owner_msisdns in owner_groups.items():
                    u_info = name_to_user.get(owner_name)
                    if not u_info:
                        # İsim birebir eşleşmediyse sicil no içeriyor mu kontrol et
                        for cand in users_map.values():
                            if cand.get('User') and cand['User'] in str(owner_name):
                                u_info = cand
                                break
                    if not u_info or not u_info.get('User') or not u_info.get('Password'):
                        u_info = default_user

                    context = browser.new_context(ignore_https_errors=True)
                    page = context.new_page()
                    try:
                        page.goto(f"{config.TESTPORTAL['url']}/Login.aspx", wait_until="domcontentloaded", timeout=25000)
                        domain_inp = page.get_by_role("textbox", name="Domain ID")
                        domain_inp.click()
                        domain_inp.fill(str(u_info['User']).strip())
                        pass_inp = page.get_by_role("textbox", name="******")
                        pass_inp.fill(str(u_info['Password']).strip())
                        pass_inp.press("Enter", no_wait_after=True)

                        # Giriş başarılı mı (#bilgilendirme) yoksa şifre hatası mı kontrol et (maks 12 sn)
                        logged_in = False
                        login_err_detail = None
                        for _ in range(24):
                            page.wait_for_timeout(500)
                            if page.locator("[id=bilgilendirme]").is_visible():
                                logged_in = True
                                break
                            body_txt = ""
                            try:
                                body_txt = page.locator("body").inner_text(timeout=1000)
                            except Exception:
                                pass
                            if "Kullanıcı adı veya şifre yanlış" in body_txt:
                                login_err_detail = "Kullanıcı adı veya şifre yanlış"
                                break

                        if not logged_in:
                            err_reason = login_err_detail or "TestPortal giriş zaman aşımı"
                            login_errors.append(f"{owner_name or u_info['User']} ({err_reason})")
                            continue

                        page.goto(f"{config.TESTPORTAL['url']}/Talepler/TestHattiTemizleme.aspx", wait_until="domcontentloaded", timeout=30000)
                        page.locator("#BodyCenter_temizleme").wait_for(state="attached", timeout=20000)

                        # Tüm ağaç düğümlerini görünür yap ve hedef MSISDN'lerin yaprak (leaf) checkbox ID'lerini bul
                        match_result = page.evaluate("""(targetMsisdns) => {
                            document.querySelectorAll('#BodyCenter_treeSanalHat div[id$="Nodes"], #BodyCenter_treeFizikselHat div[id$="Nodes"]').forEach(div => {
                                div.style.display = 'block';
                            });
                            const found = [];
                            const missing = [];
                            const leafCells = Array.from(
                                document.querySelectorAll('#BodyCenter_treeSanalHat td, #BodyCenter_treeFizikselHat td')
                            ).filter(td => !td.querySelector('table') && td.querySelector('input[type="checkbox"]'));

                            for (const rawM of targetMsisdns) {
                                const m = String(rawM).trim();
                                let matchedCbId = null;
                                for (const td of leafCells) {
                                    const txt = td.textContent || '';
                                    if (txt.includes(m)) {
                                        const cb = td.querySelector('input[type="checkbox"]');
                                        if (cb && cb.id) {
                                            matchedCbId = cb.id;
                                            break;
                                        }
                                    }
                                }
                                if (matchedCbId) {
                                    found.push({ msisdn: m, cb_id: matchedCbId });
                                } else {
                                    missing.push(m);
                                }
                            }
                            return { found, missing };
                        }""", [str(m).strip() for m in owner_msisdns])

                        owner_found_items = match_result.get('found', [])
                        owner_missing = match_result.get('missing', [])
                        not_found_msisdns.extend(owner_missing)

                        if owner_found_items:
                            # Gerçek tıklama (click) ile işaretle: TestPortal'daki OnTreeClick -> CheckUncheckParents tetiklenmeli!
                            # Aksi halde üst düğüm (parent) seçili olmadığı için TestPortal '0 Sanal Hat ve 0 Fiziksel Hat' olarak kaydeder.
                            clicked_msisdns = []
                            for item in owner_found_items:
                                cb_loc = page.locator(f"#{item['cb_id']}")
                                cb_loc.scroll_into_view_if_needed(timeout=5000)
                                if not cb_loc.is_checked():
                                    cb_loc.click(timeout=5000)
                                if cb_loc.is_checked():
                                    clicked_msisdns.append(item['msisdn'])

                            if not clicked_msisdns:
                                login_errors.append(f"{owner_name or u_info['User']}: Hat kutucukları işaretlenemedi")
                                continue

                            page.evaluate("window.temizleme = window.temizleme || function(){};")
                            submit_btn = page.locator("#BodyCenter_temizleme")

                            # Gerçek POST yanıtının sunucudan dönmesini bekle (aksi halde context.close() POST'u yarım kesebilir)
                            with page.expect_response(
                                lambda r: r.request.method == "POST" and "TestHattiTemizleme" in r.url,
                                timeout=30000
                            ):
                                submit_btn.click(no_wait_after=True)

                            try:
                                page.wait_for_load_state("domcontentloaded", timeout=15000)
                                page.wait_for_timeout(600)
                            except Exception:
                                pass

                            # TestPortal'ın gerçek onay mesajını ("Seçtiğiniz X Sanal Hat ve Y Fiziksel Hat silinmek üzere kaydedilmiştir.") doğrula
                            import re as _re
                            body_after = ""
                            try:
                                body_after = page.locator("body").inner_text(timeout=3000)
                            except Exception:
                                pass

                            conf_match = _re.search(
                                r"Seçtiğiniz\s+(\d+)\s+Sanal\s+Hat\s+ve\s+(\d+)\s+Fiziksel\s+Hat\s+silinmek\s+üzere\s+kaydedilmiştir",
                                body_after,
                                _re.IGNORECASE
                            )
                            if conf_match:
                                sanal_cnt = int(conf_match.group(1))
                                fiz_cnt = int(conf_match.group(2))
                                total_confirmed = sanal_cnt + fiz_cnt
                                conf_text = f"{owner_name or u_info['User']}: {sanal_cnt} Sanal, {fiz_cnt} Fiziksel hat kaydedildi"
                                if total_confirmed > 0:
                                    cleaned_msisdns.extend(clicked_msisdns)
                                    portal_messages.append(conf_text)
                                    print(f"[TEMİZLİK ONAY] {conf_text}")
                                else:
                                    login_errors.append(f"{owner_name or u_info['User']}: TestPortal '0 Sanal ve 0 Fiziksel Hat' döndü (işlem kaydedilmedi)")
                            else:
                                # Onay metni farklıysa yine de hatYok mesajını kontrol et
                                msg_loc = page.locator("#BodyCenter_hatYok")
                                msg_txt = ""
                                if msg_loc.count() > 0:
                                    try:
                                        msg_txt = msg_loc.inner_text(timeout=2000).strip()
                                    except Exception:
                                        pass
                                if msg_txt:
                                    portal_messages.append(f"{owner_name}: {msg_txt}")
                                    cleaned_msisdns.extend(clicked_msisdns)
                                else:
                                    login_errors.append(f"{owner_name or u_info['User']}: TestPortal'dan onay mesajı alınamadı")
                    except Exception as owner_err:
                        first_line = str(owner_err).splitlines()[0] if str(owner_err) else str(owner_err)
                        login_errors.append(f"{owner_name or u_info.get('User')}: {first_line}")
                    finally:
                        context.close()
            finally:
                browser.close()

        # Önbellekte temizlik talebi zamanını işaretle ve otomatik kontrol kuyruğuna ekle
        if cleaned_msisdns:
            add_to_cleaning_queue(cleaned_msisdns)

        if not cleaned_msisdns:
            if login_errors:
                return {
                    'success': False,
                    'error': f"TestPortal giriş hatası nedeniyle temizliğe gönderilemedi: {'; '.join(login_errors)}. Lütfen User Yönetimi sayfasından ilgili kullanıcının şifresini güncelleyin."
                }
            return {
                'success': False,
                'error': f"Seçilen hatlar TestHattiTemizleme sayfasında bulunamadı: {', '.join(not_found_msisdns)}"
            }

        return {
            'success': True,
            'data': {
                'cleaned': cleaned_msisdns,
                'not_found': not_found_msisdns,
                'portal_messages': portal_messages,
                'login_errors': login_errors,
            }
        }
    except Exception as e:
        print(f"[ICCID TEMİZLEME HATASI] {e}")
        return {'success': False, 'error': f'Temizleme talebi hatası: {str(e).splitlines()[0] if str(e) else e}'}


# Modül yüklendiğinde temizlik izleme thread'ini başlat (Flask debug parent reloader sürecinde çift başlatmayı önle)
if not (os.environ.get('WERKZEUG_SERVER_FD') and os.environ.get('WERKZEUG_RUN_MAIN') != 'true'):
    start_cleaning_monitor_if_needed()
