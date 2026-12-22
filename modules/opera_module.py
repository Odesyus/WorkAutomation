# -*- coding: utf-8 -*-
"""
Opera MTS aktivasyon modülü.
Mevcut Opera.py içindeki run() fonksiyonunu arka plan iş parçacığında çalıştırır
ve ilerlemeyi web arayüzüne aktarır.
"""

import threading
import uuid
import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import sys
import os

# Proje kök dizinini path'e ekle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import config as _cfg

# Görev takip sözlüğü
tasks = {}
MAX_COMPLETED_TASKS = 50
MAX_SCREENSHOT_FILES = 30
MAX_HISTORY_ITEMS = 50
HISTORY_FILE = os.path.join(_cfg.DATA_DIR, "opera_history.json")
_history_lock = threading.Lock()

# Aynı anda tek Opera aktivasyonu çalışsın (aynı kullanıcı ile MTS'e paralel giriş sorun çıkarabilir)
_opera_lock = threading.Lock()


def _format_profile_label(opts):
    opts = opts or {}
    tags = [
        lbl for lbl, key in [
            ('5G', 'nr'), ('4.5G', 'lte'), ('3G', 'wcdma'), ('2G', 'gsm'),
            ('VoLTE', 'volte'), ('VoWifi', 'vowifi'), ('RBT İşitme Eng.', 'hearing_impaired')
        ] if opts.get(key)
    ]
    return ', '.join(tags) if tags else '4.5G, VoLTE, VoWifi'


def _build_activation_audit_detail(pos_pre, tckn, dt, opts):
    opts = opts or {}
    pp = 'Pre' if str(pos_pre or '').strip().lower() in ('pre', 'prepaid', 'faturasız', 'faturasiz') else 'Pos'
    nets = [lbl for lbl, k in [('5G', 'nr'), ('4.5G', 'lte'), ('3G', 'wcdma'), ('2G', 'gsm')] if opts.get(k)]
    net_str = '/'.join(nets) if nets else '4.5G/3G/2G'
    volte_str = 'Açık' if opts.get('volte') else 'Kapalı'
    vowifi_str = 'Açık' if opts.get('vowifi') else 'Kapalı'
    rbt_str = 'İşitme Engelli' if opts.get('hearing_impaired') else 'Hayır'
    return f"{pp} | Şebeke: {net_str} | VoLTE: {volte_str} | VoWifi: {vowifi_str} | RBT: {rbt_str} | TCKN: {tckn or '-'} | DT: {dt or '-'}"


def _log_opera_activity(msisdn, pos_pre, tckn, dt, opts):
    try:
        from modules import activity_log_module
        u_cred = _cfg.get_user_credentials() or {}
        uname = (opts or {}).get('operator_name') or u_cred.get('name') or u_cred.get('sicil') or 'Operatör'
        usicil = (opts or {}).get('operator_sicil') or u_cred.get('sicil') or ''
        activity_log_module.log_activity(
            user_name=uname,
            user_sicil=usicil,
            category='opera',
            action='Opera Aktivasyon',
            detail=_build_activation_audit_detail(pos_pre, tckn, dt, opts),
            status='success',
            msisdn=str(msisdn or '').strip(),
        )
    except Exception:
        pass


def load_history():
    with _history_lock:
        if not os.path.exists(HISTORY_FILE):
            return []
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []


def append_history(entry):
    with _history_lock:
        items = []
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, list):
                        items = loaded
            except Exception:
                items = []
        items.insert(0, entry)
        items = items[:MAX_HISTORY_ITEMS]
        try:
            os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[OPERA HISTORY KAYIT HATA] {e}")


def clear_history():
    with _history_lock:
        try:
            os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump([], f)
        except Exception:
            pass
    return True


def _cleanup_old_tasks_and_screenshots():
    """Tamamlanmış eski görevleri ve static/screenshots altındaki eski ekran görüntülerini temizler."""
    try:
        completed = [
            tid for tid, t in list(tasks.items())
            if t.get('status') in ('completed', 'failed', 'stopped')
        ]
        if len(completed) > MAX_COMPLETED_TASKS:
            for tid in completed[:-MAX_COMPLETED_TASKS]:
                tasks.pop(tid, None)
    except Exception:
        pass

    try:
        from core import config
        shots_dir = os.path.join(config.BUNDLE_DIR, "static", "screenshots")
        if os.path.isdir(shots_dir):
            files = sorted(
                [os.path.join(shots_dir, f) for f in os.listdir(shots_dir) if f.lower().endswith(".png")],
                key=lambda p: os.path.getmtime(p)
            )
            if len(files) > MAX_SCREENSHOT_FILES:
                for old_file in files[:-MAX_SCREENSHOT_FILES]:
                    try:
                        os.remove(old_file)
                    except Exception:
                        pass
    except Exception:
        pass


def _now():
    return datetime.now().strftime('%H:%M:%S')


def _log(task_id, mesaj):
    tasks[task_id]['logs'].append(f"[{_now()}] {mesaj}")


def _resolve_line_info(iccid):
    """Verilen ICCID'ye karşılık gelen MSISDN ve Pos/Pre bilgisini önbellekten bulur."""
    try:
        from modules import iccid_module
        iccid_str = str(iccid).strip()
        for item in iccid_module.load_cached_lines():
            if str(item.get('iccid', '')).strip() == iccid_str:
                return (str(item.get('msisdn') or iccid_str).strip(), item.get('pos_pre') or '-')
    except Exception:
        pass
    return (str(iccid).strip(), '-')


MAX_PARALLEL_WORKERS = 5


def start_multi_activation(items, options=None):
    """
    Çoklu aktivasyonu arka planda paralel (en fazla 5x; kaç hat seçildiyse o kadar) çalıştırır.
    items: [{'iccid': '...', 'msisdn': '...', 'pos_pre': '...'}, ...]
    Her aktivasyon için MernsDB'den benzersiz TCKN/DT ve farklı irtibat numarası atanır.
    """
    _cleanup_old_tasks_and_screenshots()
    task_id = str(uuid.uuid4())
    opts = dict(options or {})
    worker_count = max(1, min(MAX_PARALLEL_WORKERS, len(items)))

    init_line_states = []
    for it in items:
        iccid_no = str(it.get('iccid', '')).strip()
        msisdn, res_pp = _resolve_line_info(iccid_no)
        init_line_states.append({
            'iccid': iccid_no,
            'msisdn': str(it.get('msisdn') or msisdn).strip(),
            'pos_pre': str(it.get('pos_pre') or res_pp or 'Pos').strip(),
            'progress': 0,
            'status': 'queued',
            'message': 'Sırada bekliyor...',
            'screenshot_url': None,
        })

    tasks[task_id] = {
        'id': task_id,
        'status': 'running',
        'message': f'{len(items)} hat için {worker_count}x paralel aktivasyon başlatıldı...',
        'progress': 0,
        'line_progress': 0,
        'logs': [],
        'screenshot_url': None,
        'stop_requested': False,
        '_line_stops': {},
        '_page': None,
        '_pages': {},
        'multi_total': len(items),
        'parallel_workers': worker_count,
        'multi_current': 0,
        'multi_success': 0,
        'multi_failed': 0,
        'dirty_iccids': [],
        'summary_items': [],
        'line_states': init_line_states,
        'started_at': datetime.now().isoformat(),
        'completed_at': None,
    }
    _log(task_id, f"Çoklu aktivasyon başlatıldı ({len(items)} hat — {worker_count}x paralel).")

    thread = threading.Thread(
        target=_run_multi_activation,
        args=(task_id, items, opts),
        daemon=True,
    )
    thread.start()
    return task_id


def _run_multi_activation(task_id, items, options=None):
    """Çoklu hat aktivasyonunu en fazla 5x paralel (min(5, len(items))) yürütür."""
    task = tasks[task_id]
    total = len(items)
    worker_count = max(1, min(MAX_PARALLEL_WORKERS, total))
    task_lock = threading.Lock()
    merns_lock = threading.Lock()
    sozlesme_lock = threading.Lock()
    used_tckns = set()

    def _recalc_progress_locked():
        states = task.get('line_states') or []
        if not states:
            return
        avg = sum(int(s.get('progress') or 0) for s in states) / len(states)
        task['progress'] = round(avg, 1)
        running_progs = [int(s.get('progress') or 0) for s in states if s.get('status') == 'running']
        if running_progs:
            task['line_progress'] = max(running_progs)
        elif all(s.get('status') in ('completed', 'failed', 'stopped') for s in states):
            task['line_progress'] = 100

    with _opera_lock:
        from playwright.sync_api import sync_playwright
        from modules import iccid_module
        import importlib
        from core import Opera
        if not getattr(sys, 'frozen', False):
            importlib.reload(Opera)

        # Tüm hatlar için MernsDB'den tek bağlantıda benzersiz TCKN/DT ön-çekimi yap
        prefetched_merns = []
        try:
            _log(task_id, f"MernsDB'den {total} adet benzersiz test kişisi tek bağlantıda hazırlanıyor...")
            batch_res = fetch_merns_batch(total)
            if batch_res.get('success') and batch_res.get('data'):
                prefetched_merns = list(batch_res['data'])
                for pm in prefetched_merns:
                    if pm.get('tckn'):
                        used_tckns.add(pm['tckn'])
                _log(task_id, f"MernsDB hazır: {len(prefetched_merns)}/{total} kişi alındı.")
            else:
                _log(task_id, f"MernsDB toplu çekim uyarısı: {batch_res.get('error', '')} — hat bazlı devam edilecek.")
        except Exception as _me:
            _log(task_id, f"MernsDB toplu çekim uyarısı: {_me}")

        def _is_line_stopped(i):
            return bool(task.get('stop_requested') or task.get('_line_stops', {}).get(i))

        def _worker(idx, item):
            if _is_line_stopped(idx):
                with task_lock:
                    task['line_states'][idx]['status'] = 'stopped'
                    task['line_states'][idx]['message'] = 'Durduruldu'
                return

            iccid_no = str(item.get('iccid', '')).strip()
            msisdn_res, resolved_pos_pre = _resolve_line_info(iccid_no)
            msisdn = str(item.get('msisdn') or msisdn_res).strip()
            pos_pre = item.get('pos_pre') or resolved_pos_pre
            is_prepaid = str(pos_pre).lower() in ['pre', 'prepaid', 'faturasız', 'faturasiz']
            hat_tipi = 'Faturasız' if is_prepaid else 'Faturalı'
            contact_phone = f"533333333{3 + (idx % 7)}"
            tag = f"[{idx + 1}/{total} • {msisdn}]"

            with task_lock:
                task['multi_current'] = max(task['multi_current'], idx + 1)
                task['line_states'][idx]['status'] = 'running'
                task['line_states'][idx]['progress'] = 2
                task['line_states'][idx]['message'] = "MernsDB hazırlanıyor..."
                _recalc_progress_locked()

            # Önce ön-çekilen havuzdan al; yoksa tekil MernsDB sorgusu dene
            m_data = prefetched_merns[idx] if idx < len(prefetched_merns) else None
            last_merns_err = ""
            if not m_data:
                with merns_lock:
                    for _ in range(5):
                        merns_res = fetch_merns()
                        if not merns_res.get('success'):
                            last_merns_err = merns_res.get('error', 'MernsDB hatası')
                            continue
                        cand_tckn = merns_res['data']['tckn']
                        if cand_tckn not in used_tckns:
                            used_tckns.add(cand_tckn)
                            m_data = merns_res['data']
                            break

            if not m_data:
                with task_lock:
                    task['multi_failed'] += 1
                    task['line_states'][idx]['status'] = 'failed'
                    task['line_states'][idx]['progress'] = 100
                    task['line_states'][idx]['message'] = f"MernsDB hatası: {last_merns_err}"
                    _recalc_progress_locked()
                    _log(task_id, f"{tag} MernsDB hatası: {last_merns_err}. Hat atlanıyor.")
                return

            tckn = m_data['tckn']
            dt = m_data['dt']
            kisi_adi = f"{m_data.get('ad', '')} {m_data.get('soyad', '')}".strip()

            with task_lock:
                _log(task_id, f"{tag} Hat: {msisdn} ({pos_pre} → {hat_tipi}) | Müşteri: {kisi_adi} (TCKN: {tckn}) | İrtibat: {contact_phone}")

            def progress(yuzde, mesaj):
                with task_lock:
                    task['line_states'][idx]['progress'] = int(yuzde)
                    task['line_states'][idx]['message'] = mesaj
                    _recalc_progress_locked()
                    active_cnt = sum(1 for s in task['line_states'] if s['status'] == 'running')
                    done_cnt = task['multi_success'] + task['multi_failed']
                    task['message'] = f"{worker_count}x Paralel Çalışıyor — {done_cnt}/{total} tamamlandı, {active_cnt} aktif | Son: {tag} {mesaj}"
                    _log(task_id, f"{tag} [%{yuzde}] {mesaj}")

            def on_screenshot(shot_url):
                with task_lock:
                    task['screenshot_url'] = shot_url
                    task['line_states'][idx]['screenshot_url'] = shot_url
                    _log(task_id, f"{tag} Ekran görüntüsü alındı: {shot_url}")

            def on_page_ready(page_obj):
                with task_lock:
                    task['_page'] = page_obj
                    task['_pages'][idx] = page_obj

            line_opts = dict(options or {})
            line_opts['msisdn'] = msisdn
            line_opts['pos_pre'] = pos_pre
            line_opts['contact_phone'] = contact_phone
            line_opts['sozlesme_lock'] = sozlesme_lock
            line_opts['on_screenshot'] = on_screenshot
            line_opts['on_page_ready'] = on_page_ready
            line_opts['is_stopped'] = lambda i=idx: _is_line_stopped(i)

            try:
                with sync_playwright() as playwright:
                    sonuc = Opera.run(playwright, tckn, dt, iccid_no, progress=progress, options=line_opts)

                if _is_line_stopped(idx):
                    with task_lock:
                        task['line_states'][idx]['status'] = 'stopped'
                        task['line_states'][idx]['message'] = 'Durduruldu'
                        _recalc_progress_locked()
                    return

                if sonuc == 'ICCID_IN_USE':
                    iccid_module.mark_iccid_dirty_in_cache(iccid_no)
                    rec = {
                        'msisdn': msisdn, 'iccid': iccid_no, 'tckn': tckn, 'dt': dt,
                        'pos_pre': pos_pre, 'profile': _format_profile_label(line_opts),
                        'opera_user': line_opts.get('opera_user') or '61044774',
                        'status': 'failed', 'error': 'ICCID kullanımda',
                        'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    }
                    append_history(rec)
                    with task_lock:
                        task.setdefault('dirty_iccids', []).append(iccid_no)
                        task['multi_failed'] += 1
                        task['line_states'][idx]['status'] = 'failed'
                        task['line_states'][idx]['progress'] = 100
                        task['line_states'][idx]['message'] = 'ICCID kullanımda'
                        task.setdefault('summary_items', []).append(rec)
                        _recalc_progress_locked()
                        _log(task_id, f"{tag} ICCID kullanımda: {iccid_no} (Kirli olarak işaretlendi)")
                else:
                    iccid_module.mark_iccid_dirty_in_cache(iccid_no)
                    rec = {
                        'msisdn': msisdn, 'iccid': iccid_no, 'tckn': tckn, 'dt': dt,
                        'pos_pre': pos_pre, 'profile': _format_profile_label(line_opts),
                        'opera_user': line_opts.get('opera_user') or '61044774',
                        'status': 'completed', 'error': '',
                        'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    }
                    append_history(rec)
                    _log_opera_activity(msisdn, pos_pre, tckn, dt, line_opts)
                    try:
                        from modules import reservation_module
                        u_cred = _cfg.get_user_credentials() or {}
                        reservation_module.lock_lines(
                            [msisdn],
                            user_name=u_cred.get('name') or u_cred.get('sicil') or 'Operatör',
                            user_sicil=u_cred.get('sicil') or '',
                            note='Opera Aktivasyon',
                            hours=8,
                            source='opera_activation',
                        )
                    except Exception:
                        pass
                    with task_lock:
                        task.setdefault('dirty_iccids', []).append(iccid_no)
                        task['multi_success'] += 1
                        task['line_states'][idx]['status'] = 'completed'
                        task['line_states'][idx]['progress'] = 100
                        task['line_states'][idx]['message'] = 'Aktivasyon tamamlandı'
                        task.setdefault('summary_items', []).append(rec)
                        _recalc_progress_locked()
                        _log(task_id, f"{tag} Aktivasyon başarıyla tamamlandı: {msisdn}")
            except Exception as e:
                if _is_line_stopped(idx):
                    with task_lock:
                        task['line_states'][idx]['status'] = 'stopped'
                        task['line_states'][idx]['message'] = 'Durduruldu'
                        _recalc_progress_locked()
                    return
                ozet = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
                rec = {
                    'msisdn': msisdn, 'iccid': iccid_no, 'tckn': tckn, 'dt': dt,
                    'pos_pre': pos_pre, 'profile': _format_profile_label(line_opts),
                    'opera_user': line_opts.get('opera_user') or '61044774',
                    'status': 'failed', 'error': ozet,
                    'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                }
                append_history(rec)
                with task_lock:
                    task['multi_failed'] += 1
                    task['line_states'][idx]['status'] = 'failed'
                    task['line_states'][idx]['progress'] = 100
                    task['line_states'][idx]['message'] = f"Hata: {ozet[:60]}"
                    task.setdefault('summary_items', []).append(rec)
                    _recalc_progress_locked()
                    _log(task_id, f"{tag} HATA: {ozet}")
                print(f"[OPERA MULTI HATA] {iccid_no}: {e}")
            finally:
                with task_lock:
                    task['_pages'].pop(idx, None)
                    if task['_pages']:
                        task['_page'] = next(iter(task['_pages'].values()))
                    else:
                        task['_page'] = None

        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futs = [pool.submit(_worker, idx, item) for idx, item in enumerate(items)]
            for fut in futs:
                try:
                    fut.result()
                except Exception as e:
                    print(f"[OPERA WORKER FUTURE HATA] {e}")

        task['_page'] = None
        task['_pages'] = {}
        task['completed_at'] = datetime.now().isoformat()
        if task.get('stop_requested'):
            task['status'] = 'stopped'
            task['message'] = 'Çoklu aktivasyon kullanıcı tarafından durduruldu.'
            _log(task_id, task['message'])
        else:
            task['status'] = 'completed' if task['multi_success'] > 0 else 'failed'
            task['progress'] = 100
            task['line_progress'] = 100
            task['message'] = f"Çoklu aktivasyon ({worker_count}x paralel) bitti: {task['multi_success']} başarılı, {task['multi_failed']} başarısız (Toplam {total})."
            _log(task_id, task['message'])
            try:
                from modules import notification_module
                notification_module.push_notification(
                    title="Çoklu Opera Aktivasyonu Bitti",
                    message=task['message'],
                    level="success" if task['multi_failed'] == 0 else ("warning" if task['multi_success'] > 0 else "error"),
                    link="/opera",
                )
            except Exception:
                pass


def start_activation(tckn, dt, iccid, options=None):
    """Opera MTS aktivasyonunu arka planda başlatır ve task_id döndürür."""
    _cleanup_old_tasks_and_screenshots()
    task_id = str(uuid.uuid4())
    opts = dict(options or {})
    msisdn, resolved_pos_pre = _resolve_line_info(iccid)
    pos_pre = opts.get('pos_pre') or resolved_pos_pre
    opts['msisdn'] = msisdn
    opts['pos_pre'] = pos_pre
    is_prepaid = str(pos_pre).lower() in ['pre', 'prepaid', 'faturasız', 'faturasiz']
    hat_tipi = 'Faturasız' if is_prepaid else 'Faturalı'

    tasks[task_id] = {
        'id': task_id,
        'status': 'running',
        'message': 'Opera MTS aktivasyonu sıraya alındı...',
        'progress': 0,
        'logs': [],
        'screenshot_url': None,
        'stop_requested': False,
        '_page': None,
        'dirty_iccids': [],
        'summary_items': [],
        'started_at': datetime.now().isoformat(),
        'completed_at': None,
    }
    secilenler = [
        lbl for lbl, key in [
            ('2G', 'gsm'), ('3G', 'wcdma'), ('4.5G', 'lte'), ('5G', 'nr'),
            ('VoLTE', 'volte'), ('VoWifi', 'vowifi')
        ] if opts.get(key)
    ]
    tercih_str = ', '.join(secilenler) if secilenler else '2G, 3G, 4.5G, VoLTE, VoWifi'
    _log(task_id, f"Görev oluşturuldu. TCKN: {tckn}, DT: {dt}, MSISDN: {msisdn} ({pos_pre} → {hat_tipi}) | Tercihler: {tercih_str}")

    thread = threading.Thread(
        target=_run_activation,
        args=(task_id, tckn, dt, iccid, opts),
        daemon=True,
    )
    thread.start()
    return task_id


def _run_activation(task_id, tckn, dt, iccid, options=None):
    """Arka plan iş parçacığında Opera.run() fonksiyonunu çalıştırır."""
    task = tasks[task_id]

    def progress(yuzde, mesaj):
        task['progress'] = yuzde
        task['message'] = mesaj
        _log(task_id, mesaj)

    def on_screenshot(shot_url):
        task['screenshot_url'] = shot_url
        _log(task_id, f"Hata anı ekran görüntüsü alındı: {shot_url}")

    def on_page_ready(page_obj):
        task['_page'] = page_obj

    run_opts = dict(options or {})
    run_opts['on_screenshot'] = on_screenshot
    run_opts['on_page_ready'] = on_page_ready
    run_opts['is_stopped'] = lambda: bool(task.get('stop_requested'))

    with _opera_lock:
        if task.get('stop_requested'):
            task['status'] = 'stopped'
            task['message'] = 'Aktivasyon kullanıcı tarafından durduruldu.'
            _log(task_id, task['message'])
            task['completed_at'] = datetime.now().isoformat()
            return

        try:
            from playwright.sync_api import sync_playwright
            from modules import iccid_module
            import importlib
            from core import Opera
            if not getattr(sys, 'frozen', False):
                importlib.reload(Opera)

            with sync_playwright() as playwright:
                sonuc = Opera.run(playwright, tckn, dt, iccid, progress=progress, options=run_opts)

            if task.get('stop_requested'):
                task['status'] = 'stopped'
                task['message'] = 'Aktivasyon kullanıcı tarafından durduruldu.'
            elif sonuc == 'ICCID_IN_USE':
                iccid_module.mark_iccid_dirty_in_cache(iccid)
                task.setdefault('dirty_iccids', []).append(iccid)
                task['status'] = 'failed'
                task['message'] = f'ICCID kullanımda: {iccid}. Listeden başka bir ICCID seçip tekrar deneyin.'
                rec = {
                    'msisdn': run_opts.get('msisdn') or iccid, 'iccid': iccid, 'tckn': tckn, 'dt': dt,
                    'pos_pre': run_opts.get('pos_pre') or '-', 'profile': _format_profile_label(run_opts),
                    'opera_user': run_opts.get('opera_user') or '61044774',
                    'status': 'failed', 'error': 'ICCID kullanımda',
                    'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                }
                task.setdefault('summary_items', []).append(rec)
                append_history(rec)
            else:
                iccid_module.mark_iccid_dirty_in_cache(iccid)
                task.setdefault('dirty_iccids', []).append(iccid)
                task['status'] = 'completed'
                task['progress'] = 100
                task['message'] = 'Opera MTS aktivasyonu başarıyla tamamlandı.'
                rec = {
                    'msisdn': run_opts.get('msisdn') or iccid, 'iccid': iccid, 'tckn': tckn, 'dt': dt,
                    'pos_pre': run_opts.get('pos_pre') or '-', 'profile': _format_profile_label(run_opts),
                    'opera_user': run_opts.get('opera_user') or '61044774',
                    'status': 'completed', 'error': '',
                    'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                }
                task.setdefault('summary_items', []).append(rec)
                append_history(rec)
                _log_opera_activity(run_opts.get('msisdn') or iccid, run_opts.get('pos_pre') or 'Pos', tckn, dt, run_opts)
                try:
                    from modules import reservation_module
                    u_cred = _cfg.get_user_credentials() or {}
                    reservation_module.lock_lines(
                        [run_opts.get('msisdn') or iccid],
                        user_name=u_cred.get('name') or u_cred.get('sicil') or 'Operatör',
                        user_sicil=u_cred.get('sicil') or '',
                        note='Opera Aktivasyon',
                        hours=8,
                        source='opera_activation',
                    )
                except Exception:
                    pass
                try:
                    from modules import notification_module
                    notification_module.push_notification(
                        title="Opera Aktivasyonu Tamamlandı",
                        message=f"{run_opts.get('msisdn') or iccid} hattı başarıyla aktive edildi.",
                        level="success",
                        link="/opera",
                    )
                except Exception:
                    pass
            _log(task_id, task['message'])

        except Exception as e:
            if task.get('stop_requested'):
                task['status'] = 'stopped'
                task['message'] = 'Aktivasyon kullanıcı tarafından durduruldu.'
                _log(task_id, task['message'])
            else:
                task['status'] = 'failed'
                # Playwright hata mesajları çok uzun olabiliyor; ilk satırı özet olarak göster
                ozet = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
                task['message'] = f'Aktivasyon hatası: {ozet}'
                rec = {
                    'msisdn': run_opts.get('msisdn') or iccid, 'iccid': iccid, 'tckn': tckn, 'dt': dt,
                    'pos_pre': run_opts.get('pos_pre') or '-', 'profile': _format_profile_label(run_opts),
                    'opera_user': run_opts.get('opera_user') or '61044774',
                    'status': 'failed', 'error': ozet,
                    'completed_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                }
                task.setdefault('summary_items', []).append(rec)
                append_history(rec)
                try:
                    from modules import notification_module
                    notification_module.push_notification(
                        title="Opera Aktivasyon Hatası",
                        message=f"{run_opts.get('msisdn') or iccid}: {ozet}",
                        level="error",
                        link="/opera",
                    )
                except Exception:
                    pass
                _log(task_id, f"HATA: {e}")
                print(f"[OPERA HATA] Görev {task_id}: {e}")
        finally:
            task['_page'] = None
            task['completed_at'] = datetime.now().isoformat()


def stop_activation(task_id, line_index=None):
    """Çalışmakta olan Opera aktivasyonunu (tümünü veya belirli bir hattı) anında durdurur."""
    task = tasks.get(task_id)
    if not task:
        return {'success': False, 'error': 'Görev bulunamadı.'}
    if task.get('status') != 'running':
        return {'success': False, 'error': 'Görev zaten tamamlanmış veya durdurulmuş.'}

    if line_index is not None:
        try:
            idx = int(line_index)
        except Exception:
            return {'success': False, 'error': 'Geçersiz hat indeksi.'}
        task.setdefault('_line_stops', {})[idx] = True
        states = task.get('line_states') or []
        msisdn_lbl = states[idx].get('msisdn', f'#{idx + 1}') if 0 <= idx < len(states) else f'#{idx + 1}'
        if 0 <= idx < len(states) and states[idx].get('status') in ('queued', 'running'):
            states[idx]['status'] = 'stopped'
            states[idx]['message'] = 'Kullanıcı tarafından durduruldu'
        _log(task_id, f"[{msisdn_lbl}] Tekil durdurma isteği alındı, tarayıcısı kapatılıyor...")
        page_obj = (task.get('_pages') or {}).get(idx)
        if page_obj is not None:
            try:
                loop = page_obj._impl_obj._loop
                asyncio.run_coroutine_threadsafe(page_obj._impl_obj.close(), loop)
            except Exception as e:
                print(f"[OPERA SINGLE STOP UYARI] {e}")
        return {'success': True, 'message': f'{msisdn_lbl} durduruldu.'}

    task['stop_requested'] = True
    _log(task_id, "Durdurma isteği alındı, aktif tarayıcılar kapatılıyor...")
    pages_to_close = []
    if isinstance(task.get('_pages'), dict) and task['_pages']:
        pages_to_close.extend(list(task['_pages'].values()))
    elif task.get('_page') is not None:
        pages_to_close.append(task.get('_page'))
    for page_obj in pages_to_close:
        try:
            loop = page_obj._impl_obj._loop
            asyncio.run_coroutine_threadsafe(page_obj._impl_obj.close(), loop)
        except Exception as e:
            print(f"[OPERA STOP UYARI] {e}")
    return {'success': True, 'message': 'Aktivasyon durduruldu.'}


def take_task_screenshot(task_id, line_index=None):
    """Çalışmakta olan Opera aktivasyonundan (tümü veya belirli bir hattan) anlık ekran görüntüsü alır."""
    task = tasks.get(task_id)
    if not task:
        return {'success': False, 'error': 'Görev bulunamadı.'}

    msisdn_lbl = ''
    idx = None
    if line_index is not None:
        try:
            idx = int(line_index)
        except Exception:
            return {'success': False, 'error': 'Geçersiz hat indeksi.'}
        states = task.get('line_states') or []
        if 0 <= idx < len(states):
            msisdn_lbl = str(states[idx].get('msisdn') or '')
        page_obj = (task.get('_pages') or {}).get(idx)
        if page_obj is None:
            # Hat bitmişse varsa önceki ekran görüntüsünü dön
            if 0 <= idx < len(states) and states[idx].get('screenshot_url'):
                return {'success': True, 'screenshot_url': states[idx]['screenshot_url'], 'msisdn': msisdn_lbl}
            return {'success': False, 'error': f'{msisdn_lbl or "Bu hat"} için şu an aktif bir tarayıcı sayfası yok.'}
    else:
        page_obj = task.get('_page')
        if page_obj is None or task.get('status') != 'running':
            return {'success': False, 'error': 'Aktif bir tarayıcı sayfası bulunamadı.'}

    try:
        from core import config
        shots_dir = os.path.join(config.BUNDLE_DIR, "static", "screenshots")
        os.makedirs(shots_dir, exist_ok=True)
        suffix = f"_{msisdn_lbl}" if msisdn_lbl else ""
        fname = f"opera_snap{suffix}_{int(time.time() * 1000)}.png"
        fpath = os.path.join(shots_dir, fname)

        from playwright.async_api import Page as AsyncPage
        loop = page_obj._impl_obj._loop
        fut = asyncio.run_coroutine_threadsafe(
            AsyncPage(page_obj._impl_obj).screenshot(path=fpath, full_page=True),
            loop
        )
        fut.result(timeout=12)
        shot_url = f"/static/screenshots/{fname}"
        task['screenshot_url'] = shot_url
        if idx is not None:
            states = task.get('line_states') or []
            if 0 <= idx < len(states):
                states[idx]['screenshot_url'] = shot_url
        _log(task_id, f"Anlık ekran görüntüsü alındı ({msisdn_lbl or 'genel'}): {shot_url}")
        return {'success': True, 'screenshot_url': shot_url, 'msisdn': msisdn_lbl}
    except Exception as e:
        return {'success': False, 'error': f'Ekran görüntüsü alınamadı: {e}'}


def get_task_status(task_id, log_offset=0):
    """
    Görev durumunu döndürür. log_offset'ten sonraki yeni log satırlarını da verir
    (arayüz her sorguda sadece yeni satırları ekler).
    """
    task = tasks.get(task_id)
    if not task:
        return None
    return {
        'status': task['status'],
        'message': task['message'],
        'progress': task['progress'],
        'line_progress': task.get('line_progress', task['progress']),
        'logs': task['logs'][log_offset:],
        'log_count': len(task['logs']),
        'screenshot_url': task.get('screenshot_url'),
        'dirty_iccids': list(task.get('dirty_iccids', [])),
        'summary_items': list(task.get('summary_items', [])),
        'line_states': [dict(s) for s in (task.get('line_states') or [])],
        'multi_total': task.get('multi_total'),
        'parallel_workers': task.get('parallel_workers', 1),
    }


def fetch_merns():
    """
    MernsDB'den rastgele test kişisi (TCKN, doğum tarihi, ad, soyad) getirir.
    Not: BSCS DB için kullanılan Oracle Thick Mode (init_oracle_client) aktif olduğunda
    MernsDB login trigger'ı (DBMAIN.DB_LOGIN_TR) Thick Client'ı reddettiği için,
    MernsDB sorgusu izole Thin Mode alt sürecinde çalıştırılır.
    """
    try:
        import subprocess
        import json

        from core import config
        root_dir = config.ROOT_DIR
        cmd = [
            sys.executable,
            "-c",
            "import sys, json; sys.path.insert(0, '.'); from core import db_service; res = db_service.get_Merns(); print('__MERNS_JSON__:' + json.dumps(res, ensure_ascii=False))"
        ]
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"

        proc = subprocess.run(
            cmd,
            cwd=root_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=20
        )

        result = {}
        for line in (proc.stdout or "").splitlines():
            if line.startswith("__MERNS_JSON__:"):
                result = json.loads(line.split("__MERNS_JSON__:", 1)[1])
                break

        if result and result.get('TCKN'):
            return {
                'success': True,
                'data': {
                    'tckn': result.get('TCKN', ''),
                    'dt': result.get('DOĞUM TARİHİ', ''),
                    'ad': result.get('AD', ''),
                    'soyad': result.get('SOYAD', ''),
                },
            }
        err_detail = (proc.stdout or proc.stderr or '').strip()
        return {'success': False, 'error': f'MernsDB veritabanından veri alınamadı. {err_detail}'}
    except Exception as e:
        print(f"[MERNS HATA] {e}")
        return {'success': False, 'error': f'MernsDB bilgileri alınırken hata oluştu: {e}'}


def fetch_merns_batch(count):
    """Tek Thin Mode alt sürecinde ve tek Oracle bağlantısında 'count' adet benzersiz MernsDB kişisi çeker."""
    try:
        import subprocess
        import json

        from core import config
        root_dir = config.ROOT_DIR
        cmd = [
            sys.executable,
            "-c",
            f"import sys, json; sys.path.insert(0, '.'); from core import db_service; res = db_service.get_Merns_batch({int(count)}); print('__MERNS_BATCH_JSON__:' + json.dumps(res, ensure_ascii=False))"
        ]
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"

        proc = subprocess.run(
            cmd,
            cwd=root_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=35
        )

        rows = []
        for line in (proc.stdout or "").splitlines():
            if line.startswith("__MERNS_BATCH_JSON__:"):
                rows = json.loads(line.split("__MERNS_BATCH_JSON__:", 1)[1])
                break

        parsed = []
        for r in rows or []:
            if r and r.get('TCKN'):
                parsed.append({
                    'tckn': r.get('TCKN', ''),
                    'dt': r.get('DOĞUM TARİHİ', ''),
                    'ad': r.get('AD', ''),
                    'soyad': r.get('SOYAD', ''),
                })
        if parsed:
            return {'success': True, 'data': parsed}
        err_detail = (proc.stdout or proc.stderr or '').strip()
        return {'success': False, 'error': f'MernsDB toplu veri alınamadı. {err_detail[:200]}'}
    except Exception as e:
        print(f"[MERNS BATCH HATA] {e}")
        return {'success': False, 'error': f'MernsDB toplu sorgu hatası: {e}'}
