# -*- coding: utf-8 -*-
"""
Yerel Doküman Öğrenici ve Bilgi Bankası Derleyicisi (Offline AI Brain Builder).
- Dokümanları bir kez okuyup öğrenir; adımları, tabloları, görselleri ve OCR metinlerini
  konu başlıklarına göre ayrıştırılmış hazır bir bilgi bankasına ('data/docs_kb/kb_index.json') derler.
- Program iş arkadaşlarına gönderildiğinde orijinal Word/Excel/PPTX dosyalarına ihtiyaç duymaz;
  derlenmiş bilgi bankası üzerinden doğrudan yanıt verir.
"""

import os
import re
import sys
import json
import zipfile
import hashlib
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)
from core import config

DEFAULT_EXTERNAL_DOCS_DIR = r"C:\Users\37157378\Desktop\Güncel Dokümanlar"
LOCAL_DOCS_DIR = os.path.join(config.DATA_DIR, "docs")
KB_DIR = os.path.join(config.DATA_DIR, "docs_kb")
KB_IMAGES_DIR = os.path.join(KB_DIR, "images")
KB_MARKDOWN_DIR = os.path.join(KB_DIR, "markdown")
KB_INDEX_FILE = os.path.join(KB_DIR, "kb_index.json")
OCR_CACHE_FILE = os.path.join(KB_DIR, "ocr_cache.json")

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'v': 'urn:schemas-microsoft-com:vml',
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    's': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
}

KNOWN_SECTION_TITLES = {
    "genel bakış", "genel bakis",
    "terminoloji ve kısaltmalar", "terminoloji ve kisaltmalar", "kısaltmalar",
    "uygulamaya genel bakış", "uygulamaya genel bakis",
    "sistem topolojisi", "topoloji", "mimari",
    "ana test senaryoları ve koşum süreci", "ana test senaryolari ve kosum sureci",
    "test senaryoları", "test senaryolari", "test adımları", "test adimlari",
    "teste ön hazırlık", "teste on hazirlik", "ön hazırlık", "on hazirlik", "ön koşullar",
    "sunucu bilgileri", "ortam bilgileri", "erişim bilgileri", "erisim bilgileri",
    "veritabanı bilgileri", "veritabani bilgileri", "db bilgileri",
    "loglar", "log kontrolü", "log kontrolu", "log dizinleri",
    "referanslar ve kaynaklar", "referanslar"
}

TEMPLATE_NOISE_PATTERNS = [
    r"^\-?bu kısımda sistemin bileşenleri",
    r"^\-?bu kısımda .* anlatılır\.?$",
    r"^doküman tarihçesi$",
    r"^şekil \d+\s*fiziksel topoloji$",
]


def _slugify(name):
    base = os.path.splitext(name)[0].strip()
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    clean = base.translate(tr_map)
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", clean).strip("_").lower()
    short_hash = hashlib.md5(name.encode("utf-8")).hexdigest()[:6]
    return f"{clean[:45]}_{short_hash}"


def _is_noise_line(text):
    t = text.strip()
    if not t:
        return True
    t_low = t.lower()
    for pat in TEMPLATE_NOISE_PATTERNS:
        if re.match(pat, t_low):
            return True
    # Kapak sayfasında aynı başlığın iki kez yapışık tekrarı (ör: "OIM (Online İşlem Merkezi)OIM (Online İşlem Merkezi)")
    half = len(t) // 2
    if half >= 6 and t[:half].strip() == t[half:].strip():
        return True
    return False


def _is_heading_paragraph(p_elem, text):
    """Paragrafın bir bölüm/konu başlığı olup olmadığını tespit eder."""
    t = text.strip()
    if not t or len(t) > 95:
        return False

    t_low = re.sub(r"^\d+(\.\d+)*[\.\)\-\s]+", "", t.lower()).strip()
    if t_low in KNOWN_SECTION_TITLES:
        return True

    pPr = p_elem.find('w:pPr', NS)
    if pPr is not None:
        pStyle = pPr.find('w:pStyle', NS)
        if pStyle is not None:
            val = (pStyle.attrib.get(f"{{{NS['w']}}}val") or "").lower()
            if any(k in val for k in ("heading", "baslik", "başlık", "title")) or re.match(r"^h\d", val):
                return True

    # Numaralı alt başlık veya tamamı kalın (bold) kısa başlık
    if not t.endswith(".") and not t.endswith(","):
        runs = [r for r in p_elem.findall('.//w:r', NS) if "".join(x.text for x in r.findall('.//w:t', NS) if x.text).strip()]
        bold_runs = [r for r in runs if r.find('w:rPr/w:b', NS) is not None]
        if runs and len(bold_runs) == len(runs) and len(t) <= 75 and ":" not in t:
            return True
        if re.match(r"^\d+(\.\d+)+[\.\)\s]+[A-ZÇĞİÖŞÜ]", t) and len(t) <= 80:
            return True
    return False


def _extract_docx(filepath, doc_id):
    doc_img_dir = os.path.join(KB_IMAGES_DIR, doc_id)
    os.makedirs(doc_img_dir, exist_ok=True)
    blocks = []

    with zipfile.ZipFile(filepath, 'r') as z:
        rels = {}
        if 'word/_rels/document.xml.rels' in z.namelist():
            rels_root = ET.fromstring(z.read('word/_rels/document.xml.rels'))
            for rel in rels_root:
                rid = rel.attrib.get('Id')
                target = rel.attrib.get('Target', '')
                if rid and 'media/' in target:
                    norm_target = 'word/' + target.lstrip('/') if not target.startswith('word/') else target
                    rels[rid] = norm_target

        if 'word/document.xml' not in z.namelist():
            return blocks

        doc_root = ET.fromstring(z.read('word/document.xml'))
        body = doc_root.find('w:body', NS)
        if body is None:
            return blocks

        img_counter = 0

        def _extract_images_from_elem(elem):
            nonlocal img_counter
            found_imgs = []
            rids = []
            for blip in elem.findall('.//a:blip', NS):
                rid = blip.attrib.get(f"{{{NS['r']}}}embed")
                if rid:
                    rids.append(rid)
            for vimg in elem.findall('.//v:imagedata', NS):
                rid = vimg.attrib.get(f"{{{NS['r']}}}id")
                if rid:
                    rids.append(rid)

            for rid in rids:
                media_path = rels.get(rid)
                if media_path and media_path in z.namelist():
                    ext = os.path.splitext(media_path)[1].lower()
                    if ext not in ('.png', '.jpg', '.jpeg', '.bmp', '.gif'):
                        continue
                    img_counter += 1
                    fname = f"img_{img_counter:03d}{ext}"
                    out_path = os.path.join(doc_img_dir, fname)
                    if not os.path.exists(out_path):
                        with open(out_path, "wb") as f:
                            f.write(z.read(media_path))
                    found_imgs.append(f"{doc_id}/{fname}")
            return found_imgs

        for child in body:
            tag = child.tag.split('}')[-1]
            if tag == 'p':
                texts = [t.text for t in child.findall('.//w:t', NS) if t.text]
                line_text = "".join(texts).strip()
                imgs = _extract_images_from_elem(child)

                if line_text and not _is_noise_line(line_text):
                    is_h = _is_heading_paragraph(child, line_text)
                    blocks.append({
                        'type': 'heading' if is_h else 'text',
                        'text': line_text
                    })
                for img_rel in imgs:
                    blocks.append({
                        'type': 'image',
                        'image': img_rel,
                        'ocr_text': ''
                    })

            elif tag == 'tbl':
                rows_data = []
                tbl_imgs = []
                for tr in child.findall('./w:tr', NS):
                    row_cells = []
                    for tc in tr.findall('./w:tc', NS):
                        cell_texts = []
                        for p in tc.findall('.//w:p', NS):
                            pt = "".join([t.text for t in p.findall('.//w:t', NS) if t.text]).strip()
                            if pt:
                                cell_texts.append(pt)
                        row_cells.append(" / ".join(cell_texts))
                        tbl_imgs.extend(_extract_images_from_elem(tc))
                    if any(row_cells):
                        rows_data.append(row_cells)
                # Doküman tarihçesi boş şablon tablosunu atla
                if rows_data:
                    first_row_str = " ".join(rows_data[0]).lower()
                    if "versiyon" in first_row_str and "değişiklik" in first_row_str and len(rows_data) <= 3:
                        pass
                    else:
                        blocks.append({'type': 'table', 'rows': rows_data})
                for img_rel in tbl_imgs:
                    blocks.append({'type': 'image', 'image': img_rel, 'ocr_text': ''})

    return blocks


def _extract_pptx(filepath, doc_id):
    doc_img_dir = os.path.join(KB_IMAGES_DIR, doc_id)
    os.makedirs(doc_img_dir, exist_ok=True)
    blocks = []

    with zipfile.ZipFile(filepath, 'r') as z:
        slide_files = sorted(
            [n for n in z.namelist() if re.match(r"^ppt/slides/slide\d+\.xml$", n)],
            key=lambda x: int(re.search(r"slide(\d+)\.xml", x).group(1))
        )
        img_counter = 0
        for idx, sfile in enumerate(slide_files, 1):
            blocks.append({'type': 'heading', 'text': f"Slayt {idx}"})
            s_root = ET.fromstring(z.read(sfile))
            for p in s_root.findall('.//a:p', NS):
                t = "".join([x.text for x in p.findall('.//a:t', NS) if x.text]).strip()
                if t:
                    blocks.append({'type': 'text', 'text': t})

            rels_file = f"ppt/slides/_rels/{os.path.basename(sfile)}.rels"
            if rels_file in z.namelist():
                r_root = ET.fromstring(z.read(rels_file))
                for rel in r_root:
                    target = rel.attrib.get('Target', '')
                    if 'media/' in target:
                        mpath = 'ppt/media/' + os.path.basename(target)
                        ext = os.path.splitext(mpath)[1].lower()
                        if mpath in z.namelist() and ext in ('.png', '.jpg', '.jpeg', '.bmp'):
                            img_counter += 1
                            fname = f"slide_{idx:02d}_img_{img_counter:03d}{ext}"
                            out_path = os.path.join(doc_img_dir, fname)
                            if not os.path.exists(out_path):
                                with open(out_path, "wb") as f:
                                    f.write(z.read(mpath))
                            blocks.append({'type': 'image', 'image': f"{doc_id}/{fname}", 'ocr_text': ''})
    return blocks


def _extract_xlsx(filepath):
    blocks = []
    with zipfile.ZipFile(filepath, 'r') as z:
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            ss_root = ET.fromstring(z.read('xl/sharedStrings.xml'))
            for si in ss_root.findall('.//s:si', NS):
                shared.append("".join([t.text for t in si.findall('.//s:t', NS) if t.text]))

        sheets = sorted([n for n in z.namelist() if re.match(r"^xl/worksheets/sheet\d+\.xml$", n)])
        for s_idx, sh in enumerate(sheets, 1):
            blocks.append({'type': 'heading', 'text': f"Tablo / Sayfa {s_idx}"})
            sh_root = ET.fromstring(z.read(sh))
            rows = []
            for row in sh_root.findall('.//s:row', NS):
                vals = []
                for c in row.findall('./s:c', NS):
                    ctype = c.attrib.get('t', '')
                    v = c.find('s:v', NS)
                    inline = c.find('.//s:t', NS)
                    if ctype == 's' and v is not None and v.text and v.text.isdigit():
                        idx = int(v.text)
                        vals.append(shared[idx] if idx < len(shared) else '')
                    elif inline is not None and inline.text:
                        vals.append(inline.text)
                    elif v is not None and v.text:
                        vals.append(v.text)
                    else:
                        vals.append('')
                if any(vals):
                    rows.append(vals)
            if rows:
                blocks.append({'type': 'table', 'rows': rows})
    return blocks


def _run_offline_ocr(force_ocr=False):
    cache = {}
    if os.path.exists(OCR_CACHE_FILE):
        try:
            with open(OCR_CACHE_FILE, "r", encoding="utf-8-sig") as f:
                cache = json.load(f)
        except Exception:
            cache = {}

    if cache and not force_ocr:
        return cache

    ps_script = os.path.join(config.ROOT_DIR, "setup", "ocr_images.ps1")
    if not os.path.exists(ps_script) or not os.path.isdir(KB_IMAGES_DIR):
        return cache

    try:
        subprocess.run(
            [
                "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", ps_script,
                "-ImagesRoot", KB_IMAGES_DIR,
                "-OutputJson", OCR_CACHE_FILE
            ],
            capture_output=True,
            text=True,
            timeout=240
        )
        if os.path.exists(OCR_CACHE_FILE):
            with open(OCR_CACHE_FILE, "r", encoding="utf-8-sig") as f:
                cache = json.load(f)
    except Exception as e:
        print(f"[OCR UYARI] {e}")
    return cache


def _blocks_to_sections_and_markdown(doc_title, doc_id, blocks, ocr_map):
    """
    Blokları konu başlıklarına göre ayrıştırır ve her bölüm içinde adım-tablo-görsel
    sırasını ('flow') birebir korur.
    """
    sections = []
    cur_sec = {
        'heading': "Genel Bakış ve Tanım",
        'flow': [],
        'steps': [],
        'tables': [],
        'images': [],
        'ocr_texts': []
    }
    md_lines = [f"# {doc_title}\n"]

    def _flush_section():
        nonlocal cur_sec
        if cur_sec['steps'] or cur_sec['tables'] or cur_sec['images']:
            sections.append(cur_sec)

    for b in blocks:
        btype = b['type']
        if btype == 'heading':
            h_text = b['text'].strip()
            if h_text.lower() == doc_title.lower():
                continue
            if cur_sec['steps'] or cur_sec['tables'] or cur_sec['images']:
                _flush_section()
                cur_sec = {
                    'heading': h_text,
                    'flow': [],
                    'steps': [],
                    'tables': [],
                    'images': [],
                    'ocr_texts': []
                }
            else:
                cur_sec['heading'] = h_text
            md_lines.append(f"\n## {h_text}\n")

        elif btype == 'text':
            cur_sec['steps'].append(b['text'])
            cur_sec['flow'].append({'type': 'step', 'text': b['text']})
            md_lines.append(f"- {b['text']}")
            # Çok uzun bölümleri (25+ adım) okunabilir alt bölümlere ayır
            if len(cur_sec['steps']) >= 25 and not cur_sec['heading'].endswith("(Devamı)"):
                prev_h = cur_sec['heading']
                _flush_section()
                cur_sec = {
                    'heading': f"{prev_h} (Devamı)",
                    'flow': [],
                    'steps': [],
                    'tables': [],
                    'images': [],
                    'ocr_texts': []
                }

        elif btype == 'table':
            cur_sec['tables'].append(b['rows'])
            cur_sec['flow'].append({'type': 'table', 'rows': b['rows']})
            md_lines.append("")
            for r_i, row in enumerate(b['rows']):
                md_lines.append("| " + " | ".join(c.replace("\n", " ") for c in row) + " |")
                if r_i == 0:
                    md_lines.append("| " + " | ".join(["---"] * len(row)) + " |")
            md_lines.append("")

        elif btype == 'image':
            img_rel = b['image']
            ocr_txt = (ocr_map.get(img_rel) or "").strip()
            img_obj = {
                'url': f"/api/assistant/image/{img_rel}",
                'rel': img_rel,
                'ocr': ocr_txt
            }
            cur_sec['images'].append(img_obj)
            cur_sec['flow'].append({'type': 'image', 'image': img_obj})
            if ocr_txt:
                cur_sec['ocr_texts'].append(ocr_txt)
            md_lines.append(f"\n![Ekran Görüntüsü](/api/assistant/image/{img_rel})")
            if ocr_txt:
                clean_ocr = re.sub(r"\s+", " ", ocr_txt)
                md_lines.append(f"> **[Görsel İçi Metin (OCR)]:** {clean_ocr}\n")

    _flush_section()
    return sections, "\n".join(md_lines)


def build_knowledge_base(source_dirs=None, run_ocr=True, force_ocr=False):
    os.makedirs(KB_DIR, exist_ok=True)
    os.makedirs(KB_IMAGES_DIR, exist_ok=True)
    os.makedirs(KB_MARKDOWN_DIR, exist_ok=True)
    os.makedirs(LOCAL_DOCS_DIR, exist_ok=True)

    dirs = source_dirs or [DEFAULT_EXTERNAL_DOCS_DIR, LOCAL_DOCS_DIR]
    doc_files = []
    seen_names = set()
    for d in dirs:
        if os.path.isdir(d):
            for fname in sorted(os.listdir(d)):
                if fname.startswith("~$"):
                    continue
                ext = os.path.splitext(fname)[1].lower()
                if ext in ('.docx', '.pptx', '.xlsx') and fname.lower() not in seen_names:
                    seen_names.add(fname.lower())
                    doc_files.append((fname, os.path.join(d, fname), ext))

    # Eğer bu bilgisayarda kaynak Word klasörü yoksa (ör: iş arkadaşının bilgisayarı)
    # ve derlenmiş kb_index.json zaten mevcutsa mevcut öğrenilmiş bilgi bankasını koru!
    if not doc_files and os.path.exists(KB_INDEX_FILE):
        with open(KB_INDEX_FILE, "r", encoding="utf-8") as kf:
            return json.load(kf)

    raw_docs = []
    for fname, fpath, ext in doc_files:
        doc_id = _slugify(fname)
        title = os.path.splitext(fname)[0].strip()
        try:
            if ext == '.docx':
                blocks = _extract_docx(fpath, doc_id)
            elif ext == '.pptx':
                blocks = _extract_pptx(fpath, doc_id)
            elif ext == '.xlsx':
                blocks = _extract_xlsx(fpath)
            else:
                blocks = []
            raw_docs.append({
                'id': doc_id,
                'filename': fname,
                'title': title,
                'blocks': blocks
            })
        except Exception as e:
            print(f"[DOC INDEX HATA] {fname}: {e}")

    ocr_map = _run_offline_ocr(force_ocr=force_ocr) if run_ocr else {}

    documents = []
    total_images = 0
    total_sections = 0

    for rdoc in raw_docs:
        sections, md_text = _blocks_to_sections_and_markdown(
            rdoc['title'], rdoc['id'], rdoc['blocks'], ocr_map
        )
        img_count = sum(len(s['images']) for s in sections)
        total_images += img_count
        total_sections += len(sections)

        md_path = os.path.join(KB_MARKDOWN_DIR, f"{rdoc['id']}.md")
        with open(md_path, "w", encoding="utf-8") as mf:
            mf.write(md_text)

        documents.append({
            'id': rdoc['id'],
            'filename': rdoc['filename'],
            'title': rdoc['title'],
            'image_count': img_count,
            'section_count': len(sections),
            'sections': sections
        })

    kb_data = {
        'updated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'doc_count': len(documents),
        'total_images': total_images,
        'total_sections': total_sections,
        'documents': documents
    }

    with open(KB_INDEX_FILE, "w", encoding="utf-8") as kf:
        json.dump(kb_data, kf, ensure_ascii=False, indent=2)

    return kb_data


if __name__ == "__main__":
    res = build_knowledge_base(run_ocr=True, force_ocr=False)
    print(f"INDEX_OK: {res['doc_count']} dokuman, {res['total_sections']} bolum, {res['total_images']} gorsel islendi.")
