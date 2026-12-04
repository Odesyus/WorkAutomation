# -*- coding: utf-8 -*-
"""
Yerel + Gizlilik Filtreli Öğrenen Test Dokümanı Asistanı Modülü.
1. Ana Veri Bankası: data/docs_kb/ altındaki 34 şirket içi doküman + core/expert_kb_data.py
2. Öğrenilmiş Veri Bankası: data/docs_kb/learned_kb.json (Arayüzden öğretilen veya internetten
   gizlilik filtresiyle öğrenilen kalıcı bilgiler; güncelleme ile tüm ekibe dağılır).
3. Dinamik Parametre Uyarlayıcı: Soruda geçen MSISDN / IMSI / ICCID / TCKN numaralarını
   otomatik olarak SQL, grep, curl ve URL şablonlarına yerleştirir.
4. Gizlilik Filtreli (Sanitized) İnternetten Tamamlama: Şirket içi IP, şifre, numara ve
   sunucu adlarını %100 maskeleyerek sadece genel teknik kavramları araştırır ve hafızaya kaydeder.
"""
import os
import re
import json
import urllib.request
import urllib.parse
from datetime import datetime
from core import config
from core.expert_kb_data import EXPERT_CARDS

KB_DIR = os.path.join(config.DATA_DIR, 'docs_kb')
KB_INDEX_PATH = os.path.join(KB_DIR, 'kb_index.json')
KB_IMAGES_DIR = os.path.join(KB_DIR, 'images')
KB_MARKDOWN_DIR = os.path.join(KB_DIR, 'markdown')
LEARNED_KB_PATH = os.path.join(KB_DIR, 'learned_kb.json')

_KB_CACHE = None

TURKISH_STOPWORDS = {
    've', 'veya', 'ile', 'için', 'bir', 'bu', 'şu', 'o', 'da', 'de', 'ta', 'te',
    'mi', 'mı', 'mu', 'mü', 'ne', 'nasıl', 'nasil', 'nedir', 'nerede', 'nereden',
    'hangi', 'kadar', 'gibi', 'daha', 'çok', 'az', 'var', 'yok', 'olan', 'olarak',
    'ise', 'ama', 'fakat', 'ancak', 'çünkü', 'göre', 'gore', 'üzerinden', 'uzerinden',
    'üzerinde', 'uzerinde', 'altında', 'altinda', 'içinde', 'icinde', 'sonra', 'önce',
    'once', 'ilgili', 'ait', 'şekilde', 'sekilde', 'yapılır', 'yapilir', 'yapmak',
    'olur', 'eder', 'edilir', 'alınır', 'alinir', 'çekilir', 'cekilir', 'bakılır',
    'bakilir', 'nelerdir', 'neler', 'bana', 'sana', 'ben', 'sen', 'biz', 'siz',
    'lütfen', 'lutfen', 'acaba', 'peki', 'hakkında', 'hakkinda', 'bilgi', 'ver',
    'anlat', 'söyle', 'soyle', 'göster', 'goster'
}

# Dışarıya ASLA çıkmaması gereken şirket içi gizli kelimeler / kullanıcı adları / hostnameler
INTERNAL_SECRET_TERMS = {
    'cdpadmin', 'cdpadmin123', 'superadmin', 'testuser', 'testuser123', 'appuser', 'appuser123',
    'coeadmin', 't3l3vcp', 'mysqldba', 'argpass', 'ertanse', 'tlkm2025', 'istlink_oper',
    'cmasuser', 'cmas123', 'rabbituser', 'cmas_app', 'oimtest', 'oimtest123', 'tekiloim',
    'mpcadmin', 'mpc_adm123', 'yedrena', 'wind_#10', 'acil_lbs', 'rbt_2025', 'new_2022',
    'dpadb', 'jb0ssadm', 'workflowuser', 'configuser', 'consoleuser', 'aa1235', '123_testq',
    'turktelekom', 'avea', 'tt-tim', 'testportal', 'protahub', 'zubat00mat0', 'noibat03mat0',
    'noibat04mat0', 'umovcdbt00', 'testocsargela1', ' enltestnlg', 'enltestnls', 'cmasappp',
    'cmasdbt', 'aveamerkez', 'billingnet', 'telaura', 'argela'
}

INTENT_KEYWORDS = {
    'log': [
        'log', 'logu', 'logları', 'loglari', 'cdr', 'edr', 'trace', 'tcpdump',
        'wireshark', 'pcap', 'tail', 'grep', 'zgrep', 'server.log', 'fdspm', 'graylog',
        'log çekilir', 'log cekilir', 'log alınır', 'log alinir', 'log dizini', 'out',
        '6000', '6100', '6101', '6102', '6103', '6104', '6105', '6106'
    ],
    'access': [
        'sunucu', 'ip', 'erişim', 'erisim', 'ssh', 'putty', 'securecrt', 'gui', 'arayüz',
        'arayuz', 'url', 'link', 'kullanıcı adı', 'kullanici adi', 'şifre', 'sifre',
        'password', 'username', 'user', 'login', 'giriş', 'giris', 'port', 'otp', 'swagger'
    ],
    'db': [
        'db', 'veritabanı', 'veritabani', 'database', 'sql', 'sorgu', 'sorgusu', 'select',
        'update', 'insert', 'tablo', 'tablosu', 'schema', 'oracle', 'mysql', 'mariadb',
        'cmpdb', 'steplerini', 'step'
    ],
    'deploy': [
        'deploy', 'deployment', 'paket', 'kurulum', 'kurulur', 'jenkins', 'weblogic',
        'camel', 'ortam değişikliği', 'ortam degisikligi', 'sanal', 'fiziksel',
        'yönlendirme', 'yonlendirme', 'tmp.diy.aka', 'restart', 'pcs status', 'pcs resource'
    ],
    'device': [
        'cihaz ekleme', 'cihaz tanımlama', 'cihaz tanimlama', 'cihaz silme', 'add device',
        'view device', 'imei', 'imsi', 'iccid', 'deaktif', 'eşleşme', 'eslesme',
        'cell lock', 'hücre sabitleme', 'hucre sabitleme', '4636', '9646633', '3745'
    ],
    'test': [
        'test', 'testi', 'koşum', 'kosum', 'senaryo', 'adımları', 'adimlari',
        'aktivasyon', 'deaktivasyon', 'token', 'whitelist', 'blacklist', 'kuyruk',
        'purge_queue', 'anons', 'kısa kod', 'kisa kod', 'curl', 'wget', 'soapui'
    ],
    'troubleshoot': [
        'hata', 'hatası', 'hatasi', 'hata alıyorum', 'hata aliyorum', 'neden olabilir',
        'niye', 'çalışmıyor', 'calismiyor', 'gelmiyor', 'düşmüyor', 'dusmuyor',
        'gitmiyor', 'yansımıyor', 'yansimiyor', 'açılmıyor', 'acilmiyor', 'eklenmiyor',
        'sorun', 'problem', 'başarısız', 'basarisiz', 'failed', 'undelivered', 'bloke'
    ]
}


def _normalize_tr(text: str) -> str:
    """Türkçe karakterleri normalize ederek küçük harfe çevirir."""
    if not text:
        return ""
    text = text.lower()
    replacements = {
        'ı': 'i', 'İ': 'i', 'ğ': 'g', 'Ğ': 'g',
        'ü': 'u', 'Ü': 'u', 'ş': 's', 'Ş': 's',
        'ö': 'o', 'Ö': 'o', 'ç': 'c', 'Ç': 'c',
        'â': 'a', 'î': 'i', 'û': 'u'
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


def _tokenize(text: str):
    """Metni anlamlı kelimelere ayırır."""
    norm = _normalize_tr(text)
    tokens = re.findall(r'[a-z0-9_.\-*#]+', norm)
    stop_norm = {_normalize_tr(w) for w in TURKISH_STOPWORDS}
    return [t for t in tokens if len(t) >= 2 and t not in stop_norm]


# ============================================================================
# ÖĞRENİLMİŞ VERİ BANKASI (learned_kb.json) YÖNETİMİ
# ============================================================================

def load_learned_cards():
    """Kullanıcının öğrettiği veya internetten öğrenilip kaydedilen kartları yükler."""
    if not os.path.exists(LEARNED_KB_PATH):
        return []
    try:
        with open(LEARNED_KB_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_learned_card(title: str, answer: str, system: str = "genel", keywords=None, source_label: str = "Kullanıcı Tarafından Öğretildi"):
    """Yeni bir bilgi kartını kalıcı olarak data/docs_kb/learned_kb.json dosyasına kaydeder."""
    os.makedirs(KB_DIR, exist_ok=True)
    cards = load_learned_cards()
    clean_title = (title or "").strip()
    clean_answer = (answer or "").strip()
    if not clean_title or not clean_answer:
        return {'success': False, 'error': 'Başlık ve bilgi içeriği boş olamaz.'}

    sys_code = _normalize_tr(system or "genel").replace(" ", "_")
    if not keywords:
        keywords = _tokenize(clean_title)
    elif isinstance(keywords, str):
        keywords = [k.strip() for k in keywords.split(",") if k.strip()]

    card_id = f"learned_{int(datetime.now().timestamp())}"
    new_card = {
        "id": card_id,
        "doc_id": "learned_kb",
        "doc_title": f"Veri Bankası ({source_label})",
        "system": sys_code,
        "system_aliases": [sys_code, clean_title.lower()],
        "intent": "test",
        "is_micro": True,
        "is_learned": True,
        "keywords": keywords,
        "title": clean_title,
        "answer": clean_answer,
        "images": [],
        "follow_ups": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    cards.insert(0, new_card)
    with open(LEARNED_KB_PATH, 'w', encoding='utf-8') as f:
        json.dump(cards, f, ensure_ascii=False, indent=2)
    return {'success': True, 'card': new_card, 'total_learned': len(cards)}


def delete_learned_card(card_id: str):
    """Öğrenilmiş bir kartı learned_kb.json içinden siler."""
    cards = load_learned_cards()
    new_cards = [c for c in cards if c.get('id') != card_id]
    if len(new_cards) == len(cards):
        return False
    with open(LEARNED_KB_PATH, 'w', encoding='utf-8') as f:
        json.dump(new_cards, f, ensure_ascii=False, indent=2)
    return True


def get_all_active_cards():
    """Hem öğrenilmiş (learned_kb.json) hem de yerleşik (EXPERT_CARDS) kartları birleştirir."""
    return load_learned_cards() + list(EXPERT_CARDS)


# ============================================================================
# DİNAMİK NUMARA / PARAMETRE UYARLAYICI (MSISDN / IMSI / ICCID)
# ============================================================================

def _extract_user_numbers(question: str):
    """Soruda geçen MSISDN (10-12 hane), IMSI (15 hane, 28603...) veya ICCID (19-20 hane, 8990...) değerlerini yakalar."""
    nums = re.findall(r'\b\d{10,20}\b', question or "")
    extracted = {'msisdn_10': None, 'msisdn_11': None, 'msisdn_12': None, 'imsi': None, 'iccid': None}
    for n in nums:
        if len(n) in (19, 20) and n.startswith('89'):
            extracted['iccid'] = n
        elif len(n) == 15 and n.startswith('286'):
            extracted['imsi'] = n
        elif len(n) == 10 and n.startswith('5'):
            extracted['msisdn_10'] = n
            extracted['msisdn_11'] = '0' + n
            extracted['msisdn_12'] = '90' + n
        elif len(n) == 11 and n.startswith('05'):
            extracted['msisdn_10'] = n[1:]
            extracted['msisdn_11'] = n
            extracted['msisdn_12'] = '9' + n
        elif len(n) == 12 and n.startswith('905'):
            extracted['msisdn_10'] = n[2:]
            extracted['msisdn_11'] = '0' + n[2:]
            extracted['msisdn_12'] = n
    return extracted


def _inject_user_parameters(question: str, answer_md: str) -> str:
    """Eğer kullanıcı sorusunda gerçek bir MSISDN/IMSI/ICCID yazdıysa cevaptaki örnek numaraları otomatik günceller."""
    ext = _extract_user_numbers(question)
    if not any(ext.values()):
        return answer_md

    out = answer_md
    applied = []

    if ext['msisdn_10']:
        m10 = ext['msisdn_10']
        m11 = ext['msisdn_11']
        m12 = ext['msisdn_12']
        # 12 haneli (905...) örnek numaralar
        for sample_12 in (
            '905538173148', '905513599452', '905552168015', '905550657556',
            '905012250609', '905012693241', '905012694973', '905012632299',
            '905012254623', '905XXXXXXXXX', '90**********'
        ):
            out = out.replace(sample_12, m12)
        # 11 haneli (05...) örnek numaralar
        for sample_11 in ('05538173126', '05XXXXXXXXX'):
            out = out.replace(sample_11, m11)
        # 10 haneli (5...) örnek numaralar
        for sample_10 in (
            '5513599452', '5538173148', '5012634456', '5012635781',
            '5012631838', '501XXXXXXX', '5XXXXXXXXX'
        ):
            out = out.replace(sample_10, m10)
        applied.append(f"MSISDN: `{m10}` / `{m12}`")

    if ext['imsi']:
        for sample_imsi in ('286037200100609', '286037200171940', '286037200174602', '286037200171883'):
            out = out.replace(sample_imsi, ext['imsi'])
        applied.append(f"IMSI: `{ext['imsi']}`")

    if ext['iccid']:
        for sample_iccid in ('89902860372001719403', '89902860372001752446'):
            out = out.replace(sample_iccid, ext['iccid'])
        applied.append(f"ICCID: `{ext['iccid']}`")

    if applied and out != answer_md:
        banner = f"> **Otomatik Uyarlama:** Aşağıdaki komut, URL ve SQL sorguları girdiğiniz numaraya ({', '.join(applied)}) göre hazırlandı.\n\n"
        return banner + out
    return out


# ============================================================================
# GİZLİLİK FİLTRELİ (SANITIZED) İNTERNETTEN ÖĞRENME MOTORU
# ============================================================================

def _sanitize_query_for_web(raw_question: str) -> str:
    """
    Sorudaki tüm şirket içi verileri (IP adresleri, portlar, MSISDN/IMSI/ICCID numaraları,
    kullanıcı adları, şifreler, iç URL'ler ve sunucu dizinleri) %100 temizler.
    Dışarıya sadece genel teknik kavramları bırakır.
    """
    q = raw_question or ""
    # 1. URL'leri kaldır
    q = re.sub(r'https?://\S+', ' ', q)
    # 2. IP adreslerini ve portları kaldır (10.x.x.x, 192.168.x.x vb.)
    q = re.sub(r'\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b', ' ', q)
    # 3. Dosya yollarını kaldır (/appdata/..., /data/..., C:\...)
    q = re.sub(r'(?:/[a-zA-Z0-9_.\-]+){2,}', ' ', q)
    q = re.sub(r'[a-zA-Z]:\\[\\\S]+', ' ', q)
    # 4. 5 haneden uzun tüm sayıları (MSISDN, IMSI, ICCID, TCKN, Sicil, Port) kaldır
    q = re.sub(r'\b\d{5,22}\b', ' ', q)

    # 5. Şirket içi gizli terimleri kaldır
    words = q.split()
    safe_words = []
    for w in words:
        w_low = _normalize_tr(w.strip(".,;:'\"?!()[]{}"))
        if not w_low:
            continue
        if any(sec in w_low for sec in INTERNAL_SECRET_TERMS):
            continue
        safe_words.append(w)

    cleaned = " ".join(safe_words).strip()
    return cleaned


def search_and_learn_from_web(question: str, save_to_kb: bool = True):
    """
    Kullanıcının sorusunu önce gizlilik filtresinden (_sanitize_query_for_web) geçirir.
    Ardından sadece genel teknik kavramı Wikipedia (TR/EN) ve DuckDuckGo Instant Answer API
    üzerinden araştırır; bulduğu teknik açıklamayı yerel veri bankasına (learned_kb.json) kaydeder.
    """
    sanitized = _sanitize_query_for_web(question)
    if not sanitized or len(sanitized) < 3:
        return {
            'success': False,
            'sanitized_query': sanitized,
            'error': 'Sorunuz tamamen şirket içi özel verilerden (IP, numara, iç sunucu adı) oluştuğu için güvenlik gereği internete hiçbir veri gönderilmedi.'
        }

    # Arama terimlerini hazırla
    tokens = _tokenize(sanitized)
    search_term = " ".join(tokens[:6]) if tokens else sanitized

    snippets = []
    sources_used = []

    # 1. Türkçe Wikipedia Özeti
    try:
        q_enc = urllib.parse.quote(search_term)
        url_tr = f"https://tr.wikipedia.org/w/api.php?action=query&list=search&srsearch={q_enc}&utf8=&format=json&srlimit=2"
        req = urllib.request.Request(url_tr, headers={'User-Agent': 'TelekomLocalAssistant/1.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            search_hits = data.get('query', {}).get('search', [])
            for hit in search_hits[:2]:
                title = hit.get('title', '')
                raw_snip = re.sub(r'<[^>]+>', '', hit.get('snippet', '')).strip()
                if raw_snip and len(raw_snip) > 30:
                    snippets.append(f"- **{title}:** {raw_snip}...")
                    sources_used.append(f"Wikipedia TR ({title})")
    except Exception:
        pass

    # 2. DuckDuckGo Instant Answer API
    try:
        q_enc = urllib.parse.quote(search_term)
        ddg_url = f"https://api.duckduckgo.com/?q={q_enc}&format=json&no_html=1&skip_disambig=1"
        req = urllib.request.Request(ddg_url, headers={'User-Agent': 'TelekomLocalAssistant/1.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            ddg = json.loads(resp.read().decode('utf-8'))
            abstract = (ddg.get('AbstractText') or '').strip()
            if abstract:
                snippets.append(f"- **{ddg.get('Heading', search_term)}:** {abstract}")
                sources_used.append(ddg.get('AbstractSource') or 'DuckDuckGo')
            for topic in (ddg.get('RelatedTopics') or [])[:2]:
                if isinstance(topic, dict) and topic.get('Text'):
                    snippets.append(f"- {topic['Text']}")
    except Exception:
        pass

    # 3. İngilizce Wikipedia / Teknik Arama (Eğer Türkçe sonuç azsa)
    if len(snippets) < 2:
        try:
            q_enc = urllib.parse.quote(search_term)
            url_en = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q_enc}&utf8=&format=json&srlimit=2"
            req = urllib.request.Request(url_en, headers={'User-Agent': 'TelekomLocalAssistant/1.0'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                for hit in data.get('query', {}).get('search', [])[:2]:
                    title = hit.get('title', '')
                    raw_snip = re.sub(r'<[^>]+>', '', hit.get('snippet', '')).strip()
                    if raw_snip and len(raw_snip) > 30:
                        snippets.append(f"- **{title} (Teknik Referans):** {raw_snip}...")
                        sources_used.append(f"Wikipedia EN ({title})")
        except Exception:
            pass

    if not snippets:
        return {
            'success': False,
            'sanitized_query': sanitized,
            'error': f'Maskelenmiş genel sorgu ("{sanitized}") için açık kaynaklarda doğrudan teknik özet bulunamadı. İsterseniz "Veri Bankasına Öğret" butonuyla bu bilgiyi kendiniz ekleyebilirsiniz.'
        }

    compiled_answer = (
        f"> 🔒 **Gizlilik Filtresi Uygulandı:** Şirket verileri korunarak dışarıya yalnızca şu genel kavram soruldu: `{sanitized}`\n\n"
        f"### Genel Teknik Bilgi ({search_term})\n\n"
        + "\n".join(snippets)
        + "\n\n---\n*Bu bilgi yerel veri bankasına (`learned_kb.json`) kaydedilmiştir; sonraki sorgularda internete çıkmadan doğrudan yanıtlanacaktır.*"
    )

    saved_card = None
    if save_to_kb:
        save_res = save_learned_card(
            title=f"{sanitized} (Tamamlayıcı Teknik Bilgi)",
            answer=compiled_answer,
            system="genel",
            keywords=tokens,
            source_label="İnternetten Gizlilik Filtresiyle Öğrenildi"
        )
        saved_card = save_res.get('card')

    return {
        'success': True,
        'sanitized_query': sanitized,
        'answer_markdown': compiled_answer,
        'sources_used': sources_used,
        'card': saved_card
    }


# ============================================================================
# YEREL BİLGİ BANKASI YÜKLEME & ARAMA
# ============================================================================

def load_kb(force_reload: bool = False):
    """Önceden derlenmiş yerel bilgi tabanını (kb_index.json) belleğe yükler."""
    global _KB_CACHE
    if _KB_CACHE is not None and not force_reload:
        return _KB_CACHE

    if not os.path.exists(KB_INDEX_PATH):
        _KB_CACHE = {"documents": [], "stats": {"doc_count": 0, "section_count": 0, "image_count": 0}}
        return _KB_CACHE

    with open(KB_INDEX_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    docs = data.get('documents', [])
    sec_count = sum(len(d.get('sections', [])) for d in docs)
    img_count = 0
    for d in docs:
        for s in d.get('sections', []):
            img_count += len(s.get('images', []))

    data['stats'] = {
        'doc_count': len(docs),
        'section_count': sec_count,
        'image_count': img_count,
        'generated_at': data.get('generated_at', '')
    }
    _KB_CACHE = data
    return _KB_CACHE


def get_documents_list():
    """Bilgi tabanı istatistiklerini, doküman listesini ve öğrenilmiş kart sayısını döndürür."""
    kb = load_kb()
    learned_cards = load_learned_cards()
    docs_summary = []
    total_images = 0
    total_sections = 0
    for d in kb.get('documents', []):
        sec_cnt = len(d.get('sections', []))
        img_cnt = sum(len(s.get('images', [])) for s in d.get('sections', []))
        total_sections += sec_cnt
        total_images += img_cnt
        docs_summary.append({
            'id': d.get('id'),
            'title': d.get('title'),
            'filename': d.get('filename', d.get('file_name', '')),
            'ext': d.get('ext', d.get('doc_type', '.docx')),
            'section_count': sec_cnt,
            'image_count': img_cnt
        })
    return {
        'ready': len(docs_summary) > 0,
        'doc_count': len(docs_summary),
        'total_sections': total_sections,
        'total_images': total_images,
        'expert_card_count': len(EXPERT_CARDS),
        'learned_card_count': len(learned_cards),
        'generated_at': kb.get('generated_at', ''),
        'stats': kb.get('stats', {}),
        'documents': docs_summary
    }


get_kb_status = get_documents_list


def _detect_intents(question: str):
    """Kullanıcının sorusundaki niyetleri (log, access, db, deploy, device, test) tespit eder."""
    q_norm = _normalize_tr(question)
    detected = []
    for intent, kw_list in INTENT_KEYWORDS.items():
        for kw in kw_list:
            kw_norm = _normalize_tr(kw)
            if kw_norm in q_norm:
                detected.append(intent)
                break
    return detected


def _detect_system(question: str, last_system: str = None):
    """Soruda geçen sistemi tespit eder."""
    q_norm = _normalize_tr(question)
    q_words = set(re.findall(r'[a-z0-9_\-]+', q_norm))

    best_sys = None
    best_len = 0

    for card in get_all_active_cards():
        sys_name = card.get('system', 'genel')
        for alias in card.get('system_aliases', []):
            alias_norm = _normalize_tr(alias)
            if ' ' in alias_norm:
                if alias_norm in q_norm and len(alias_norm) > best_len:
                    best_sys = sys_name
                    best_len = len(alias_norm)
            else:
                if alias_norm in q_words and len(alias_norm) > best_len:
                    best_sys = sys_name
                    best_len = len(alias_norm)
                elif len(alias_norm) >= 3 and any(w.startswith(alias_norm) for w in q_words) and len(alias_norm) > best_len:
                    best_sys = sys_name
                    best_len = len(alias_norm)

    if best_sys:
        return best_sys
    return last_system


def _score_expert_cards(question: str, last_system: str = None):
    """Uzman bilgi kartlarını ve öğrenilmiş kartları soruya göre puanlar."""
    q_norm = _normalize_tr(question)
    q_tokens = set(_tokenize(question))
    q_words = set(re.findall(r'[a-z0-9_\-*#]+', q_norm))
    intents = _detect_intents(question)
    detected_sys = _detect_system(question, last_system=None)
    active_sys = detected_sys or last_system

    scored = []
    for card in get_all_active_cards():
        score = 0.0

        # 1. Sistem eşleşmesi
        card_sys = card.get('system', 'genel')
        explicit_sys_match = False
        for alias in card.get('system_aliases', []):
            alias_norm = _normalize_tr(alias)
            if (' ' in alias_norm and alias_norm in q_norm) or (alias_norm in q_words) or (len(alias_norm) >= 3 and any(w.startswith(alias_norm) for w in q_words)):
                score += 25.0
                explicit_sys_match = True
                break

        if not explicit_sys_match and detected_sys is None and last_system and card_sys == last_system:
            score += 16.0

        if detected_sys and card_sys != detected_sys and not explicit_sys_match and card_sys not in ('linux', 'wireshark', 'telekom_genel', 'genel'):
            score -= 20.0

        # 2. Intent (Niyet) eşleşmesi
        if card.get('intent') in intents:
            if card.get('intent') == 'troubleshoot':
                score += 32.0
            else:
                score += 18.0

        # 3. Kart anahtar kelimeleri eşleşmesi (Sadece ana sistem kodunun kendisini konu kelimesi sayma)
        base_sys_norm = _normalize_tr(card_sys)
        topic_q_tokens = {qt for qt in q_tokens if qt != base_sys_norm}

        kw_hits = 0
        for kw in card.get('keywords', []):
            kw_norm = _normalize_tr(kw)
            if kw_norm == base_sys_norm:
                continue
            if ' ' in kw_norm:
                if kw_norm in q_norm:
                    score += 15.0
                    kw_hits += 1
            else:
                if (
                    kw_norm in q_words
                    or kw_norm in q_tokens
                    or any(w.startswith(kw_norm) or (len(w) >= 5 and len(kw_norm) >= 5 and w[:5] == kw_norm[:5]) for w in q_words if len(kw_norm) >= 3)
                ):
                    score += 10.0
                    kw_hits += 1

        # Mikro-kart veya kullanıcı tarafından öğretilmiş kart bonusu (spesifik sorularda nokta atışı kart öne geçsin)
        if kw_hits >= 1 and card.get('is_micro'):
            score += 7.0
        if kw_hits >= 1 and card.get('is_learned'):
            score += 10.0

        # 4. Başlık ve cevap içi konu (topic) token eşleşmesi (Türkçe kök/ek uyumu ile)
        title_norm = _normalize_tr(card.get('title', ''))
        ans_norm = _normalize_tr(card.get('answer', ''))
        topic_hits = 0
        for qt in topic_q_tokens:
            stem = qt[:5] if len(qt) >= 5 else qt
            if qt in title_norm or (len(stem) >= 4 and stem in title_norm):
                score += 9.0
                topic_hits += 1
            elif qt in ans_norm or (len(stem) >= 4 and stem in ans_norm):
                score += 2.0
                topic_hits += 1

        # Eğer kullanıcı sistem adının yanında spesifik bir konu da sorduysa ama bu kartta o konuya dair hiçbir eşleşme yoksa puan kır
        if topic_q_tokens and kw_hits == 0 and topic_hits == 0:
            score -= 14.0

        if score > 0:
            scored.append((score, kw_hits, card))

    scored.sort(key=lambda x: (-x[0], -x[1]))
    return scored, detected_sys or active_sys, intents


def _is_subtopic_header(line: str) -> bool:
    """Bir satırın doküman içinde alt başlık niteliğinde olup olmadığını belirler."""
    s = line.strip().lstrip('-*• ').strip()
    if not s or len(s) > 75 or len(s) < 3:
        return False
    if s.startswith('http') or s.startswith('/') or s.startswith('cd ') or s.startswith('tail ') or '=' in s:
        return False
    if s.endswith('.') or s.endswith(',') or s.endswith(';'):
        return False
    words = s.split()
    if len(words) <= 7:
        subtopic_markers = [
            'log', 'cdr', 'edr', 'trace', 'ssh', 'sunucu', 'db', 'veritabanı', 'sistem bilgileri',
            'cihaz', 'ortam', 'deploy', 'camel', 'token', 'aktivasyon', 'deaktivasyon',
            'whitelist', 'blacklist', 'admin portal', 'canvas', 'kurulum', 'şifre', 'giriş',
            'sorgu', 'curl', 'wget', 'kontrol', 'kodların anlamları', 'properties'
        ]
        s_norm = _normalize_tr(s)
        if any(_normalize_tr(m) in s_norm for m in subtopic_markers):
            return True
    return False


def _format_line_for_assistant(line: str) -> str:
    """Dokümandaki ham bir satırı doğal Markdown formatına çevirir."""
    s = line.strip()
    if not s:
        return ""
    cmd_prefixes = ('cd ', 'tail ', 'grep ', 'zgrep ', 'ls ', 'sudo ', 'curl ', 'wget ', 'tcpdump ', './', 'telnet ', 'nohup ')
    sql_prefixes = ('select ', 'update ', 'insert ', 'delete from ')
    s_low = s.lower()
    if any(s_low.startswith(p) for p in cmd_prefixes):
        return f"```bash\n{s}\n```"
    if any(s_low.startswith(p) for p in sql_prefixes):
        return f"```sql\n{s}\n```"
    if s.startswith('Path:') or s.startswith('path:'):
        cmd_part = s.split(':', 1)[1].strip()
        return f"- **Dizin (Path):** `{cmd_part}`"
    return f"- {s}"


def _get_token_doc_frequencies(q_tokens):
    """Sorgudaki her bir kelimenin 34 dokümanın kaç tanesinde geçtiğini (Document Frequency) hesaplar."""
    kb = load_kb()
    df = {qt: 0 for qt in q_tokens}
    for doc in kb.get('documents', []):
        full_doc_parts = [doc.get('title', '')]
        for sec in doc.get('sections', []):
            full_doc_parts.append(sec.get('heading', ''))
            full_doc_parts.extend(sec.get('steps', []) or sec.get('paragraphs', []))
            full_doc_parts.extend(sec.get('ocr_texts', []))
        doc_norm = _normalize_tr(" ".join(full_doc_parts))
        for qt in q_tokens:
            if qt in doc_norm:
                df[qt] += 1
    return df


def _fallback_subtopic_search(question: str, last_doc_id: str = None):
    """
    kb_index.json içindeki doküman bölümlerini nadir teknik terim ağırlığıyla (IDF) tarar ve
    eşleşen paragrafların tam etrafındaki odaklı pencereyi doğal asistan formatında sentezler.
    """
    kb = load_kb()
    q_tokens = _tokenize(question)
    if not q_tokens:
        return None

    df_map = _get_token_doc_frequencies(q_tokens)
    best_chunks = []

    for doc in kb.get('documents', []):
        doc_id = doc.get('id')
        doc_title = doc.get('title', '')
        doc_title_norm = _normalize_tr(doc_title)

        doc_bonus = 0.0
        for qt in q_tokens:
            if qt in doc_title_norm:
                doc_bonus += 8.0
        if last_doc_id and doc_id == last_doc_id and doc_bonus == 0:
            doc_bonus += 5.0

        for sec in doc.get('sections', []):
            sec_heading = sec.get('heading', doc_title)
            paragraphs = sec.get('steps', []) or sec.get('paragraphs', [])
            ocr_texts = sec.get('ocr_texts', [])
            tables = sec.get('tables', [])
            images = sec.get('images', [])

            sub_chunks = []
            curr_title = sec_heading
            curr_lines = []
            for p in paragraphs:
                if _is_subtopic_header(p) and curr_lines:
                    sub_chunks.append((curr_title, curr_lines))
                    curr_title = p.strip().lstrip('-*• ').strip()
                    curr_lines = []
                else:
                    curr_lines.append(p)
            if curr_lines or tables:
                sub_chunks.append((curr_title, curr_lines))

            for idx, (st_title, st_lines) in enumerate(sub_chunks):
                st_title_norm = _normalize_tr(st_title)
                st_body_norm = _normalize_tr(" ".join(st_lines))
                tbl_norm = _normalize_tr(json.dumps(tables, ensure_ascii=False)) if idx == 0 and tables else ""
                ocr_norm = _normalize_tr(" ".join(ocr_texts)) if idx == 0 and ocr_texts else ""

                # Sadece kapak / revizyon tablosu olan boş bölümleri atla
                if not st_lines and ('degisiklik aciklamasi' in tbl_norm or not tables):
                    continue

                score = doc_bonus
                matched_tokens = 0
                rare_hit = False
                for qt in q_tokens:
                    hit = False
                    df_val = df_map.get(qt, 0)
                    # Sadece 1-3 dokümanda geçen spesifik bir teknik terimse yüksek ağırlık ver
                    is_rare = (1 <= df_val <= 3 and len(qt) >= 3)
                    term_weight = 18.0 if is_rare else 5.0

                    if qt in st_title_norm:
                        score += term_weight + 8.0
                        hit = True
                    if qt in st_body_norm:
                        occ = min(st_body_norm.count(qt), 4)
                        score += term_weight + (occ * 2.0)
                        hit = True
                    if tbl_norm and qt in tbl_norm:
                        score += term_weight
                        hit = True
                    if ocr_norm and qt in ocr_norm:
                        score += term_weight * 0.7
                        hit = True
                    if hit:
                        matched_tokens += 1
                        if is_rare:
                            rare_hit = True

                if matched_tokens > 0 and (score >= 12.0 or rare_hit):
                    # Eşleşen ilk satırın etrafındaki odaklı pencereyi bul
                    first_match_line = 0
                    for l_idx, raw_l in enumerate(st_lines):
                        l_norm = _normalize_tr(raw_l)
                        if any(qt in l_norm for qt in q_tokens):
                            first_match_line = l_idx
                            break
                    win_start = max(0, first_match_line - 1)
                    focused_lines = st_lines[win_start: win_start + 15]

                    best_chunks.append({
                        'score': score,
                        'matched_tokens': matched_tokens,
                        'rare_hit': rare_hit,
                        'doc_id': doc_id,
                        'doc_title': doc_title,
                        'sub_title': st_title,
                        'lines': focused_lines,
                        'tables': tables[:2] if idx == 0 else [],
                        'images': [img.get('url') for img in images[:2] if img.get('url')]
                    })

    if not best_chunks:
        return None

    best_chunks.sort(key=lambda x: (-x['score'], -x['matched_tokens']))
    top = best_chunks[0]

    md_parts = [
        f"**{top['doc_title']}** dokümanındaki **{top['sub_title']}** bölümüne göre ilgili akış ve bilgiler şunlardır:\n"
    ]
    for line in top['lines']:
        formatted = _format_line_for_assistant(line)
        if formatted:
            md_parts.append(formatted)

    return {
        'score': top['score'],
        'rare_hit': top['rare_hit'],
        'doc_id': top['doc_id'],
        'doc_title': top['doc_title'],
        'title': f"{top['doc_title']} — {top['sub_title']}",
        'answer_markdown': "\n".join(md_parts),
        'tables': top['tables'],
        'images': top['images'],
        'follow_ups': [
            f"{top['doc_title']} sunucu ve DB bilgileri nelerdir?",
            f"{top['doc_title']} logları nasıl çekilir?"
        ]
    }


def ask_assistant(question: str, doc_id: str = None, context: dict = None, allow_web_fallback: bool = False):
    """
    Kullanıcının sorusunu analiz eder:
    1. Önce yerel veri bankasına (Öğrenilmiş Kartlar + Uzman Kartları + 34 Doküman) bakar.
    2. Soruda MSISDN / IMSI / ICCID varsa komut ve SQL sorgularının içine otomatik yerleştirir.
    3. Eğer yerel dokümanlarda yoksa ve allow_web_fallback=True ise gizlilik filtresiyle
       şirket verilerini maskeleyip internetten genel teknik kavramı öğrenir ve veri bankasına kaydeder.
    """
    context = context or {}
    last_system = context.get('last_system')
    last_doc_id = doc_id or context.get('last_doc_id')

    if doc_id:
        matching_cards = [c for c in get_all_active_cards() if c.get('doc_id') == doc_id and not c.get('is_micro')]
        if not matching_cards:
            matching_cards = [c for c in get_all_active_cards() if c.get('doc_id') == doc_id]
        if matching_cards:
            first_card = matching_cards[0]
            if len(matching_cards) == 1:
                ans_md = first_card['answer']
                follow_ups = first_card.get('follow_ups', [])
            else:
                topics_md = "\n".join(f"- **{c['title']}**" for c in matching_cards)
                ans_md = (
                    f"**{first_card['doc_title']}** kapsamında veri bankasında aşağıdaki konular kayıtlı:\n\n"
                    f"{topics_md}\n\n"
                    f"---\n\n### {first_card['title']}\n\n{first_card['answer']}"
                )
                follow_ups = [f"{c['title']} nasıl yapılır?" for c in matching_cards[1:]] + first_card.get('follow_ups', [])[:2]
            return {
                'success': True,
                'found': True,
                'mode': 'conversational',
                'title': first_card['doc_title'],
                'answer_markdown': ans_md,
                'images': list(first_card.get('images', [])),
                'tables': [],
                'sources': [{'doc_id': first_card['doc_id'], 'title': first_card['doc_title'], 'section': first_card['title']}],
                'follow_ups': follow_ups[:4],
                'context': {'last_system': first_card['system'], 'last_doc_id': doc_id}
            }

    q_clean = (question or "").strip()
    if not q_clean:
        return {'success': False, 'message': 'Lütfen bir soru yazın.'}

    q_norm = _normalize_tr(q_clean)
    greetings = {'merhaba', 'selam', 'selamlar', 'gunaydin', 'iyi gunler', 'yardim', 'neler yapabilirsin', 'kimsin'}
    if q_norm in greetings or (len(q_clean.split()) <= 2 and any(q_norm == g for g in greetings)):
        return {
            'success': True,
            'found': True,
            'mode': 'conversational',
            'title': 'Yerel Test Dokümanı Asistanı',
            'answer_markdown': (
                "Merhaba! Ben **34 şirket içi test dokümanını** ve sonradan öğretilen teknik bilgileri içeren **Veri Bankası Asistanıyım**.\n\n"
                "- **Nokta Atışı Soru Sorabilirsiniz:** *\"ES'de 6104 hatası nedir?\"*, *\"CMAS kuyruk temizleme komutu\"*, *\"MAP-GW log çekme\"*\n"
                "- **Numarayla Hazır Komut İsteyebilirsiniz:** *\"5012634456 için ACR DB sorgusu\"*, *\"5012634456 için FWA CMPDB sorgusu\"*, *\"5012634456 için MAP-GW curl komutu\"*\n"
                "- **Yeni Bilgi Öğretebilirsiniz:** Sağ üstteki **\"Veri Bankasına Öğret\"** butonuyla veya dokümanda bulunmayan genel teknik konularda **\"Gizlilik Filtresiyle İnternetten Öğren\"** butonuyla hafızamı genişletebilirsiniz."
            ),
            'images': [],
            'tables': [],
            'sources': [],
            'follow_ups': [
                "ES'de nasıl log çekilir?",
                "5012634456 için ACR DB sorgusu nedir?",
                "CMAS RabbitMQ kuyruk temizleme nasıl yapılır?",
                "Wireshark PCAP trace filtreleri nelerdir?"
            ],
            'context': {'last_system': last_system, 'last_doc_id': last_doc_id}
        }

    # 1. Veri Bankası Kartlarını ve Doküman Alt Başlıklarını Puanla
    scored_cards, active_sys, intents = _score_expert_cards(q_clean, last_system=last_system)
    q_tokens_list = _tokenize(q_clean)
    df_map = _get_token_doc_frequencies(q_tokens_list)
    rare_q_tokens = [qt for qt in q_tokens_list if 1 <= df_map.get(qt, 0) <= 2 and len(qt) >= 3]

    if scored_cards and scored_cards[0][0] >= 18.0:
        _, _, top_card = scored_cards[0]
        card_haystack = _normalize_tr(
            f"{top_card.get('title', '')} {top_card.get('answer', '')} {' '.join(top_card.get('keywords', []))}"
        )
        missing_rare = [
            rt for rt in rare_q_tokens
            if rt not in card_haystack and not (len(rt) >= 5 and rt[:5] in card_haystack)
        ]

        # Eğer soruda dokümana özgü nadir bir teknik terim varsa ve seçilen genel kartta bu terim hiç geçmiyorsa,
        # doküman içi odaklı paragraf sentezleyicisini kontrol et
        if missing_rare:
            sub_res = _fallback_subtopic_search(q_clean, last_doc_id=last_doc_id)
            if sub_res and sub_res.get('rare_hit'):
                answer_md = _inject_user_parameters(q_clean, sub_res['answer_markdown'])
                return {
                    'success': True,
                    'found': True,
                    'mode': 'conversational',
                    'title': sub_res['title'],
                    'answer_markdown': answer_md,
                    'images': sub_res['images'],
                    'tables': sub_res['tables'],
                    'sources': [{
                        'doc_id': sub_res['doc_id'],
                        'title': sub_res['doc_title'],
                        'section': sub_res['title']
                    }],
                    'follow_ups': sub_res['follow_ups'],
                    'can_web_enrich': True,
                    'sanitized_preview': _sanitize_query_for_web(q_clean),
                    'context': {
                        'last_system': active_sys,
                        'last_doc_id': sub_res['doc_id']
                    }
                }

        raw_ans = top_card['answer']
        if 'troubleshoot' in intents and top_card.get('intent') != 'troubleshoot':
            sys_log_cards = [
                c for _, _, c in scored_cards[1:]
                if c.get('system') == top_card.get('system')
                and c.get('intent') in ('log', 'db')
                and c.get('id') != top_card.get('id')
            ]
            extra_diag = ""
            if sys_log_cards:
                extra_diag = f"\n\n---\n\n### 🔍 Hata Analizi İçin Log & DB Kontrolü ({sys_log_cards[0]['title']})\n\n{sys_log_cards[0]['answer']}"
            raw_ans = (
                f"> 🛠️ **Hata & Sorun Giderme Kontrol Listesi:** Yaşadığınız sorunun kaynağını bulmak için dokümandaki şu **ön koşulları**, **konfigürasyon adımlarını** ve **log/DB kontrollerini** sırasıyla doğrulayın:\n\n"
                + raw_ans
                + extra_diag
            )

        answer_md = _inject_user_parameters(q_clean, raw_ans)
        return {
            'success': True,
            'found': True,
            'mode': 'conversational',
            'title': top_card['title'],
            'answer_markdown': answer_md,
            'images': list(top_card.get('images', [])),
            'tables': [],
            'sources': [{
                'doc_id': top_card['doc_id'],
                'title': top_card['doc_title'],
                'section': top_card['title'],
                'is_learned': bool(top_card.get('is_learned'))
            }],
            'follow_ups': top_card.get('follow_ups', []),
            'can_web_enrich': True,
            'sanitized_preview': _sanitize_query_for_web(q_clean),
            'context': {
                'last_system': top_card['system'],
                'last_doc_id': top_card['doc_id']
            }
        }

    # 2. Doküman İçi Alt Başlık Sentezleyicisi
    sub_res = _fallback_subtopic_search(q_clean, last_doc_id=last_doc_id)
    if sub_res:
        answer_md = _inject_user_parameters(q_clean, sub_res['answer_markdown'])
        return {
            'success': True,
            'found': True,
            'mode': 'conversational',
            'title': sub_res['title'],
            'answer_markdown': answer_md,
            'images': sub_res['images'],
            'tables': sub_res['tables'],
            'sources': [{
                'doc_id': sub_res['doc_id'],
                'title': sub_res['doc_title'],
                'section': sub_res['title']
            }],
            'follow_ups': sub_res['follow_ups'],
            'can_web_enrich': True,
            'sanitized_preview': _sanitize_query_for_web(q_clean),
            'context': {
                'last_system': active_sys,
                'last_doc_id': sub_res['doc_id']
            }
        }

    # 3. Orta seviye eşleşen kart varsa
    if scored_cards and scored_cards[0][0] >= 12.0:
        _, _, top_card = scored_cards[0]
        raw_ans = top_card['answer']
        if 'troubleshoot' in intents and top_card.get('intent') != 'troubleshoot':
            sys_log_cards = [
                c for _, _, c in scored_cards[1:]
                if c.get('system') == top_card.get('system')
                and c.get('intent') in ('log', 'db')
                and c.get('id') != top_card.get('id')
            ]
            extra_diag = ""
            if sys_log_cards:
                extra_diag = f"\n\n---\n\n### 🔍 Hata Analizi İçin Log & DB Kontrolü ({sys_log_cards[0]['title']})\n\n{sys_log_cards[0]['answer']}"
            raw_ans = (
                f"> 🛠️ **Hata & Sorun Giderme Kontrol Listesi:** Yaşadığınız sorunun kaynağını bulmak için dokümandaki şu **ön koşulları**, **konfigürasyon adımlarını** ve **log/DB kontrollerini** sırasıyla doğrulayın:\n\n"
                + raw_ans
                + extra_diag
            )

        answer_md = _inject_user_parameters(q_clean, raw_ans)
        return {
            'success': True,
            'found': True,
            'mode': 'conversational',
            'title': top_card['title'],
            'answer_markdown': answer_md,
            'images': list(top_card.get('images', [])),
            'tables': [],
            'sources': [{
                'doc_id': top_card['doc_id'],
                'title': top_card['doc_title'],
                'section': top_card['title']
            }],
            'follow_ups': top_card.get('follow_ups', []),
            'can_web_enrich': True,
            'sanitized_preview': _sanitize_query_for_web(q_clean),
            'context': {
                'last_system': top_card['system'],
                'last_doc_id': top_card['doc_id']
            }
        }

    # 4. Eğer kullanıcı açıkça internetten tamamlama istediyse (allow_web_fallback=True)
    if allow_web_fallback:
        web_res = search_and_learn_from_web(q_clean, save_to_kb=True)
        if web_res.get('success'):
            return {
                'success': True,
                'found': True,
                'mode': 'web_learned',
                'title': f"Tamamlayıcı Teknik Bilgi: {web_res.get('sanitized_query')}",
                'answer_markdown': web_res['answer_markdown'],
                'images': [],
                'tables': [],
                'sources': [{'doc_id': 'learned_kb', 'title': 'İnternetten Gizlilik Filtresiyle Öğrenildi (' + ', '.join(web_res.get('sources_used', [])) + ')', 'is_learned': True}],
                'follow_ups': ["ES'de nasıl log çekilir?", "Linux'ta grep ve tail nasıl kullanılır?"],
                'context': {'last_system': last_system, 'last_doc_id': last_doc_id}
            }

    # 5. Yerel dokümanlarda bulunamadıysa kullanıcıya Gizlilik Filtreli İnternetten Öğrenme veya Manuel Öğretme seçeneği sun
    sanitized_preview = _sanitize_query_for_web(q_clean)
    return {
        'success': True,
        'found': False,
        'mode': 'not_found',
        'title': 'Yerel Veri Bankasında Bulunamadı',
        'answer_markdown': (
            "Sorduğunuz konuyla ilgili **34 şirket içi test dokümanında** veya **öğrenilmiş veri bankasında** doğrudan bir kayıt bulunamadı.\n\n"
            "Bu eksik bilgiyi tamamlamak için aşağıdaki iki yöntemden birini kullanabilirsiniz:\n"
            "1. **🌐 Gizlilik Filtresiyle İnternetten Öğren:** Şirket içi tüm özel veriler (IP, şifre, numara) maskelenerek dışarıya yalnızca "
            f"`{sanitized_preview or 'genel teknik kavram'}` sorulur ve öğrenilen bilgi yerel veri bankasına kaydedilir.\n"
            "2. **➕ Veri Bankasına Kendin Öğret:** Eğer bu şirket içi özel bir test adımı veya sunucu bilgisiyse doğrudan veri bankasına ekleyebilirsiniz."
        ),
        'images': [],
        'tables': [],
        'sources': [],
        'can_web_learn': bool(sanitized_preview and len(sanitized_preview) >= 3),
        'original_question': q_clean,
        'sanitized_preview': sanitized_preview,
        'follow_ups': [
            "ES'de nasıl log çekilir?",
            "Linux'ta log filtreleme (grep / zgrep / tail) nasıl yapılır?",
            "Wireshark PCAP trace filtreleri nelerdir?"
        ],
        'context': {'last_system': last_system, 'last_doc_id': last_doc_id}
    }
