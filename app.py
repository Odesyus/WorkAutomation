# -*- coding: utf-8 -*-
"""
Otomasyon Dashboard — Flask ana uygulaması.
Çalıştırma:  python app.py   ->  http://localhost:5000
"""

import os
import re
import threading
import webbrowser
from datetime import timedelta
from flask import Flask, render_template, request, jsonify, Response, session, redirect, url_for, send_from_directory, send_file

from core import config, db_service
from modules import opera_module, iccid_module, mdm_es_module, auth_module, update_module, ssh_log_module, db_console_module, reservation_module, notification_module, activity_log_module, shared_excel_mirror, auto_scheduler

app = Flask(
    __name__,
    template_folder=os.path.join(config.BUNDLE_DIR, 'templates'),
    static_folder=os.path.join(config.BUNDLE_DIR, 'static')
)
app.secret_key = config.get_secret_key()
app.permanent_session_lifetime = timedelta(days=3650)  # Sınırsız / 10 yıl oturum süresi
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.json.ensure_ascii = False  # Türkçe karakterler JSON'da düzgün görünsün


@app.context_processor
def inject_user():
    return {
        'current_user': session.get('user') or {},
        'phone_bridge_port': config.PHONE_BRIDGE_PORT,
        'server_mode': config.SERVER_MODE,
        'app_version': config.get_app_version_info(),
    }


@app.before_request
def require_login():
    # Statik dosyalar ve oturum rotaları doğrulamadan muaftır
    if request.path.startswith('/static/') or request.path in ['/login', '/api/login']:
        return None

    user = session.get('user')
    if not user:
        # Tek kullanıcılı Windows masaüstü modunda kayıtlı yerel oturumu geri yükle;
        # çok kullanıcılı Linux sunucuda (SERVER_MODE=True) herkes kendi siciliyle giriş yapar.
        if not config.SERVER_MODE and not session.get('logged_out'):
            saved_creds = config.get_user_credentials()
            if saved_creds.get('sicil') and saved_creds.get('name'):
                session.permanent = True
                session['user'] = {
                    'user': saved_creds['sicil'],
                    'name': saved_creds['name']
                }
                return None

        if request.path.startswith('/api/'):
            return fail('Oturum açmanız gerekmektedir.', 401)
        return redirect(url_for('login_page', next=request.path))


def ok(data=None, **extra):
    return jsonify({'success': True, 'data': data, **extra})


def fail(error, code=400):
    return jsonify({'success': False, 'error': error}), code


def body():
    return request.get_json(silent=True) or {}


def _get_tp_users_view():
    from core import ICCID as ICCID_Func
    cached_lines = iccid_module.load_cached_lines()
    users_view = []
    for uid, u in ICCID_Func.load_users().items():
        user_name = str(u.get('Name', '')).strip().lower()
        sicil = str(u.get('User', '')).strip().lower()

        # Bu kullanıcının hatlarını tespit et (İsim veya Sicil eşleşmesi)
        user_lines = []
        for l in cached_lines:
            owner = str(l.get('owner', '')).strip().lower()
            if owner == user_name or (sicil and sicil in owner) or (user_name and user_name in owner):
                user_lines.append(l)

        sanal_count = sum(1 for l in user_lines if 'sanal' in str(l.get('type', '')).lower())
        fiziksel_count = sum(1 for l in user_lines if 'fizik' in str(l.get('type', '')).lower())

        users_view.append({
            'id': uid,
            'name': u['Name'],
            'user': u['User'],
            'has_credentials': bool(u.get('User') and u.get('Password')),
            'total_lines': len(user_lines),
            'sanal_count': sanal_count,
            'fiziksel_count': fiziksel_count,
            'line_summary': f"{len(user_lines)} Data ({sanal_count} Sanal, {fiziksel_count} Fiziksel)" if user_lines else "0 Data",
        })
    return users_view


# ----------------------------- Oturum / Kimlik Doğrulama -----------------------------

@app.route('/login')
def login_page():
    if session.get('user'):
        return redirect(url_for('index'))
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user', None)
    session['logged_out'] = True
    return redirect(url_for('login_page'))


@app.route('/api/login', methods=['POST'])
def api_login():
    d = body()
    username = str(d.get('username', '')).strip()
    password = str(d.get('password', '')).strip()

    if not username or not password:
        return fail('Sicil / Domain ID ve Şifre zorunludur.')

    # TestPortal üzerinden doğrula
    res = auth_module.authenticate_testportal(username, password)
    if not res.get('success'):
        return fail(res.get('error', 'Giriş başarısız. Lütfen bilgilerinizi kontrol ediniz.'))

    # Oturumu başlat (her kullanıcı kendi tarayıcı çerezinde izole kalır)
    full_name = res.get('name') or username
    session.permanent = True
    session.pop('logged_out', None)
    session['user'] = {
        'user': username,
        'name': full_name
    }

    # RAM içi çok kullanıcılı oturum deposuna ekle (Linux SMB ortak alan aktarımı & otomatik kontrol için)
    config.register_session_creds(username, password, full_name)

    if config.SERVER_MODE:
        # Merkezi sunucuda local_config'i başka kullanıcılarla ezme; sadece TestPortal boşsa doldur
        if not config.TESTPORTAL.get('user') or not config.TESTPORTAL.get('password'):
            config.TESTPORTAL['user'] = username
            config.TESTPORTAL['password'] = password
        # Yetkili kullanıcının domain kimliğiyle ortak alana (\\s0002stgc...) arka planda Excel senkronize et
        shared_excel_mirror.trigger_smb_sync_for_user(username, password, full_name)
    else:
        # Yerel Windows modunda tek kullanıcı bilgisini kalıcı kaydet
        config.save_user_session_credentials(username, password, full_name)

    return ok({'name': full_name, 'user': username}, message='Giriş başarılı.')


# ----------------------------- Sayfalar -----------------------------

@app.route('/')
def index():
    return render_template('index.html', active_page='home')


@app.route('/opera')
def opera():
    clean_lines = [
        item for item in iccid_module.load_cached_lines()
        if item.get('status') == 'clean' and item.get('iccid')
    ]
    local_cfg = config.load_local_config()
    default_opera_user = local_cfg.get('default_opera_user', '61044774')
    return render_template(
        'opera.html',
        active_page='opera',
        iccid_list=[item.get('iccid') for item in clean_lines],
        test_lines=clean_lines,
        test_customers=getattr(config, 'TEST_CUSTOMERS', []),
        opera_users=getattr(config, 'OPERA_USERS', {}),
        default_opera_user=default_opera_user,
    )


@app.route('/iccid')
def iccid():
    return render_template(
        'iccid.html',
        active_page='iccid',
        test_lines=iccid_module.load_cached_lines(),
        tp_users=_get_tp_users_view(),
    )


@app.route('/testportal-users')
def testportal_users():
    return render_template(
        'testportal_users.html',
        active_page='tp_users',
        tp_users=_get_tp_users_view(),
    )


@app.route('/mdm-es')
def mdm_es():
    return render_template(
        'mdm_es.html',
        active_page='mdm',
        lines=iccid_module.load_cached_lines(),
    )


@app.route('/settings')
def settings_page():
    local_cfg = config.load_local_config()
    shared_cfg = {
        'bscs_dsn': config.BSCS_DB.get('dsn', ''),
        'cmpdb_dsn': config.CMPDB_DB.get('dsn', ''),
        'merns_dsn': config.MERNS_DB.get('dsn', ''),
        'ssh': config.SSH_CONFIG,
        'urls': config.URLS,
        'mdm_es_user': config.MDM_ES.get('user', 'superadmin'),
        'mdm_es_pass': config.MDM_ES.get('password', 'superadmin'),
    }
    return render_template(
        'settings.html',
        active_page='settings',
        local_cfg=local_cfg,
        shared_cfg=shared_cfg,
        opera_users=getattr(config, 'OPERA_USERS', {}),
    )


@app.route('/activity-log')
def activity_log_page():
    return render_template('activity_log.html', active_page='activity_log')


@app.route('/api/settings/save', methods=['POST'])
def api_settings_save():
    d = body()
    if not isinstance(d, dict):
        return fail('Geçersiz veri formatı.')

    current_cfg = config.load_local_config()

    # DB güncelle
    if 'db' in d and isinstance(d['db'], dict):
        current_cfg.setdefault('db', {})
        for svc in ['bscs', 'cmpdb', 'merns']:
            if svc in d['db'] and isinstance(d['db'][svc], dict):
                current_cfg['db'].setdefault(svc, {})
                current_cfg['db'][svc]['username'] = str(d['db'][svc].get('username', '')).strip()
                current_cfg['db'][svc]['password'] = str(d['db'][svc].get('password', '')).strip()

    # TestPortal güncelle
    if 'testportal' in d and isinstance(d['testportal'], dict):
        current_cfg.setdefault('testportal', {})
        current_cfg['testportal']['user'] = str(d['testportal'].get('user', '')).strip()
        current_cfg['testportal']['password'] = str(d['testportal'].get('password', '')).strip()

    # Opera varsayılan kullanıcısı
    if 'default_opera_user' in d:
        current_cfg['default_opera_user'] = str(d['default_opera_user']).strip()

    ok_saved = config.save_local_config(current_cfg)
    if ok_saved:
        return ok(current_cfg, message='Bireysel ayarlarınız başarıyla kaydedildi.')
    return fail('Ayarlar kaydedilirken bir hata oluştu.')


# ----------------------------- Opera API -----------------------------

@app.route('/api/opera/resolve-line', methods=['POST'])
def api_opera_resolve_line():
    """Manuel eklenen ICCID veya MSISDN için hat bilgilerini (önce önbellek, sonra BSCS DB) çözer."""
    d = body()
    raw_val = re.sub(r'\D', '', str(d.get('value', '')).strip())
    if not raw_val:
        return fail('Lütfen geçerli bir ICCID (19-20 hane) veya MSISDN (5xx...) girin.')

    is_iccid = 19 <= len(raw_val) <= 20
    is_msisdn = 10 <= len(raw_val) <= 12
    if not is_iccid and not is_msisdn:
        return fail('Geçersiz format. 10-12 haneli MSISDN (5xx...) veya 19-20 haneli ICCID girin.')

    # MSISDN normalize (10 hane: 5xxxxxxxxx)
    norm_msisdn = raw_val
    if is_msisdn:
        if len(raw_val) == 12 and raw_val.startswith('90'):
            norm_msisdn = raw_val[2:]
        elif len(raw_val) == 11 and raw_val.startswith('0'):
            norm_msisdn = raw_val[1:]

    # 1. Önce yerel Data Kontrol önbelleğine bak (anında)
    for item in iccid_module.load_cached_lines():
        it_iccid = str(item.get('iccid', '')).strip()
        it_msisdn = re.sub(r'\D', '', str(item.get('msisdn', '')).strip())
        if it_msisdn.startswith('90') and len(it_msisdn) == 12:
            it_msisdn_norm = it_msisdn[2:]
        else:
            it_msisdn_norm = it_msisdn

        if (is_iccid and it_iccid == raw_val) or (is_msisdn and it_msisdn_norm == norm_msisdn and it_iccid):
            return ok({
                'iccid': it_iccid,
                'msisdn': str(item.get('msisdn') or it_iccid).strip(),
                'imsi': str(item.get('imsi') or '').strip(),
                'pos_pre': item.get('pos_pre') or 'Pos',
                'owner': item.get('owner') or 'Havuz',
                'source': 'cache',
            })

    # 2. BSCS DB'den (eu_rim.iccid_inv) sorgula
    from core import db_service
    if is_msisdn:
        res = db_service.get_line_info_from_bscs(msisdn=norm_msisdn)
        if not res.get('success'):
            return fail(res.get('error', 'BSCS DB üzerinden ICCID bulunamadı.'), 404)
        return ok({
            'iccid': res['iccid'],
            'msisdn': res['msisdn'] or norm_msisdn,
            'imsi': res.get('imsi', ''),
            'pos_pre': res.get('pos_pre') or '',
            'nmu_code': res.get('nmu_code') or '',
            'owner': 'BSCS',
            'source': 'bscs',
        })
    else:
        # Doğrudan ICCID girilmiş: BSCS'ten MSISDN/Pos-Pre varsa zenginleştir, yoksa manuel ICCID olarak ekle
        res = db_service.get_line_info_from_bscs(iccid=raw_val)
        if res.get('success'):
            return ok({
                'iccid': res['iccid'] or raw_val,
                'msisdn': res['msisdn'] or raw_val,
                'imsi': res.get('imsi', ''),
                'pos_pre': res.get('pos_pre') or '',
                'nmu_code': res.get('nmu_code') or '',
                'owner': 'BSCS',
                'source': 'bscs',
            })
        return ok({
            'iccid': raw_val,
            'msisdn': raw_val,
            'imsi': '',
            'pos_pre': '',
            'owner': 'Manuel',
            'source': 'manual',
        })


@app.route('/api/opera/fetch-merns', methods=['POST'])
def api_opera_fetch_merns():
    result = opera_module.fetch_merns()
    if result['success']:
        return ok(result['data'])
    return fail(result['error'], 500)


@app.route('/api/opera/start', methods=['POST'])
def api_opera_start():
    d = body()
    tckn = str(d.get('tckn', '')).strip()
    dt = str(d.get('dt', '')).strip()
    iccid_no = str(d.get('iccid', '')).strip()
    raw_opts = d.get('options') or {}
    nr = bool(raw_opts.get('nr', False))
    volte = bool(raw_opts.get('volte', True if not raw_opts else False)) or nr
    vowifi = bool(raw_opts.get('vowifi', True if not raw_opts else False))
    lte = bool(raw_opts.get('lte', True if not raw_opts else False)) or nr or volte or vowifi
    wcdma = bool(raw_opts.get('wcdma', True if not raw_opts else False)) or lte
    gsm = bool(raw_opts.get('gsm', True if not raw_opts else False)) or wcdma
    options = {
        'gsm': gsm,
        'wcdma': wcdma,
        'lte': lte,
        'nr': nr,
        'volte': volte,
        'vowifi': vowifi,
        'hearing_impaired': bool(raw_opts.get('hearing_impaired', False)),
    }
    opera_user = str(d.get('opera_user', '')).strip()
    if opera_user:
        options['opera_user'] = opera_user
    pos_pre = str(d.get('pos_pre', '')).strip()
    if pos_pre:
        options['pos_pre'] = pos_pre

    if not tckn or not dt:
        merns_res = opera_module.fetch_merns()
        if not merns_res.get('success'):
            return fail(f"MernsDB'den otomatik TCKN çekilemedi: {merns_res.get('error', '')}", 500)
        tckn = str(merns_res['data'].get('tckn', '')).strip()
        dt = str(merns_res['data'].get('dt', '')).strip()

    if not re.fullmatch(r'\d{11}', tckn):
        return fail('TCKN 11 haneli rakam olmalı.')
    if not re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}', dt):
        return fail('Doğum tarihi GG/AA/YYYY formatında olmalı.')
    if not re.fullmatch(r'\d{19,20}', iccid_no):
        return fail('ICCID 19-20 haneli rakam olmalı.')

    cur_name, cur_sicil = _get_active_operator()
    options['operator_name'] = cur_name
    options['operator_sicil'] = cur_sicil
    task_id = opera_module.start_activation(tckn, dt, iccid_no, options=options)
    return ok({'task_id': task_id, 'tckn': tckn, 'dt': dt}, message='Aktivasyon başlatıldı.')


@app.route('/api/opera/start-multi', methods=['POST'])
def api_opera_start_multi():
    d = body()
    items = d.get('items') or []
    if not isinstance(items, list) or len(items) == 0:
        return fail('En az bir adet ICCID seçmelisiniz.')

    valid_items = []
    for it in items:
        iccid_no = str(it.get('iccid', '')).strip()
        if re.fullmatch(r'\d{19,20}', iccid_no):
            valid_items.append({
                'iccid': iccid_no,
                'msisdn': str(it.get('msisdn', '')).strip(),
                'pos_pre': str(it.get('pos_pre', '')).strip(),
                'owner': str(it.get('owner', '')).strip(),
            })

    if not valid_items:
        return fail('Geçerli formatta (19-20 haneli) ICCID bulunamadı.')

    raw_opts = d.get('options') or {}
    nr = bool(raw_opts.get('nr', False))
    volte = bool(raw_opts.get('volte', True if not raw_opts else False)) or nr
    vowifi = bool(raw_opts.get('vowifi', True if not raw_opts else False))
    lte = bool(raw_opts.get('lte', True if not raw_opts else False)) or nr or volte or vowifi
    wcdma = bool(raw_opts.get('wcdma', True if not raw_opts else False)) or lte
    gsm = bool(raw_opts.get('gsm', True if not raw_opts else False)) or wcdma
    options = {
        'gsm': gsm,
        'wcdma': wcdma,
        'lte': lte,
        'nr': nr,
        'volte': volte,
        'vowifi': vowifi,
        'hearing_impaired': bool(raw_opts.get('hearing_impaired', False)),
    }
    opera_user = str(d.get('opera_user', '')).strip()
    if opera_user:
        options['opera_user'] = opera_user
    pos_pre = str(d.get('pos_pre', '')).strip()
    if pos_pre:
        options['pos_pre'] = pos_pre

    cur_name, cur_sicil = _get_active_operator()
    options['operator_name'] = cur_name
    options['operator_sicil'] = cur_sicil
    task_id = opera_module.start_multi_activation(valid_items, options=options)
    return ok({'task_id': task_id, 'count': len(valid_items)}, message=f'{len(valid_items)} hat için çoklu aktivasyon başlatıldı.')


@app.route('/api/opera/status/<task_id>')
def api_opera_status(task_id):
    offset = request.args.get('offset', 0, type=int)
    status = opera_module.get_task_status(task_id, offset)
    if not status:
        return fail('Görev bulunamadı.', 404)
    return ok(status)


@app.route('/api/opera/stop/<task_id>', methods=['POST'])
def api_opera_stop(task_id):
    d = body()
    line_index = d.get('line_index') if isinstance(d, dict) else None
    result = opera_module.stop_activation(task_id, line_index=line_index)
    if result['success']:
        return ok(None, message=result['message'])
    return fail(result['error'])


@app.route('/api/opera/screenshot/<task_id>', methods=['POST'])
def api_opera_screenshot(task_id):
    d = body()
    line_index = d.get('line_index') if isinstance(d, dict) else None
    result = opera_module.take_task_screenshot(task_id, line_index=line_index)
    if result['success']:
        return ok({'screenshot_url': result['screenshot_url'], 'msisdn': result.get('msisdn', '')})
    return fail(result['error'])


@app.route('/api/opera/history', methods=['GET'])
def api_opera_history():
    return ok(opera_module.load_history())


@app.route('/api/opera/history', methods=['DELETE'])
def api_opera_history_clear():
    opera_module.clear_history()
    return ok({'cleared': True}, message='Aktivasyon geçmişi temizlendi.')


# ----------------------------- ICCID & User API -----------------------------

@app.route('/api/users', methods=['GET'])
def api_users_list():
    return ok(_get_tp_users_view())


@app.route('/api/users', methods=['POST'])
def api_users_add():
    from core import ICCID as ICCID_Func
    d = body()
    domain_user = str(d.get('user', '')).strip()
    password = str(d.get('password', '')).strip()
    name = str(d.get('name', '')).strip()

    if not domain_user or not password:
        return fail('Domain ID (Sicil No) ve Şifre alanları zorunludur.')

    # Kullanıcı adı girilmediyse TestPortal üzerinden doğrula ve tam adı çek
    if not name:
        auth_res = auth_module.authenticate_testportal(domain_user, password)
        if not auth_res.get('success'):
            return fail(auth_res.get('error', 'TestPortal girişi doğrulanamadı. Sicil veya şifre hatalı.'))
        name = auth_res.get('name') or domain_user

    new_item = ICCID_Func.add_user(name, domain_user, password)
    new_user_id = new_item['id']

    # Yeni eklenen kullanıcının TestPortal'daki datalarını doğrudan çek ve kaydet
    fetch_res = iccid_module.fetch_iccids(user_ids=[new_user_id])
    data_count = len(fetch_res.get('data', [])) if fetch_res.get('success') else 0

    return ok(
        _get_tp_users_view(),
        message=f"{name} başarıyla eklendi ve TestPortal'daki {data_count} datası çekilip kaydedildi."
    )


@app.route('/api/users/<int:user_id>/password', methods=['PUT', 'POST'])
def api_users_update_password(user_id):
    from core import ICCID as ICCID_Func
    d = body()
    new_password = str(d.get('password', '')).strip()
    if not new_password:
        return fail('Yeni şifre alanı boş olamaz.')

    users_map = ICCID_Func.load_users()
    target_user = users_map.get(int(user_id))
    if not target_user:
        return fail('Kullanıcı bulunamadı.', 404)

    # TestPortal üzerinden yeni şifreyi doğrula
    auth_res = auth_module.authenticate_testportal(target_user['User'], new_password)
    if not auth_res.get('success'):
        return fail(auth_res.get('error', 'Yeni şifre ile TestPortal girişi doğrulanamadı. Lütfen şifreyi kontrol edin.'))

    ICCID_Func.update_user_password(user_id, new_password)

    # Eğer güncellenen kullanıcı yerel oturumdaki kullanıcıysa local_config'i de senkronize et
    local_cfg = config.load_local_config()
    if str(local_cfg.get('testportal', {}).get('user', '')).strip() == str(target_user['User']).strip():
        local_cfg.setdefault('testportal', {})['password'] = new_password
        config.save_local_config(local_cfg)

    return ok(
        _get_tp_users_view(),
        message=f"{target_user['Name']} ({target_user['User']}) kullanıcısının şifresi TestPortal'da doğrulandı ve başarıyla güncellendi."
    )


@app.route('/api/users/<int:user_id>', methods=['DELETE'])
def api_users_delete(user_id):
    from core import ICCID as ICCID_Func
    users_map = ICCID_Func.load_users()
    owner_name = users_map.get(int(user_id), {}).get('Name')
    deleted = ICCID_Func.delete_user(user_id)
    if not deleted:
        return fail('Kullanıcı bulunamadı.', 404)
    if owner_name:
        iccid_module.remove_owner_lines_from_cache(owner_name)
    return ok(_get_tp_users_view(), message='Kullanıcı silindi.')


@app.route('/api/iccid/list')
def api_iccid_list():
    return ok(iccid_module.load_cached_lines())


@app.route('/api/iccid/fetch', methods=['POST'])
def api_iccid_fetch():
    d = body()
    user_ids = d.get('user_ids', d.get('user_id', 'all'))
    result = iccid_module.fetch_iccids(user_ids=user_ids)
    if result['success']:
        return ok(result['data'], all_lines=result.get('all_lines', result['data']))
    return fail(result['error'], 500)


@app.route('/api/iccid/check', methods=['POST'])
def api_iccid_check():
    msisdn = str(body().get('msisdn', '')).strip()
    if not msisdn:
        return fail('MSISDN gerekli.')
    result = iccid_module.check_iccid_status(msisdn)
    if result['success']:
        return ok(result['data'])
    return fail(result['error'], 500)


@app.route('/api/iccid/check-batch', methods=['POST'])
def api_iccid_check_batch():
    d = body()
    msisdns = d.get('msisdns', [])
    if isinstance(msisdns, str):
        msisdns = [msisdns]
    concurrency = int(d.get('concurrency', 10) or 10)
    result = iccid_module.check_iccids_batch(msisdns, concurrency=concurrency)
    if result['success']:
        return ok(result['data'])
    return fail(result['error'], 500)


@app.route('/api/iccid/clean', methods=['POST'])
def api_iccid_clean():
    d = body()
    msisdns = d.get('msisdns', [])
    if isinstance(msisdns, str):
        msisdns = [msisdns]
    result = iccid_module.clean_iccids(msisdns)
    if result['success']:
        # Başarıyla temizliğe gönderilen hatların rezervasyon kilidini serbest bırak
        cleaned_list = (result.get('data') or {}).get('cleaned') or []
        if cleaned_list:
            try:
                reservation_module.unlock_lines(cleaned_list)
            except Exception:
                pass
            _audit_msisdns(
                'cleaning',
                'Temizliğe Gönderildi',
                [{'msisdn': str(m).strip(), 'detail': 'TestPortal temizlik talebi'} for m in cleaned_list],
                'warning',
            )
        return ok(result['data'])
    return fail(result['error'], 500)


# ----------------------------- Ekip Hat Rezervasyonu (Firebase) -----------------------------

def _get_active_operator():
    u = session.get('user') or {}
    saved = config.get_user_credentials() or {}
    name = str(u.get('name') or saved.get('name') or u.get('user') or saved.get('sicil') or 'Operatör').strip()
    sicil = str(u.get('user') or u.get('sicil') or saved.get('sicil') or '').strip()
    return name, sicil


def _audit(category: str, action: str, detail: str = '', status: str = 'info', msisdn: str = ''):
    try:
        cur_name, cur_sicil = _get_active_operator()
        activity_log_module.log_activity(
            user_name=cur_name,
            user_sicil=cur_sicil,
            category=category,
            action=action,
            detail=detail,
            status=status,
            msisdn=msisdn,
        )
    except Exception:
        pass


def _audit_msisdns(category: str, action: str, records: list, status: str = 'info'):
    try:
        cur_name, cur_sicil = _get_active_operator()
        activity_log_module.log_msisdn_activities(
            user_name=cur_name,
            user_sicil=cur_sicil,
            category=category,
            action=action,
            records=records,
            status=status,
        )
    except Exception:
        pass


@app.route('/api/reservations/list', methods=['POST'])
def api_reservations_list():
    d = body()
    cached = iccid_module.load_cached_lines()
    meta_by_msisdn = {str(x.get('msisdn', '')).strip(): x for x in cached if x.get('msisdn')}
    msisdns = d.get('msisdns')
    if not msisdns:
        msisdns = list(meta_by_msisdn.keys())
    force = bool(d.get('force', False))
    locks_map = reservation_module.map_locks_for_msisdns(msisdns, force_refresh=force)
    cur_name, cur_sicil = _get_active_operator()
    cur_name_low = cur_name.lower()

    items = []
    for m, info in locks_map.items():
        meta = meta_by_msisdn.get(str(m), {})
        lk_sicil = str(info.get('user_sicil') or '').strip()
        lk_name = str(info.get('user_name') or '').strip()
        is_mine = bool((cur_sicil and lk_sicil and cur_sicil == lk_sicil) or (cur_name_low and lk_name.lower() == cur_name_low))
        items.append({
            'msisdn': m,
            'imsi': meta.get('imsi', ''),
            'iccid': meta.get('iccid', ''),
            'pos_pre': meta.get('pos_pre', '-'),
            'type': meta.get('type', '-'),
            'owner': meta.get('owner', ''),
            'user_name': lk_name,
            'user_sicil': lk_sicil,
            'note': info.get('note', ''),
            'locked_at': info.get('locked_at', ''),
            'expires_at': info.get('expires_at', ''),
            'is_mine': is_mine,
        })
    items.sort(key=lambda x: (not x['is_mine'], x.get('locked_at', '')), reverse=False)
    return ok({'locks': locks_map, 'items': items, 'current_user': {'name': cur_name, 'sicil': cur_sicil}})


@app.route('/api/reservations/lock', methods=['POST'])
def api_reservations_lock():
    d = body()
    msisdns = d.get('msisdns', [])
    if isinstance(msisdns, str):
        msisdns = [msisdns]
    note = str(d.get('note', '')).strip()
    hours = int(d.get('hours', 8) or 8)
    cur_name, cur_sicil = _get_active_operator()
    res = reservation_module.lock_lines(
        msisdns=msisdns,
        user_name=cur_name,
        user_sicil=cur_sicil,
        note=note,
        hours=hours,
        source='manual',
    )
    if not res.get('success'):
        return fail(res.get('error', 'Hat kilitlenemedi.'))
    _audit_msisdns(
        'lock',
        'Kullanıma Alındı',
        [{'msisdn': str(m).strip(), 'detail': f"Not: {note}" if note else f"{hours} saat"} for m in msisdns],
        'info',
    )
    return ok(res, message=f"{res['count']} hat sizin adınıza rezerve edildi.")


@app.route('/api/reservations/unlock', methods=['POST'])
def api_reservations_unlock():
    d = body()
    msisdns = d.get('msisdns', [])
    if isinstance(msisdns, str):
        msisdns = [msisdns]
    res = reservation_module.unlock_lines(msisdns)
    if not res.get('success'):
        return fail(res.get('error', 'Kilit kaldırılamadı.'))
    _audit_msisdns(
        'lock',
        'Serbest Bırakıldı',
        [{'msisdn': str(m).strip(), 'detail': 'Kilit kaldırıldı'} for m in msisdns],
        'info',
    )
    return ok(res, message=f"{res['count']} hat serbest bırakıldı.")


@app.route('/api/reservations/check', methods=['POST'])
def api_reservations_check():
    d = body()
    msisdns = d.get('msisdns', [])
    if isinstance(msisdns, str):
        msisdns = [msisdns]
    cur_name, cur_sicil = _get_active_operator()
    conflicts = reservation_module.check_conflicts(
        msisdns, current_user_sicil=cur_sicil, current_user_name=cur_name
    )
    return ok({'conflicts': conflicts})


# ----------------------------- MDM/ES API (taslak) -----------------------------

@app.route('/api/mdm/fetch-imsi', methods=['POST'])
def api_mdm_fetch_imsi():
    msisdn = str(body().get('msisdn', '')).strip()
    if not re.fullmatch(r'\d{10}', msisdn):
        return fail('MSISDN 10 haneli olmalı (ör. 5012634460).')
    result = db_service.get_imsi_by_msisdn(msisdn)
    if result['success']:
        return ok({'imsi': result['imsi']})
    return fail(result['error'], 500)


@app.route('/api/mdm/register', methods=['POST'])
def api_mdm_register():
    d = body()
    imei = str(d.get('imei', '')).strip()
    imsi = str(d.get('imsi', '')).strip()
    msisdn = str(d.get('msisdn', '')).strip()
    target = str(d.get('target', 'both')).strip()
    manufacturer = str(d.get('manufacturer', '')).strip() or None
    model = str(d.get('model', '')).strip() or None
    if not (imei and imsi and msisdn):
        return fail('IMEI, IMSI ve MSISDN alanlarının hepsi gerekli.')
    result = mdm_es_module.register_device(
        imei=imei,
        imsi=imsi,
        msisdn=msisdn,
        target=target,
        manufacturer=manufacturer,
        model=model
    )
    _audit('mdm', f"MDM/ES Kayıt ({target.upper()})", f"IMEI: {imei}", 'success', msisdn=msisdn)
    return ok({'task_id': result['task_id']}, message=result['message'])


@app.route('/api/mdm/status/<task_id>')
def api_mdm_status(task_id):
    task = mdm_es_module.get_task_status(task_id)
    if not task:
        return fail('Görev bulunamadı.', 404)
    has_screen = bool(task.get('_page'))
    return ok({
        'status': task['status'],
        'message': task['message'],
        'progress': task['progress'],
        'has_screen': has_screen
    })


@app.route('/api/mdm/screen/<task_id>')
def api_mdm_screen(task_id):
    img_bytes = mdm_es_module.get_task_screenshot(task_id)
    if not img_bytes:
        return ('', 204)
    return Response(img_bytes, mimetype='image/jpeg', headers={
        'Cache-Control': 'no-cache, no-store, must-revalidate',
        'Pragma': 'no-cache',
        'Expires': '0'
    })


@app.route('/api/mdm/click/<task_id>', methods=['POST'])
def api_mdm_click(task_id):
    d = body()
    x = d.get('x')
    y = d.get('y')
    if x is None or y is None:
        return fail('x ve y koordinatları gerekli.')
    success = mdm_es_module.click_task_screen(task_id, x, y)
    return ok({'clicked': success})


# ----------------------------- Sistem & Güncelleme API -----------------------------

@app.route('/api/system/version', methods=['GET'])
def api_system_version():
    return ok({'version': update_module.get_current_version_info()})


@app.route('/api/system/check-update', methods=['POST'])
def api_system_check_update():
    res = update_module.check_for_updates()
    if res.get('error'):
        return fail(res['error'], 500)
    return ok(res)


@app.route('/api/system/apply-update', methods=['POST'])
def api_system_apply_update():
    res = update_module.apply_update()
    if not res.get('success'):
        return fail(res.get('error', 'Güncelleme uygulanamadı.'), 500)
    return ok(res, message=res.get('message', 'Güncelleme tamamlandı.'))


# ----------------------------- Web SSH / Canlı Log İzleyici -----------------------------

@app.route('/ssh-logs')
def ssh_logs_page():
    systems = ssh_log_module.get_public_systems()
    return render_template('ssh_logs.html', active_page='ssh_logs', systems=systems)


@app.route('/api/ssh/systems', methods=['GET'])
def api_ssh_systems():
    return ok(ssh_log_module.get_public_systems())


@app.route('/api/ssh/systems', methods=['POST'])
def api_ssh_upsert_system():
    res = ssh_log_module.upsert_system(body())
    if not res.get('success'):
        return fail(res.get('error', 'Sistem kaydedilemedi.'))
    return ok(res, message='SSH sistemi kaydedildi.')


@app.route('/api/ssh/systems/<system_id>', methods=['DELETE'])
def api_ssh_delete_system(system_id):
    res = ssh_log_module.delete_system(system_id)
    if not res.get('success'):
        return fail(res.get('error', 'Sistem silinemedi.'), 404)
    return ok(res, message='SSH sistemi silindi.')


@app.route('/api/ssh/systems/<system_id>/actions', methods=['POST'])
def api_ssh_upsert_action(system_id):
    res = ssh_log_module.upsert_action(system_id, body())
    if not res.get('success'):
        return fail(res.get('error', 'Sorgu kaydedilemedi.'))
    return ok(res, message='SSH sorgusu kaydedildi.')


@app.route('/api/ssh/systems/<system_id>/actions/<action_id>', methods=['DELETE'])
def api_ssh_delete_action(system_id, action_id):
    res = ssh_log_module.delete_action(system_id, action_id)
    if not res.get('success'):
        return fail(res.get('error', 'Sorgu silinemedi.'), 404)
    return ok(res, message='SSH sorgusu silindi.')


@app.route('/api/ssh/start', methods=['POST'])
def api_ssh_start():
    d = body()
    system_id = str(d.get('system_id', '')).strip()
    action_id = str(d.get('action_id', '')).strip()
    filter_text = str(d.get('filter_text', '')).strip()
    custom_user = str(d.get('custom_user', '')).strip()
    custom_pass = str(d.get('custom_pass', '')).strip()
    custom_host = str(d.get('custom_host', '')).strip()
    custom_port = d.get('custom_port')
    res = ssh_log_module.start_session(
        system_id=system_id,
        action_id=action_id,
        filter_text=filter_text,
        custom_user=custom_user,
        custom_pass=custom_pass,
        custom_host=custom_host,
        custom_port=custom_port
    )
    if not res.get('success'):
        return fail(res.get('error', 'SSH oturumu başlatılamadı.'))
    return ok(res, message='SSH log oturumu başlatıldı.')


@app.route('/api/ssh/send/<session_id>', methods=['POST'])
def api_ssh_send(session_id):
    d = body()
    res = ssh_log_module.send_to_session(
        session_id=session_id,
        command_text=str(d.get('command_text', '')),
        system_id=str(d.get('system_id', '')).strip(),
        action_id=str(d.get('action_id', '')).strip(),
        filter_text=str(d.get('filter_text', '')).strip(),
    )
    if not res.get('success'):
        return fail(res.get('error', 'Komut gönderilemedi.'))
    return ok(res, message='Komut aktif oturuma gönderildi.')


@app.route('/api/ssh/ctrl-c/<session_id>', methods=['POST'])
def api_ssh_ctrl_c(session_id):
    res = ssh_log_module.send_ctrl_c(session_id)
    if not res.get('success'):
        return fail(res.get('error', 'Ctrl+C gönderilemedi.'))
    return ok(res, message='Ctrl+C gönderildi.')


@app.route('/api/ssh/poll/<session_id>', methods=['GET'])
def api_ssh_poll(session_id):
    offset = request.args.get('offset', 0, type=int)
    res = ssh_log_module.poll_session(session_id, offset=offset)
    if res is None:
        return fail('Oturum bulunamadı veya süresi doldu.', 404)
    return ok(res)


@app.route('/api/ssh/stop/<session_id>', methods=['POST'])
def api_ssh_stop(session_id):
    ssh_log_module.stop_session(session_id)
    return ok({'stopped': True}, message='SSH oturumu durduruldu.')


@app.route('/api/ssh/download/<session_id>', methods=['GET'])
def api_ssh_download(session_id):
    filename, content = ssh_log_module.export_session_log(session_id)
    if content is None:
        return fail('İndirilecek oturum bulunamadı.', 404)
    return Response(
        content.encode('utf-8'),
        mimetype='text/plain; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


@app.route('/api/ssh/import/discover', methods=['GET'])
def api_ssh_import_discover():
    return ok(ssh_log_module.discover_ssh_sessions())


@app.route('/api/ssh/import/parse-xml', methods=['POST'])
def api_ssh_import_parse_xml():
    f = request.files.get('file')
    if not f or not f.filename:
        return fail('Lütfen bir SecureCRT .xml dosyası seçin.')
    res = ssh_log_module.parse_securecrt_xml_bytes(f.read(), filename=f.filename)
    if res.get('success'):
        return ok(res)
    return fail(res.get('error', 'XML dosyası okunamadı.'))


@app.route('/api/ssh/import/apply', methods=['POST'])
def api_ssh_import_apply():
    d = body()
    items = d.get('items', [])
    res = ssh_log_module.import_ssh_sessions(items)
    if not res.get('success'):
        return fail(res.get('error', 'SSH oturumları içe aktarılamadı.'))
    return ok(res, message=f"{res['added']} adet SSH oturumu içe aktarıldı.")


# ----------------------------- Web DB Sorgu & Yönetim Merkezi -----------------------------

@app.route('/db-console')
def db_console_page():
    profiles = db_console_module.get_public_profiles()
    return render_template('db_console.html', active_page='db_console', profiles=profiles)


@app.route('/api/db/profiles', methods=['GET'])
def api_db_profiles():
    return ok(db_console_module.get_public_profiles())


@app.route('/api/db/profiles', methods=['POST'])
def api_db_upsert_profile():
    res = db_console_module.upsert_db_profile(body())
    if not res.get('success'):
        return fail(res.get('error', 'Veritabanı kaydedilemedi.'))
    return ok(res, message='Veritabanı profili kaydedildi.')


@app.route('/api/db/profiles/<db_id>', methods=['DELETE'])
def api_db_delete_profile(db_id):
    res = db_console_module.delete_db_profile(db_id)
    if not res.get('success'):
        return fail(res.get('error', 'Veritabanı silinemedi.'), 404)
    return ok(res, message='Veritabanı profili silindi.')


@app.route('/api/db/profiles/<db_id>/scripts', methods=['POST'])
def api_db_upsert_script(db_id):
    res = db_console_module.upsert_script(db_id, body())
    if not res.get('success'):
        return fail(res.get('error', 'Script kaydedilemedi.'))
    return ok(res, message='SQL scripti kaydedildi.')


@app.route('/api/db/profiles/<db_id>/scripts/<script_id>', methods=['DELETE'])
def api_db_delete_script(db_id, script_id):
    res = db_console_module.delete_script(db_id, script_id)
    if not res.get('success'):
        return fail(res.get('error', 'Script silinemedi.'), 404)
    return ok(res, message='SQL scripti silindi.')


@app.route('/api/db/test/<db_id>', methods=['POST'])
def api_db_test(db_id):
    res = db_console_module.test_connection(db_id)
    if not res.get('success'):
        return fail(res.get('error', 'Bağlantı başarısız.'))
    return ok(res, message=res.get('message', 'Bağlantı başarılı.'))


@app.route('/api/db/execute', methods=['POST'])
def api_db_execute():
    d = body()
    res = db_console_module.execute_query(
        db_id=str(d.get('db_id', '')).strip(),
        sql=str(d.get('sql', '')),
        script_id=str(d.get('script_id', '')).strip(),
        param_value=str(d.get('param_value', '')).strip(),
        commit=bool(d.get('commit', True)),
    )
    if not res.get('success'):
        return fail(res.get('error', 'Sorgu çalıştırılamadı.'))
    _audit('db', f"DB Sorgusu ({res.get('db_name') or d.get('db_id')})", f"{res.get('row_count', 0)} satır • {res.get('elapsed_ms', 0)} ms", 'info')
    return ok(res, message='Sorgu başarıyla çalıştırıldı.')


@app.route('/api/db/export-alm', methods=['POST'])
def api_db_export_alm():
    d = body()
    txt = db_console_module.format_alm_evidence(d)
    safe_db = re.sub(r'[^a-zA-Z0-9_-]+', '_', str(d.get('db_name', 'db')))
    fname = f"ALM_DB_{safe_db}.txt"
    return Response(
        txt.encode('utf-8'),
        mimetype='text/plain; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{fname}"'}
    )


@app.route('/api/db/dbeaver/discover', methods=['GET'])
def api_db_dbeaver_discover():
    return ok(db_console_module.discover_dbeaver_connections())


@app.route('/api/db/dbeaver/parse', methods=['POST'])
def api_db_dbeaver_parse():
    d = body()
    raw_json = d.get('raw_json')
    ws = str(d.get('workspace', 'Yüklenen Dosya')).strip() or 'Yüklenen Dosya'
    if not isinstance(raw_json, dict):
        return fail('Geçersiz DBeaver data-sources.json formatı.')
    conns = db_console_module.parse_dbeaver_data_sources(raw_json, workspace_name=ws)
    return ok({'connections': conns})


@app.route('/api/db/dbeaver/parse-dbp', methods=['POST'])
def api_db_dbeaver_parse_dbp():
    f = request.files.get('file')
    if not f or not f.filename:
        return fail('Lütfen bir .dbp dosyası seçin.')
    res = db_console_module.parse_dbeaver_dbp_bytes(f.read(), filename=f.filename)
    if res.get('success'):
        return ok(res)
    return fail(res.get('error', '.dbp dosyası okunamadı.'))


@app.route('/api/db/dbeaver/import', methods=['POST'])
def api_db_dbeaver_import():
    d = body()
    items = d.get('items', [])
    res = db_console_module.import_dbeaver_connections(items)
    if not res.get('success'):
        return fail(res.get('error', 'İçe aktarılamadı.'))
    return ok(res, message=f"{res['added']} adet DBeaver bağlantısı içe aktarıldı.")


# ----------------------------- Dashboard Özeti, Hızlı Arama & Bildirimler -----------------------------

@app.route('/api/dashboard/summary', methods=['GET'])
def api_dashboard_summary():
    from datetime import datetime
    lines = iccid_module.load_cached_lines()
    clean_cnt = sum(1 for x in lines if x.get('status') == 'clean')
    cleaning_cnt = sum(1 for x in lines if x.get('status') != 'clean' and (x.get('status') == 'cleaning' or x.get('next_check_at')))
    dirty_cnt = sum(1 for x in lines if x.get('status') == 'dirty' and not x.get('next_check_at'))

    msisdns = [str(x.get('msisdn', '')).strip() for x in lines if x.get('msisdn')]
    locks_map = reservation_module.map_locks_for_msisdns(msisdns, force_refresh=False)
    cur_name, cur_sicil = _get_active_operator()
    cur_low = cur_name.lower()
    my_locks = 0
    for info in locks_map.values():
        lk_s = str(info.get('user_sicil') or '').strip()
        lk_n = str(info.get('user_name') or '').strip().lower()
        if (cur_sicil and lk_s and cur_sicil == lk_s) or (cur_low and lk_n == cur_low):
            my_locks += 1

    history = opera_module.load_history()
    today_prefix = datetime.now().strftime('%Y-%m-%d')
    today_acts = sum(1 for h in history if str(h.get('completed_at', '')).startswith(today_prefix) and h.get('status') == 'completed')

    return ok({
        'total_lines': len(lines),
        'clean_count': clean_cnt,
        'dirty_count': dirty_cnt,
        'cleaning_count': cleaning_cnt,
        'my_locks': my_locks,
        'team_locks': len(locks_map),
        'today_activations': today_acts,
        'recent_activations': history[:6],
        'ssh_count': len(ssh_log_module.load_profiles()),
        'db_count': len(db_console_module.load_profiles()),
    })


@app.route('/api/quick-search', methods=['GET'])
def api_quick_search():
    q = str(request.args.get('q', '')).strip().lower()
    pages = [
        {'title': 'Dashboard (Ana Sayfa)', 'url': '/', 'icon': 'fa-home', 'tag': 'Sayfa'},
        {'title': 'Opera Aktivasyon', 'url': '/opera', 'icon': 'fa-satellite-dish', 'tag': 'Sayfa'},
        {'title': 'TestPortal — Data Kontrol', 'url': '/iccid', 'icon': 'fa-database', 'tag': 'Sayfa'},
        {'title': 'TestPortal — User Yönetimi', 'url': '/testportal-users', 'icon': 'fa-users-cog', 'tag': 'Sayfa'},
        {'title': 'MDM / ES Cihaz Kayıt', 'url': '/mdm-es', 'icon': 'fa-mobile-alt', 'tag': 'Sayfa'},
        {'title': 'SSH / Canlı Log İzleyici', 'url': '/ssh-logs', 'icon': 'fa-terminal', 'tag': 'Sayfa'},
        {'title': 'DB Sorgu Merkezi', 'url': '/db-console', 'icon': 'fa-database', 'tag': 'Sayfa'},
        {'title': 'Ekip İşlem Logu', 'url': '/activity-log', 'icon': 'fa-stream', 'tag': 'Sayfa'},
        {'title': 'Ayarlar', 'url': '/settings', 'icon': 'fa-cog', 'tag': 'Sayfa'},
    ]

    if not q:
        return ok({'pages': pages, 'lines': [], 'ssh': [], 'dbs': []})

    matched_pages = [p for p in pages if q in p['title'].lower() or q in p['url'].lower()]

    matched_lines = []
    for x in iccid_module.load_cached_lines():
        hay = f"{x.get('msisdn','')} {x.get('imsi','')} {x.get('iccid','')} {x.get('owner','')}".lower()
        if q in hay:
            matched_lines.append({
                'msisdn': x.get('msisdn', ''),
                'imsi': x.get('imsi', ''),
                'iccid': x.get('iccid', ''),
                'owner': x.get('owner', ''),
                'pos_pre': x.get('pos_pre', '-'),
                'type': x.get('type', '-'),
                'status': x.get('status', 'pending'),
            })
            if len(matched_lines) >= 8:
                break

    matched_ssh = []
    for s in ssh_log_module.load_profiles():
        hay = f"{s.get('name','')} {s.get('default_host','')} {s.get('description','')}".lower()
        if q in hay:
            matched_ssh.append({
                'id': s.get('id', ''),
                'name': s.get('name', ''),
                'host': s.get('default_host', ''),
                'url': '/ssh-logs',
            })
            if len(matched_ssh) >= 6:
                break

    matched_dbs = []
    for db in db_console_module.load_profiles():
        hay = f"{db.get('name','')} {db.get('host','')} {db.get('database','')} {db.get('db_type','')}".lower()
        if q in hay:
            matched_dbs.append({
                'id': db.get('id', ''),
                'name': db.get('name', ''),
                'host': f"{db.get('host','')}:{db.get('port','')}/{db.get('database','')}",
                'db_type': db.get('db_type', 'oracle'),
                'url': '/db-console',
            })
            if len(matched_dbs) >= 6:
                break

    return ok({'pages': matched_pages, 'lines': matched_lines, 'ssh': matched_ssh, 'dbs': matched_dbs})


@app.route('/api/notifications', methods=['GET'])
def api_notifications_list():
    return ok(notification_module.list_notifications())


@app.route('/api/notifications/read-all', methods=['POST'])
def api_notifications_read_all():
    notification_module.mark_all_read()
    return ok({'read': True})


@app.route('/api/notifications', methods=['DELETE'])
def api_notifications_clear():
    notification_module.clear_all()
    return ok({'cleared': True})


@app.route('/api/activity-log', methods=['GET'])
def api_activity_log_list():
    limit = request.args.get('limit', 40, type=int)
    category = request.args.get('category', 'all')
    user_filter = request.args.get('user', 'all')
    force = request.args.get('force', '0') == '1'
    return ok(activity_log_module.list_activities(
        limit=limit,
        category=category,
        user_filter=user_filter,
        force_refresh=force,
    ))


@app.route('/api/activity-log', methods=['DELETE'])
def api_activity_log_clear():
    activity_log_module.clear_activities()
    return ok({'cleared': True}, message='İşlem logu temizlendi.')


@app.route('/api/shared-excel/download', methods=['GET'])
def api_shared_excel_download():
    shared_excel_mirror.sync_excel_now()
    path = shared_excel_mirror.get_excel_path()
    if not path or not os.path.exists(path):
        return fail('Excel özeti henüz oluşturulamadı.', 404)
    return send_file(
        path,
        as_attachment=True,
        download_name='Otomasyon_Kayitlari.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


@app.route('/api/auto-check/status', methods=['GET'])
def api_auto_check_status():
    return ok(auto_scheduler.get_status())


@app.route('/api/auto-check/run', methods=['POST'])
def api_auto_check_run():
    res = auto_scheduler.trigger_manual_check_async()
    if res.get('success'):
        return ok(auto_scheduler.get_status(), message=res.get('message'))
    return fail(res.get('error', 'Kontrol başlatılamadı.'))


if __name__ == '__main__':
    # 07:00-16:00 saatlik otomatik Temiz/Kirli data kontrol zamanlayıcısını başlat
    auto_scheduler.start_hourly_scheduler()

    if config.SERVER_MODE:
        host = os.environ.get('HOST', '0.0.0.0')
        port = int(os.environ.get('PORT', '8081'))
        print('=' * 60)
        print(f'  OTOMASYON DASHBOARD (MERKEZI SUNUCU) -> http://{host}:{port}')
        print(f'  Ortak Veri Dizini                    -> {config.SHARED_DATA_DIR}')
        print('=' * 60)
        app.run(debug=False, use_reloader=False, host=host, port=port, threaded=True)
    elif config.IS_FROZEN:
        threading.Timer(1.2, lambda: webbrowser.open('http://127.0.0.1:5000')).start()
        app.run(debug=False, host='127.0.0.1', port=5000, threaded=True)
    else:
        app.run(debug=True, host='127.0.0.1', port=5000, threaded=True)
