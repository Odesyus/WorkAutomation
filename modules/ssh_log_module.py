# -*- coding: utf-8 -*-
"""
Web Tabanlı İnteraktif SSH Canlı Log Çekici, Profil Yöneticisi & ALM Kanıt İndirici.
- Tüm SSH sistemleri, sunucu IP/Port/Kullanıcı/Şifreleri ve hazır sorgular
  config/ssh_profiles.json dosyasında kalıcı olarak tutulur; arayüzden düzenlenebilir,
  yeni sistem/sorgu eklenip çıkarılabilir.
- Kalıcı interaktif SSH oturumu (invoke_shell) açar: İlk X sorgusunu çalıştırıp aynı oturumda
  Ctrl+C ile durdurup Y sorgusunu (veya terminalden elle komut) adım adım çalıştırabilirsiniz.
- Çekilen logları tek tıkla HP ALM kanıtı (.txt) olarak indirebilirsiniz.
"""
import os
import re
import json
import uuid
import time
import copy
import shlex
import hashlib
import threading
from datetime import datetime
import paramiko
from core import config

PROFILES_FILE = os.path.join(config.CONFIG_DIR, "ssh_profiles.json")
_PROFILES_LOCK = threading.Lock()
_SESSIONS = {}
_SESSIONS_LOCK = threading.Lock()
MAX_LOG_LINES = 6000
SESSION_TTL_SECONDS = 1800  # 30 dakika

ES_CODE_HINTS = {
    "6000": "Websheet cihaza başarılı ulaştı",
    "6100": "STATUS_ENABLED_ENTITLEMENT (VoLTE/VoWiFi TRUE)",
    "6101": "STATUS_DISABLED_ENTITLEMENT (VoLTE/VoWiFi FALSE)",
    "6102": "STATUS_INVALID_ENTITLEMENT (Yetki geçersiz)",
    "6103": "STATUS_PROVISIONING_ENTITLEMENT (VoLTE inprogress)",
    "6104": "STATUS_BIZACCT_ENTITLEMENT (Kurumsal hesap yetkisi yok)",
    "6105": "STATUS_PPACCT_ENTITLEMENT (Prepaid hesap desteklenmez)",
    "6106": "STATUS_INCOMPATIBLE_ENTITLEMENT (Geçici şebeke hatası)",
}

DEFAULT_SSH_SYSTEMS = [
    {
        "id": "es",
        "name": "ES (Entitlement Server)",
        "badge": "10.132.1.22",
        "icon": "fa-server",
        "description": "Apple/Samsung One Number, VoLTE, VoWiFi ve Magnolia eSIM logları",
        "default_host": "10.132.1.22",
        "default_port": 22,
        "default_user": "cdpadmin",
        "default_pass": "cdpadmin123",
        "actions": [
            {
                "id": "es_live_log",
                "name": "ES Canlı Log Alımı (tail -f server.log)",
                "desc": "/data/imp24/jboss/standalone/log/server.log dosyasını canlı izler.",
                "host": "10.132.1.22", "port": 22, "user": "cdpadmin", "pass": "cdpadmin123",
                "command": "cd /data/imp24/jboss/standalone/log\ntail -n 100 -f server.log",
                "needs_filter": False,
                "is_stream": True,
                "highlight_es_codes": True
            },
            {
                "id": "es_last_500",
                "name": "ES Son 500 Satır + Canlı Takip (tail -500f)",
                "desc": "Geçmiş son 500 satırı getirip canlı akışa devam eder.",
                "host": "10.132.1.22", "port": 22, "user": "cdpadmin", "pass": "cdpadmin123",
                "command": "cd /data/imp24/jboss/standalone/log\ntail -500f server.log",
                "needs_filter": False,
                "is_stream": True,
                "highlight_es_codes": True
            },
            {
                "id": "es_grep_live",
                "name": "ES MSISDN / Kelime Filtreli Canlı Log",
                "desc": "Sadece girdiğiniz MSISDN veya kelime geçen satırları canlı yakalar.",
                "host": "10.132.1.22", "port": 22, "user": "cdpadmin", "pass": "cdpadmin123",
                "command": "cd /data/imp24/jboss/standalone/log\ntail -n 300 -f server.log | grep --line-buffered -i {FILTER}",
                "needs_filter": True,
                "filter_placeholder": "Örn: 5012634456 veya checkEligibility",
                "is_stream": True,
                "highlight_es_codes": True
            },
            {
                "id": "es_grep_history",
                "name": "ES server.log İçinde Geçmiş Arama (grep)",
                "desc": "Mevcut server.log dosyasında aranan değere ait eşleşmeleri (±3 satır bağlamla) getirir.",
                "host": "10.132.1.22", "port": 22, "user": "cdpadmin", "pass": "cdpadmin123",
                "command": "cd /data/imp24/jboss/standalone/log\ngrep -n -C 3 -i {FILTER} server.log | tail -n 350",
                "needs_filter": True,
                "filter_placeholder": "Örn: 905012634456 veya 6104",
                "is_stream": False,
                "highlight_es_codes": True
            }
        ]
    },
    {
        "id": "oim",
        "name": "OIM (Online İşlemler)",
        "badge": "10.248.67.233 / .235",
        "icon": "fa-globe",
        "description": "OIM Fonksiyonel (m1-m4) ve Regresyon (m11-m12) WebLogic logları",
        "default_host": "10.248.67.233",
        "default_port": 22,
        "default_user": "testuser",
        "default_pass": "testuser123",
        "actions": [
            {
                "id": "oim_t1_m1",
                "name": "OIM Test-1 (Fonksiyonel) M1 Canlı Log (oim_m1.out)",
                "desc": "10.248.67.233 -> oim_fonksiyonel / oim_m1 canlı log akışı.",
                "host": "10.248.67.233", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_fonksiyonel/servers/oim_m1/logs\ntail -n 100 -f oim_m1.out",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "oim_t1_m2",
                "name": "OIM Test-1 (Fonksiyonel) M2 Canlı Log (oim_m2.out)",
                "desc": "10.248.67.233 -> oim_fonksiyonel / oim_m2 canlı log akışı.",
                "host": "10.248.67.233", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_fonksiyonel/servers/oim_m2/logs\ntail -n 100 -f oim_m2.out",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "oim_t1_m3",
                "name": "OIM Test-1 (Fonksiyonel) M3 Canlı Log (oim_m3.out)",
                "desc": "10.248.67.233 -> oim_fonksiyonel / oim_m3 canlı log akışı.",
                "host": "10.248.67.233", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_fonksiyonel/servers/oim_m3/logs\ntail -n 100 -f oim_m3.out",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "oim_t1_m4",
                "name": "OIM Test-1 (Fonksiyonel) M4 Canlı Log (oim_m4.out)",
                "desc": "10.248.67.233 -> oim_fonksiyonel / oim_m4 canlı log akışı.",
                "host": "10.248.67.233", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_fonksiyonel/servers/oim_m4/logs\ntail -n 100 -f oim_m4.out",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "oim_t3_m11",
                "name": "OIM Test-3 (Regresyon) M11 Canlı Log (oim_m11.out)",
                "desc": "10.248.67.235 -> oim_reg / oim_m11 canlı log akışı.",
                "host": "10.248.67.235", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_reg/servers/oim_m11/logs\ntail -n 100 -f oim_m11.out",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "oim_t3_m12",
                "name": "OIM Test-3 (Regresyon) M12 Canlı Log (oim_m12.out)",
                "desc": "10.248.67.235 -> oim_reg / oim_m12 canlı log akışı.",
                "host": "10.248.67.235", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_reg/servers/oim_m11/logs\ntail -n 100 -f oim_m12.out",
                "needs_filter": False, "is_stream": True
            }
        ]
    },
    {
        "id": "moim",
        "name": "MOIM (Mobil Online İşlemler)",
        "badge": "10.248.72.174 / .70.123",
        "icon": "fa-mobile-screen",
        "description": "MOIM Test-1 (pars_domain) ve Test-3 (moim_reg) Backend logları",
        "default_host": "10.248.72.174",
        "default_port": 22,
        "default_user": "testuser",
        "default_pass": "testuser123",
        "actions": [
            {
                "id": "moim_t1_8023",
                "name": "MOIM Test-1 Backend Canlı Log (pars_pars_8023.log)",
                "desc": "10.248.72.174 -> /appdata/Oracle_12C/domains/pars_domain/logs",
                "host": "10.248.72.174", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle_12C/domains/pars_domain/logs\ntail -n 100 -f pars_pars_8023.log",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "moim_t1_ls",
                "name": "MOIM Test-1 Log Dosyalarını Listele (Portlar)",
                "desc": "pars_domain/logs dizinindeki güncel port loglarını listeler.",
                "host": "10.248.72.174", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/Oracle_12C/domains/pars_domain/logs\nls -ltr pars_pars_*.log | tail -n 25",
                "needs_filter": False, "is_stream": False
            },
            {
                "id": "moim_t3_m11",
                "name": "MOIM Test-3 (Regresyon) Canlı Log (pars_macs_m11.log)",
                "desc": "10.248.70.123 -> moim_reg/logs canlı akışı.",
                "host": "10.248.70.123", "port": 22, "user": "testuser", "pass": "testuser123",
                "command": "cd /appdata/moim_reg/Oracle/Middleware/Oracle_Home/user_projects/domains/moim_reg/logs\ntail -n 100 -f pars_macs_m11.log",
                "needs_filter": False, "is_stream": True
            }
        ]
    },
    {
        "id": "map_gw",
        "name": "MAP-GW",
        "badge": "10.248.70.103",
        "icon": "fa-network-wired",
        "description": "MAP-GW Servlet log takibi ve SendATI4LTE curl sorgusu",
        "default_host": "10.248.70.103",
        "default_port": 22,
        "default_user": "appuser",
        "default_pass": "Appuser123",
        "actions": [
            {
                "id": "mapgw_live_log",
                "name": "MAP-GW Servlet Canlı Log (mapgwservlet.log)",
                "desc": "/appdata/logs/servlet/mapgwservlet.log dosyasını canlı izler.",
                "host": "10.248.70.103", "port": 22, "user": "appuser", "pass": "Appuser123",
                "command": "cd /appdata/logs/servlet\ntail -n 100 -f mapgwservlet.log",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "mapgw_grep_log",
                "name": "MAP-GW MSISDN Filtreli Log Arama",
                "desc": "mapgwservlet.log içinde belirtilen MSISDN'in request/response kayıtlarını getirir.",
                "host": "10.248.70.103", "port": 22, "user": "appuser", "pass": "Appuser123",
                "command": "cd /appdata/logs/servlet\ngrep -n -C 3 -i {FILTER} mapgwservlet.log | tail -n 300",
                "needs_filter": True,
                "filter_placeholder": "Örn: 905538173261",
                "is_stream": False
            },
            {
                "id": "mapgw_curl_ati4lte",
                "name": "MAP-GW SendATI4LTE Curl Sorgusu Çalıştır",
                "desc": "Girilen 905XXXXXXXXX numarası için doğrudan SendATI4LTE XML sorgusu atar.",
                "host": "10.248.70.103", "port": 22, "user": "appuser", "pass": "Appuser123",
                "command": "curl -sS --location 'http://10.248.70.103:8080/servlet/servletler' --header 'Content-Type: application/xml' --data '<request operation=\"SendATI4LTE\" ref=\"test1234\"><msisdn>{RAW_MSISDN}</msisdn></request>'",
                "needs_filter": True,
                "filter_placeholder": "Örn: 905538173261 (veya 5538173261)",
                "is_stream": False
            }
        ]
    },
    {
        "id": "acr_sct_pcfs",
        "name": "ACR / SCT / PCFS / RBT",
        "badge": "10.248.97.54",
        "icon": "fa-phone-slash",
        "description": "Argela Zubat00mat0 uygulama logları ve CDR kayıtları",
        "default_host": "10.248.97.54",
        "default_port": 22,
        "default_user": "appuser",
        "default_pass": "2v22qJD5JmxdQU!",
        "actions": [
            {
                "id": "argela_sct_acr_live",
                "name": "SCT & ACR Son Uygulama Logu Canlı (SCT_CC*)",
                "desc": "/appdata/appuser/argela_sw/deploy/LOGS dizinindeki en güncel SCT_CC logunu canlı izler.",
                "host": "10.248.97.54", "port": 22, "user": "appuser", "pass": "2v22qJD5JmxdQU!",
                "command": "cd /appdata/appuser/argela_sw/deploy/LOGS\nf=$(ls -t SCT_CC* 2>/dev/null | head -n 1)\ntail -n 100 -f \"$f\"",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "argela_logs_ls",
                "name": "Tüm Argela Log Dosyalarını Listele (LOGS)",
                "desc": "ACR, SCT, PCFS ve RBT log dosyalarını tarihe göre listeler.",
                "host": "10.248.97.54", "port": 22, "user": "appuser", "pass": "2v22qJD5JmxdQU!",
                "command": "cd /appdata/appuser/argela_sw/deploy/LOGS\nls -ltr | tail -n 30",
                "needs_filter": False, "is_stream": False
            },
            {
                "id": "argela_sct_cdr",
                "name": "SCT & ACR Güncel Call CDR Kontrolü (Son 1 Saat)",
                "desc": "/appdata/appuser/argela_sw/deploy/SCT_CC/cdr dizinindeki son CDR kayıtlarını gösterir.",
                "host": "10.248.97.54", "port": 22, "user": "appuser", "pass": "2v22qJD5JmxdQU!",
                "command": "cd /appdata/appuser/argela_sw/deploy/SCT_CC/cdr\nls -ltr | tail -n 20",
                "needs_filter": False, "is_stream": False
            },
            {
                "id": "argela_pcfs_cdr",
                "name": "PCFS Güncel Call CDR Kontrolü (Son 1 Saat)",
                "desc": "/appdata/appuser/argela_sw/deploy/PCFS/cdr dizinindeki son CDR kayıtlarını gösterir.",
                "host": "10.248.97.54", "port": 22, "user": "appuser", "pass": "2v22qJD5JmxdQU!",
                "command": "cd /appdata/appuser/argela_sw/deploy/PCFS/cdr\nls -ltr | tail -n 20",
                "needs_filter": False, "is_stream": False
            }
        ]
    },
    {
        "id": "cmas",
        "name": "CMAS (Hücre Yayını)",
        "badge": "10.248.99.42 / .31",
        "icon": "fa-tower-broadcast",
        "description": "CMAS cluster servis durumu (pcs status) ve RabbitMQ kuyruk yönetimi",
        "default_host": "10.248.99.42",
        "default_port": 22,
        "default_user": "cmasuser",
        "default_pass": "cmas123",
        "actions": [
            {
                "id": "cmas_pcs_status",
                "name": "CMAS Cluster Servis Durumu (sudo pcs status)",
                "desc": "10.248.99.42 makinesinde aktif/pasif CMAS servislerini listeler.",
                "host": "10.248.99.42", "port": 22, "user": "cmasuser", "pass": "cmas123",
                "command": "echo cmas123 | sudo -S pcs status",
                "needs_filter": False, "is_stream": False
            },
            {
                "id": "cmas_rabbit_list",
                "name": "RabbitMQ Kuyruklarını Listele (list_queues)",
                "desc": "Bekleyen CMAS mesaj kuyruklarını listeler.",
                "host": "10.248.99.42", "port": 22, "user": "cmasuser", "pass": "cmas123",
                "command": "echo cmas123 | sudo -S rabbitmqctl list_queues",
                "needs_filter": False, "is_stream": False
            },
            {
                "id": "cmas_rabbit_purge_4g",
                "name": "RabbitMQ 4G Kuyruğunu Temizle (purge_queue 4G)",
                "desc": "4G kuyruğunda takılı kalan mesajları temizler.",
                "host": "10.248.99.42", "port": 22, "user": "cmasuser", "pass": "cmas123",
                "command": "echo cmas123 | sudo -S rabbitmqctl purge_queue 4G",
                "needs_filter": False, "is_stream": False
            }
        ]
    },
    {
        "id": "smsc",
        "name": "SMSC (A2P / P2P)",
        "badge": "10.248.78.149 / .139",
        "icon": "fa-comment-sms",
        "description": "SMSC A2P & P2P log, anlık CDR ve EDR akışları",
        "default_host": "10.248.78.149",
        "default_port": 22,
        "default_user": "coeadmin",
        "default_pass": "T3l3Vcp@2021!",
        "actions": [
            {
                "id": "smsc_a2p_live",
                "name": "SMSC A2P Test-1 Son Log Canlı (cluster_7_a2p)",
                "desc": "10.248.78.149 -> /space/log/cluster_7_a2p/logs son log dosyası.",
                "host": "10.248.78.149", "port": 22, "user": "coeadmin", "pass": "T3l3Vcp@2021!",
                "command": "cd /space/log/cluster_7_a2p/logs\nf=$(ls -t | head -n 1)\ntail -n 100 -f \"$f\"",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "smsc_a2p_cdr",
                "name": "SMSC A2P Anlık CDR (spill)",
                "desc": "/space/cdr/smsc/spill/ChargingServiceName/0 anlık CDR akışı.",
                "host": "10.248.78.149", "port": 22, "user": "coeadmin", "pass": "T3l3Vcp@2021!",
                "command": "cd /space/cdr/smsc/spill/ChargingServiceName/0\nf=$(ls -t | head -n 1)\ntail -n 50 -f \"$f\"",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "smsc_a2p_edr",
                "name": "SMSC A2P EDR Canlı (SmscCdr.smsscappt00)",
                "desc": "/space/edr/smsc/eventcdr/SmscCdr.smsscappt00 canlı izleme.",
                "host": "10.248.78.149", "port": 22, "user": "coeadmin", "pass": "T3l3Vcp@2021!",
                "command": "cd /space/edr/smsc/eventcdr\ntail -n 100 -f SmscCdr.smsscappt00",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "smsc_p2p_live",
                "name": "SMSC P2P Test-1 Son Log Canlı (cluster_7_p2p)",
                "desc": "10.248.78.139 -> /space/log/cluster_7_p2p/logs son log dosyası.",
                "host": "10.248.78.139", "port": 22, "user": "coeadmin", "pass": "T3l3Vcp@2021!999",
                "command": "cd /space/log/cluster_7_p2p/logs\nf=$(ls -t | head -n 1)\ntail -n 100 -f \"$f\"",
                "needs_filter": False, "is_stream": True
            }
        ]
    },
    {
        "id": "btk_jrt",
        "name": "BTK JRT (Kriz Anonsu)",
        "badge": "10.245.57.34",
        "icon": "fa-bullhorn",
        "description": "BTK JRT uygulama logları ve Postpaid/Prepaid/MVPN CDR dizinleri",
        "default_host": "10.245.57.34",
        "default_port": 22,
        "default_user": "root",
        "default_pass": "ertanse123*",
        "actions": [
            {
                "id": "jrt_logs_ls",
                "name": "BTK JRT Log Dosyalarını Listele (/argela/deploy/LOGS)",
                "desc": "10.245.57.34 üzerindeki son log dosyalarını listeler.",
                "host": "10.245.57.34", "port": 22, "user": "root", "pass": "ertanse123*",
                "command": "cd /argela/deploy/LOGS\nls -ltr | tail -n 25",
                "needs_filter": False, "is_stream": False
            },
            {
                "id": "jrt_cdr_post",
                "name": "Postpaid JRT CDR Listele (/argela_data/CDR/POST_JRT_OCS)",
                "desc": "Postpaid kriz anonsu son CDR dosyalarını listeler.",
                "host": "10.245.57.34", "port": 22, "user": "root", "pass": "ertanse123*",
                "command": "cd /argela_data/CDR/POST_JRT_OCS\nls -ltr | tail -n 20",
                "needs_filter": False, "is_stream": False
            },
            {
                "id": "jrt_cdr_mvpn",
                "name": "MVPN JRT CDR Listele (/argela_data/CDR/MVPN_OCS)",
                "desc": "MVPN kurumsal kriz anonsu son CDR dosyalarını listeler.",
                "host": "10.245.57.34", "port": 22, "user": "root", "pass": "ertanse123*",
                "command": "cd /argela_data/CDR/MVPN_OCS\nls -ltr | tail -n 20",
                "needs_filter": False, "is_stream": False
            }
        ]
    },
    {
        "id": "konumlandirma",
        "name": "Konumlandırma (ENL/NLG)",
        "badge": "10.248.69.115 / .26",
        "icon": "fa-location-dot",
        "description": "ENL Test1 & Test2 NLG fdspm.log canlı izleme",
        "default_host": "10.248.69.115",
        "default_port": 22,
        "default_user": "mpcadmin",
        "default_pass": "Mpc_adm123",
        "actions": [
            {
                "id": "enl_t2_fdspm",
                "name": "Test2-NLG Canlı Log (fdspm.log)",
                "desc": "10.248.69.115 -> /var/opt/fds/logs/fdspm.log canlı izleme.",
                "host": "10.248.69.115", "port": 22, "user": "mpcadmin", "pass": "Mpc_adm123",
                "command": "cd /var/opt/fds/logs\ntail -n 100 -f fdspm.log",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "enl_t1_fdspm",
                "name": "Test1-NLG Canlı Log (fdspm.log)",
                "desc": "10.248.69.26 -> /var/opt/fds/logs/fdspm.log canlı izleme.",
                "host": "10.248.69.26", "port": 22, "user": "mpcadmin", "pass": "Mpc_adm123",
                "command": "cd /var/opt/fds/logs\ntail -n 100 -f fdspm.log",
                "needs_filter": False, "is_stream": True
            }
        ]
    },
    {
        "id": "centrex",
        "name": "Centrex (Kurumsal OIM)",
        "badge": "10.248.67.237 / .248",
        "icon": "fa-building",
        "description": "Centrex mps_faz1.log ve iwis.log canlı takibi",
        "default_host": "10.248.67.237",
        "default_port": 22,
        "default_user": "oimtest",
        "default_pass": "oimtest123",
        "actions": [
            {
                "id": "centrex_t1_mps",
                "name": "Centrex Test-1 mps_faz1.log Canlı",
                "desc": "10.248.67.237 -> /appdata/domains/oim_test1/mps_faz1.log",
                "host": "10.248.67.237", "port": 22, "user": "oimtest", "pass": "oimtest123",
                "command": "cd /appdata/domains/oim_test1\ntail -n 100 -f mps_faz1.log",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "centrex_t1_iwis",
                "name": "Centrex Test-1 iwis.log Canlı",
                "desc": "10.248.67.237 -> /appdata/domains/oim_test1/iwis.log",
                "host": "10.248.67.237", "port": 22, "user": "oimtest", "pass": "oimtest123",
                "command": "cd /appdata/domains/oim_test1\ntail -n 100 -f iwis.log",
                "needs_filter": False, "is_stream": True
            },
            {
                "id": "centrex_t3_mps",
                "name": "Centrex Test-3 (Regresyon) mps_faz1.log Canlı",
                "desc": "10.248.67.248 -> /appdata/domains/oim_test3/mps_faz1.log",
                "host": "10.248.67.248", "port": 22, "user": "oimtest", "pass": "oimtest123",
                "command": "cd /appdata/domains/oim_test3\ntail -n 100 -f mps_faz1.log",
                "needs_filter": False, "is_stream": True
            }
        ]
    },
    {
        "id": "asb",
        "name": "ASB (FWA / Magnet / Servis)",
        "badge": "10.248.68.165 / .164",
        "icon": "fa-diagram-project",
        "description": "ASB Fonksiyonel (10.248.68.165) & Regresyon (10.248.68.164) osb_m01_n*_app.log sorguları",
        "default_host": "10.248.68.165",
        "default_port": 22,
        "default_user": "",
        "default_pass": "",
        "actions": [
            {
                "id": "asb_fonk_grep",
                "name": "ASB Fonksiyonel MSISDN Grep (osb_m01_n*_app.log)",
                "desc": "10.248.68.165 üzerinde girilen MSISDN için osb_m01_n*_app.log kayıtlarını çeker.",
                "host": "10.248.68.165", "port": 22, "user": "", "pass": "",
                "command": "grep -n -i {FILTER} osb_m01_n*_app.log | tail -n 300",
                "needs_filter": True,
                "filter_placeholder": "Örn: 5513599452 (data numarası)",
                "is_stream": False
            },
            {
                "id": "asb_fonk_live",
                "name": "ASB Fonksiyonel Canlı Log (tail -f osb_m01_n*_app.log)",
                "desc": "10.248.68.165 üzerindeki osb_m01_n*_app.log dosyalarını canlı izler.",
                "host": "10.248.68.165", "port": 22, "user": "", "pass": "",
                "command": "tail -n 50 -f osb_m01_n*_app.log",
                "needs_filter": False,
                "is_stream": True
            },
            {
                "id": "asb_reg_grep",
                "name": "ASB Regresyon MSISDN Grep (osb_m01_n*_app.log)",
                "desc": "10.248.68.164 üzerinde girilen MSISDN için osb_m01_n*_app.log kayıtlarını çeker.",
                "host": "10.248.68.164", "port": 22, "user": "", "pass": "",
                "command": "grep -n -i {FILTER} osb_m01_n*_app.log | tail -n 300",
                "needs_filter": True,
                "filter_placeholder": "Örn: 5513599452 (data numarası)",
                "is_stream": False
            },
            {
                "id": "asb_reg_live",
                "name": "ASB Regresyon Canlı Log (tail -f osb_m01_n*_app.log)",
                "desc": "10.248.68.164 üzerindeki osb_m01_n*_app.log dosyalarını canlı izler.",
                "host": "10.248.68.164", "port": 22, "user": "", "pass": "",
                "command": "tail -n 50 -f osb_m01_n*_app.log",
                "needs_filter": False,
                "is_stream": True
            }
        ]
    }
]


# ============================================================================
# KALICI SSH PROFİL YÖNETİMİ (config/ssh_profiles.json)
# ============================================================================

def _save_profiles_unlocked(profiles):
    os.makedirs(os.path.dirname(PROFILES_FILE), exist_ok=True)
    with open(PROFILES_FILE, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)


def load_profiles():
    """config/ssh_profiles.json dosyasından tüm SSH sistem ve sorgularını yükler."""
    with _PROFILES_LOCK:
        if not os.path.exists(PROFILES_FILE):
            defaults = copy.deepcopy(DEFAULT_SSH_SYSTEMS)
            _save_profiles_unlocked(defaults)
            return defaults
        try:
            with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and len(data) > 0:
                    return data
        except Exception as e:
            print(f"[SSH PROFIL OKUMA HATASI] {e}")
        defaults = copy.deepcopy(DEFAULT_SSH_SYSTEMS)
        _save_profiles_unlocked(defaults)
        return defaults


def get_public_systems():
    """Frontend için sistem ve sorgu listesini (düzenleme için mevcut alanlarla) döndürür."""
    profiles = load_profiles()
    out = []
    for sys_item in profiles:
        actions_pub = []
        for act in sys_item.get("actions", []):
            cmd_str = act.get("command", "")
            has_placeholder = ("{FILTER}" in cmd_str) or ("{RAW_MSISDN}" in cmd_str)
            actions_pub.append({
                "id": act.get("id", ""),
                "name": act.get("name", ""),
                "desc": act.get("desc", ""),
                "host": act.get("host", sys_item.get("default_host", "")),
                "port": int(act.get("port", sys_item.get("default_port", 22)) or 22),
                "user": act.get("user", sys_item.get("default_user", "")),
                "pass": act.get("pass", sys_item.get("default_pass", "")),
                "command": cmd_str,
                "needs_filter": bool(act.get("needs_filter", False)) or has_placeholder,
                "filter_placeholder": act.get("filter_placeholder", "Parametre / MSISDN / TID giriniz..."),
                "is_stream": bool(act.get("is_stream", True)),
                "highlight_es_codes": bool(act.get("highlight_es_codes", False)),
            })
        out.append({
            "id": sys_item.get("id", ""),
            "name": sys_item.get("name", ""),
            "badge": sys_item.get("badge", sys_item.get("default_host", "")),
            "icon": sys_item.get("icon", "fa-server"),
            "description": sys_item.get("description", ""),
            "default_host": sys_item.get("default_host", ""),
            "default_port": int(sys_item.get("default_port", 22) or 22),
            "default_user": sys_item.get("default_user", ""),
            "default_pass": sys_item.get("default_pass", ""),
            "actions": actions_pub,
        })
    return out


def upsert_system(data: dict):
    """Yeni bir SSH sistemi ekler veya mevcut sistemin IP/Kullanıcı/Şifre/Ad bilgilerini günceller."""
    name = str(data.get("name", "")).strip()
    if not name:
        return {"success": False, "error": "Sistem adı boş olamaz."}

    sys_id = str(data.get("id", "")).strip()
    default_host = str(data.get("default_host", "")).strip()
    default_port = int(data.get("default_port", 22) or 22)
    default_user = str(data.get("default_user", "")).strip()
    default_pass = str(data.get("default_pass", "")).strip()
    badge = str(data.get("badge", "")).strip() or default_host or "Özel SSH"
    icon = str(data.get("icon", "")).strip() or "fa-server"
    description = str(data.get("description", "")).strip()
    apply_to_actions = bool(data.get("apply_to_actions", False))

    with _PROFILES_LOCK:
        profiles = []
        if os.path.exists(PROFILES_FILE):
            with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                profiles = json.load(f)
        else:
            profiles = copy.deepcopy(DEFAULT_SSH_SYSTEMS)

        existing = next((s for s in profiles if s.get("id") == sys_id), None) if sys_id else None
        if existing:
            existing["name"] = name
            existing["badge"] = badge
            existing["icon"] = icon
            existing["description"] = description
            existing["default_host"] = default_host
            existing["default_port"] = default_port
            existing["default_user"] = default_user
            existing["default_pass"] = default_pass
            if apply_to_actions:
                for act in existing.get("actions", []):
                    if default_host:
                        act["host"] = default_host
                    act["port"] = default_port
                    act["user"] = default_user
                    act["pass"] = default_pass
            saved_id = existing["id"]
        else:
            slug = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or "ssh_sys"
            saved_id = f"{slug}_{uuid.uuid4().hex[:5]}"
            profiles.append({
                "id": saved_id,
                "name": name,
                "badge": badge,
                "icon": icon,
                "description": description or f"{default_host} SSH bağlantısı",
                "default_host": default_host,
                "default_port": default_port,
                "default_user": default_user,
                "default_pass": default_pass,
                "actions": []
            })

        _save_profiles_unlocked(profiles)
    return {"success": True, "system_id": saved_id, "systems": get_public_systems()}


def delete_system(system_id: str):
    """Belirli bir SSH sistemini siler."""
    with _PROFILES_LOCK:
        profiles = json.load(open(PROFILES_FILE, "r", encoding="utf-8")) if os.path.exists(PROFILES_FILE) else copy.deepcopy(DEFAULT_SSH_SYSTEMS)
        new_profiles = [s for s in profiles if s.get("id") != system_id]
        if len(new_profiles) == len(profiles):
            return {"success": False, "error": "Sistem bulunamadı."}
        _save_profiles_unlocked(new_profiles)
    return {"success": True, "systems": get_public_systems()}


def upsert_action(system_id: str, data: dict):
    """Belirli bir sistem altına yeni sorgu/adım zinciri ekler veya mevcut sorguyu günceller."""
    name = str(data.get("name", "")).strip()
    command = str(data.get("command", "")).strip()
    if not name or not command:
        return {"success": False, "error": "Sorgu adı ve çalıştırılacak komut(lar) boş olamaz."}

    act_id = str(data.get("id", "")).strip()
    desc = str(data.get("desc", "")).strip()
    host = str(data.get("host", "")).strip()
    port = int(data.get("port", 22) or 22)
    user = str(data.get("user", "")).strip()
    password = str(data.get("pass", "")).strip()
    needs_filter = bool(data.get("needs_filter", False)) or ("{FILTER}" in command) or ("{RAW_MSISDN}" in command)
    filter_placeholder = str(data.get("filter_placeholder", "")).strip() or "Parametre / MSISDN / TID giriniz..."
    is_stream = bool(data.get("is_stream", False))

    with _PROFILES_LOCK:
        profiles = json.load(open(PROFILES_FILE, "r", encoding="utf-8")) if os.path.exists(PROFILES_FILE) else copy.deepcopy(DEFAULT_SSH_SYSTEMS)
        target_sys = next((s for s in profiles if s.get("id") == system_id), None)
        if not target_sys:
            return {"success": False, "error": "İlgili sistem bulunamadı."}

        eff_host = host or target_sys.get("default_host", "")
        eff_user = user if user != "" else target_sys.get("default_user", "")
        eff_pass = password if password != "" else target_sys.get("default_pass", "")

        actions = target_sys.setdefault("actions", [])
        existing = next((a for a in actions if a.get("id") == act_id), None) if act_id else None
        if existing:
            existing.update({
                "name": name,
                "desc": desc,
                "host": eff_host,
                "port": port,
                "user": eff_user,
                "pass": eff_pass,
                "command": command,
                "needs_filter": needs_filter,
                "filter_placeholder": filter_placeholder,
                "is_stream": is_stream,
            })
            saved_act_id = existing["id"]
        else:
            saved_act_id = f"act_{uuid.uuid4().hex[:8]}"
            actions.append({
                "id": saved_act_id,
                "name": name,
                "desc": desc or f"{eff_host} üzerinde özel komut",
                "host": eff_host,
                "port": port,
                "user": eff_user,
                "pass": eff_pass,
                "command": command,
                "needs_filter": needs_filter,
                "filter_placeholder": filter_placeholder,
                "is_stream": is_stream,
                "highlight_es_codes": system_id == "es",
            })

        _save_profiles_unlocked(profiles)
    return {"success": True, "action_id": saved_act_id, "systems": get_public_systems()}


def delete_action(system_id: str, action_id: str):
    """Belirli bir sistemden bir sorguyu siler."""
    with _PROFILES_LOCK:
        profiles = json.load(open(PROFILES_FILE, "r", encoding="utf-8")) if os.path.exists(PROFILES_FILE) else copy.deepcopy(DEFAULT_SSH_SYSTEMS)
        target_sys = next((s for s in profiles if s.get("id") == system_id), None)
        if not target_sys:
            return {"success": False, "error": "Sistem bulunamadı."}
        old_len = len(target_sys.get("actions", []))
        target_sys["actions"] = [a for a in target_sys.get("actions", []) if a.get("id") != action_id]
        if len(target_sys["actions"]) == old_len:
            return {"success": False, "error": "Sorgu bulunamadı."}
        _save_profiles_unlocked(profiles)
    return {"success": True, "systems": get_public_systems()}


# ============================================================================
# İNTERAKTİF SSH OTURUM MOTORU (ADIM ADIM KOMUT + CANLI LOG AKIŞI)
# ============================================================================

def _find_action(system_id: str, action_id: str):
    for sys_item in load_profiles():
        if sys_item.get("id") == system_id:
            for act in sys_item.get("actions", []):
                if act.get("id") == action_id:
                    return sys_item, act
            return sys_item, None
    return None, None


def _cleanup_old_sessions():
    now = time.time()
    to_stop = []
    with _SESSIONS_LOCK:
        for sid, sess in list(_SESSIONS.items()):
            if now - sess.get("last_poll", sess["created_at"]) > SESSION_TTL_SECONDS:
                to_stop.append(sid)
    for sid in to_stop:
        stop_session(sid, remove=True)


def _annotate_line(line: str, highlight_es: bool = False) -> str:
    if not highlight_es:
        return line
    for code, desc in ES_CODE_HINTS.items():
        if re.search(rf'(?:status|code|result|entitlement)[^0-9]{{0,12}}\b{code}\b|\b{code}\b', line, re.IGNORECASE):
            if f"[{code}:" not in line:
                return f"{line}   <<< [{code}: {desc}]"
            break
    return line


def _build_steps(command_text: str, filter_text: str = ""):
    """Çok satırlı komut metnini parametre yerleştirilmiş adım listesine çevirir."""
    f_clean = (filter_text or "").strip()
    steps = []
    for raw_line in (command_text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "{RAW_MSISDN}" in line:
            digits = re.sub(r"\D+", "", f_clean)
            if len(digits) == 10 and digits.startswith("5"):
                digits = "90" + digits
            elif len(digits) == 11 and digits.startswith("05"):
                digits = "9" + digits
            line = line.replace("{RAW_MSISDN}", digits or f_clean)
        if "{FILTER}" in line:
            line = line.replace("{FILTER}", shlex.quote(f_clean))
        steps.append(line)
    return steps


def _append_session_lines(session_id: str, text: str, highlight_es: bool = False):
    with _SESSIONS_LOCK:
        sess = _SESSIONS.get(session_id)
        if not sess:
            return
        for raw_l in text.splitlines():
            clean_l = re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]', '', raw_l)
            clean_l = re.sub(r'\x1b\][^\x07]*\x07', '', clean_l).rstrip('\r')
            if not clean_l and len(sess["lines"]) > 0 and not sess["lines"][-1]:
                continue
            sess["lines"].append(_annotate_line(clean_l, highlight_es=highlight_es))
        if len(sess["lines"]) > MAX_LOG_LINES:
            overflow = len(sess["lines"]) - MAX_LOG_LINES
            del sess["lines"][:overflow]
            sess["dropped_offset"] += overflow


def _shell_worker(session_id: str, conn_info: dict, initial_steps: list):
    """Kalıcı interaktif SSH shell oturumu açar; başlangıç adımlarını çalıştırır ve yeni komutları bekler."""
    client = None
    channel = None
    highlight_es = bool(conn_info.get("highlight_es_codes", False))

    try:
        _append_session_lines(
            session_id,
            f"[BAĞLANTI] {conn_info['user']}@{conn_info['host']}:{conn_info['port']} sunucusuna interaktif SSH oturumu açılıyor...",
            highlight_es=False,
        )
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=conn_info["host"],
            port=int(conn_info.get("port", 22)),
            username=conn_info["user"],
            password=conn_info["pass"],
            timeout=20,
            banner_timeout=25,
            auth_timeout=20,
            look_for_keys=False,
            allow_agent=False,
        )
        transport = client.get_transport()
        if transport:
            transport.set_keepalive(15)

        channel = client.invoke_shell(term="xterm", width=220, height=50)
        channel.settimeout(0.4)

        with _SESSIONS_LOCK:
            sess = _SESSIONS.get(session_id)
            if not sess or sess["stop_flag"]:
                return
            sess["client"] = client
            sess["channel"] = channel
            sess["status"] = "running"

        _append_session_lines(
            session_id,
            f"[BAĞLANDI] İnteraktif SSH oturumu açık ({conn_info['user']}@{conn_info['host']}). Adım adım yeni sorgu veya komut gönderebilirsiniz.\n" + "-" * 72,
            highlight_es=False,
        )

        # İlk shell karşılama mesajının gelmesi için kısa bekleme
        time.sleep(0.5)

        # Başlangıç adımlarını sırayla gönder
        for idx, step_cmd in enumerate(initial_steps, 1):
            with _SESSIONS_LOCK:
                sess = _SESSIONS.get(session_id)
                if not sess or sess["stop_flag"]:
                    break
            _append_session_lines(session_id, f"[ADIM {idx}] $ {step_cmd}", highlight_es=False)
            channel.send(step_cmd + "\n")
            time.sleep(0.45)

        leftover = ""
        while True:
            with _SESSIONS_LOCK:
                sess = _SESSIONS.get(session_id)
                if not sess or sess["stop_flag"]:
                    break

            if channel.recv_ready():
                chunk = channel.recv(8192).decode("utf-8", errors="replace")
                if not chunk:
                    break
                combined = leftover + chunk
                parts = combined.split("\n")
                leftover = parts.pop()
                if parts:
                    _append_session_lines(session_id, "\n".join(parts), highlight_es=highlight_es)
            elif channel.closed or channel.exit_status_ready():
                if leftover.strip():
                    _append_session_lines(session_id, leftover, highlight_es=highlight_es)
                break
            else:
                if leftover and len(leftover) > 0 and leftover.endswith(("$ ", "# ", "> ", ": ")):
                    _append_session_lines(session_id, leftover, highlight_es=highlight_es)
                    leftover = ""
                time.sleep(0.12)

        with _SESSIONS_LOCK:
            sess = _SESSIONS.get(session_id)
            if sess:
                if sess["stop_flag"]:
                    sess["status"] = "stopped"
                    sess["lines"].append("-" * 72)
                    sess["lines"].append("[DURDURULDU] SSH oturumu kullanıcı tarafından kapatıldı.")
                else:
                    sess["status"] = "completed"
                    sess["lines"].append("-" * 72)
                    sess["lines"].append("[KAPANDI] Sunucu SSH bağlantısını sonlandırdı.")

    except paramiko.AuthenticationException:
        with _SESSIONS_LOCK:
            sess = _SESSIONS.get(session_id)
            if sess:
                sess["status"] = "error"
                sess["error"] = f"SSH kimlik doğrulama hatası ({conn_info['user']}@{conn_info['host']})."
                sess["lines"].append(f"[HATA] {sess['error']}")
    except Exception as e:
        err_msg = str(e).splitlines()[0] if str(e) else repr(e)
        with _SESSIONS_LOCK:
            sess = _SESSIONS.get(session_id)
            if sess:
                sess["status"] = "error"
                sess["error"] = f"SSH bağlantı hatası ({conn_info['host']}): {err_msg}"
                sess["lines"].append(f"[HATA] {sess['error']}")
                sess["lines"].append("[İPUCU] VPN bağlantınızı veya sunucu IP/kullanıcı bilgilerini kontrol edin.")
    finally:
        try:
            if channel:
                channel.close()
        except Exception:
            pass
        try:
            if client:
                client.close()
        except Exception:
            pass
        with _SESSIONS_LOCK:
            sess = _SESSIONS.get(session_id)
            if sess:
                sess["client"] = None
                sess["channel"] = None


def start_session(system_id: str, action_id: str = "", filter_text: str = "", custom_user: str = "", custom_pass: str = "", custom_host: str = "", custom_port: int = None):
    """Yeni bir kalıcı interaktif SSH oturumu başlatır (isteğe bağlı ilk sorgu adımlarıyla)."""
    _cleanup_old_sessions()
    sys_item, act = _find_action(system_id, action_id)
    if not sys_item:
        return {"success": False, "error": "Geçersiz sistem seçildi."}

    if act and act.get("needs_filter") and not (filter_text or "").strip():
        return {"success": False, "error": "Bu sorgu için lütfen parametre/filtre bilgisini girin."}

    host = (custom_host or "").strip() or (act.get("host") if act else "") or sys_item.get("default_host", "")
    port = int(custom_port or (act.get("port") if act else 0) or sys_item.get("default_port", 22) or 22)
    user = (custom_user or "").strip() or (act.get("user") if act else "") or sys_item.get("default_user", "")
    password = (custom_pass or "").strip() or (act.get("pass") if act else "") or sys_item.get("default_pass", "")

    if not user or not password:
        if not user:
            user = config.TESTPORTAL.get("user", "")
        if not password:
            password = config.TESTPORTAL.get("password", "")

    if not host:
        return {"success": False, "error": "Sunucu IP (Host) bilgisi boş olamaz. Lütfen sistem ayarından IP girin."}
    if not user or not password:
        return {"success": False, "error": f"{sys_item['name']} için SSH Kullanıcı Adı ve Şifre bilgisi gerekli."}

    initial_steps = _build_steps(act.get("command", ""), filter_text) if act else []
    session_id = uuid.uuid4().hex[:12]
    now_ts = time.time()

    conn_info = {
        "host": host,
        "port": port,
        "user": user,
        "pass": password,
        "highlight_es_codes": bool(act.get("highlight_es_codes", False)) if act else (system_id == "es"),
    }

    with _SESSIONS_LOCK:
        _SESSIONS[session_id] = {
            "id": session_id,
            "system_id": system_id,
            "system_name": sys_item["name"],
            "action_id": action_id,
            "action_name": act["name"] if act else "Boş İnteraktif SSH Oturumu",
            "host": host,
            "port": port,
            "user": user,
            "commands_history": list(initial_steps),
            "filter_text": (filter_text or "").strip(),
            "status": "connecting",
            "error": None,
            "lines": [],
            "dropped_offset": 0,
            "created_at": now_ts,
            "started_at_str": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_poll": now_ts,
            "stop_flag": False,
            "client": None,
            "channel": None,
        }

    th = threading.Thread(target=_shell_worker, args=(session_id, conn_info, initial_steps), daemon=True, name=f"SSHLog-{session_id}")
    th.start()

    return {
        "success": True,
        "session_id": session_id,
        "system_name": sys_item["name"],
        "action_name": _SESSIONS[session_id]["action_name"],
        "host": host,
        "port": port,
        "user": user,
        "steps": initial_steps,
    }


def send_to_session(session_id: str, command_text: str = "", system_id: str = "", action_id: str = "", filter_text: str = ""):
    """Açık olan SSH oturumunda adım adım yeni bir hazır sorgu (Y) veya elle yazılan komutu çalıştırır."""
    with _SESSIONS_LOCK:
        sess = _SESSIONS.get(session_id)
        if not sess:
            return {"success": False, "error": "Aktif SSH oturumu bulunamadı."}
        if sess["status"] != "running" or not sess.get("channel"):
            return {"success": False, "error": "SSH oturumu henüz bağlı değil veya kapatılmış."}
        channel = sess["channel"]

    steps = []
    if action_id:
        _, act = _find_action(system_id or sess["system_id"], action_id)
        if not act:
            return {"success": False, "error": "Seçilen sorgu bulunamadı."}
        if act.get("needs_filter") and not (filter_text or "").strip():
            return {"success": False, "error": "Bu sorgu için lütfen parametre/filtre bilgisini girin."}
        steps = _build_steps(act.get("command", ""), filter_text)
    else:
        steps = _build_steps(command_text, filter_text)

    if not steps:
        return {"success": False, "error": "Gönderilecek komut boş olamaz."}

    try:
        for step_cmd in steps:
            _append_session_lines(session_id, f"\n[YENİ ADIM] $ {step_cmd}", highlight_es=False)
            channel.send(step_cmd + "\n")
            with _SESSIONS_LOCK:
                if session_id in _SESSIONS:
                    _SESSIONS[session_id]["commands_history"].append(step_cmd)
            time.sleep(0.3)
        return {"success": True, "sent_steps": steps}
    except Exception as e:
        return {"success": False, "error": f"Komut gönderilemedi: {e}"}


def send_ctrl_c(session_id: str):
    """Açık SSH oturumunu kapatmadan çalışan komutu (örn. tail -f) Ctrl+C ile durdurur."""
    with _SESSIONS_LOCK:
        sess = _SESSIONS.get(session_id)
        if not sess or not sess.get("channel"):
            return {"success": False, "error": "Aktif SSH oturumu bulunamadı."}
        channel = sess["channel"]
    try:
        channel.send("\x03")
        _append_session_lines(session_id, "[Ctrl+C gönderildi — oturum açık, sonraki komutu çalıştırabilirsiniz]", highlight_es=False)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def poll_session(session_id: str, offset: int = 0):
    with _SESSIONS_LOCK:
        sess = _SESSIONS.get(session_id)
        if not sess:
            return None
        sess["last_poll"] = time.time()
        dropped = sess["dropped_offset"]
        rel_offset = max(0, int(offset) - dropped)
        new_lines = sess["lines"][rel_offset:]
        next_offset = dropped + len(sess["lines"])
        return {
            "session_id": session_id,
            "status": sess["status"],
            "error": sess["error"],
            "lines": new_lines,
            "next_offset": next_offset,
            "total_lines": next_offset,
            "host": sess["host"],
            "user": sess["user"],
            "system_name": sess["system_name"],
            "action_name": sess["action_name"],
        }


def stop_session(session_id: str, remove: bool = False):
    client = None
    channel = None
    with _SESSIONS_LOCK:
        sess = _SESSIONS.get(session_id)
        if not sess:
            return False
        sess["stop_flag"] = True
        channel = sess.get("channel")
        client = sess.get("client")
        if remove:
            _SESSIONS.pop(session_id, None)

    try:
        if channel:
            channel.send("\x03")
            time.sleep(0.08)
            channel.close()
    except Exception:
        pass
    try:
        if client:
            client.close()
    except Exception:
        pass
    return True


def export_session_log(session_id: str):
    with _SESSIONS_LOCK:
        sess = _SESSIONS.get(session_id)
        if not sess:
            return None, None
        cmds = " -> ".join(sess.get("commands_history", []))
        header = [
            "========================================================================",
            "  TELEKOM TEST OTOMASYONU - SSH LOG KANIT DOSYASI (ALM ATTACHMENT)",
            "========================================================================",
            f"  Sistem       : {sess['system_name']}",
            f"  Sunucu       : {sess['user']}@{sess['host']}:{sess.get('port', 22)}",
            f"  Başlangıç    : {sess['started_at_str']}",
            f"  İndirme Anı  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"  Komutlar     : {cmds}",
            "========================================================================",
            ""
        ]
        content = "\n".join(header + sess["lines"]) + "\n"
        safe_sys = re.sub(r'[^a-zA-Z0-9_-]+', '_', sess["system_id"])
        ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ALM_Log_{safe_sys}_{ts_str}.txt"
        return filename, content


# ============================================================================
# SSH İSTEMCİ OTURUM İÇE AKTARICI (SecureCRT / FileZilla / OpenSSH)
# ============================================================================

_DISCOVERED_PASSWORDS_LOCK = threading.Lock()
_DISCOVERED_ENCRYPTED_PASSWORDS = {}


def _securecrt_bcrypt_pbkdf2(password: bytes, salt: bytes, key_length: int = 48, rounds: int = 16) -> bytes:
    """SecureCRT 03: formatı için OpenBSD bcrypt_pbkdf (boş parola destekli)."""
    try:
        from Crypto.Hash import SHA512 as _PYCRYPTO_SHA512
        from Crypto.Protocol import KDF as _PYCRYPTO_KDF
    except ImportError:
        _PYCRYPTO_SHA512 = None
        _PYCRYPTO_KDF = None

    if _PYCRYPTO_KDF is not None and _PYCRYPTO_SHA512 is not None:
        def _bcrypt_hash(pw: bytes, slt: bytes) -> bytes:
            pw_h = _PYCRYPTO_SHA512.new(pw).digest()
            slt_h = _PYCRYPTO_SHA512.new(slt).digest()
            digest = _PYCRYPTO_KDF._bcrypt_hash(
                pw_h, 6, slt_h, b"OxychromaticBlowfishSwatDynamite", False
            )
            return b"".join(digest[i : i + 4][::-1] for i in range(0, len(digest), 4))

        bcrypt_hashsize = 32
        out_len = (key_length + bcrypt_hashsize - 1) // bcrypt_hashsize * bcrypt_hashsize
        out = _PYCRYPTO_KDF.PBKDF2(password, salt, out_len, rounds, prf=_bcrypt_hash)
        stride_n = (key_length + bcrypt_hashsize - 1) // bcrypt_hashsize
        return bytes(
            out[sum(a * b for a, b in zip(divmod(i, stride_n), (1, bcrypt_hashsize)))]
            for i in range(key_length)
        )

    try:
        import bcrypt as _BCRYPT
    except ImportError:
        _BCRYPT = None

    if _BCRYPT is not None:
        if not password:
            raise ValueError(
                "Boş Config Passphrase ile SecureCRT 03: çözmek için 'pycryptodome' paketi gereklidir."
            )
        return _BCRYPT.kdf(password, salt, key_length, rounds, ignore_few_rounds=True)

    raise RuntimeError("SecureCRT 03: çözmek için 'pycryptodome' veya 'bcrypt' kütüphanesi gereklidir.")


def decrypt_securecrt_password(encrypted_password: str, config_passphrase: str = "") -> str:
    """
    SecureCRT Password V2 ('02:...' veya '03:...') şifresini deşifre edip düz metin (str) döndürür.
    """
    if not encrypted_password:
        return ""

    match = re.search(r"(0[23]:[0-9a-fA-F]+)", encrypted_password.strip())
    if not match:
        raise ValueError("Geçerli SecureCRT V2 formatı bulunamadı ('02:...' veya '03:...' bekleniyor).")

    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    token = match.group(1)
    version, hex_data = token[:2], token[3:]
    data = bytes.fromhex(hex_data)
    passphrase_bytes = config_passphrase.encode("utf-8")

    if version == "02":
        key = hashlib.sha256(passphrase_bytes).digest()
        iv = b"\x00" * 16
        ciphertext = data
    else:  # version == "03"
        if len(data) < 32:
            raise ValueError("SecureCRT 03: verisi çok kısa.")
        salt = data[:16]
        ciphertext = data[16:]
        key_iv = _securecrt_bcrypt_pbkdf2(passphrase_bytes, salt, key_length=48, rounds=16)
        key, iv = key_iv[:32], key_iv[32:48]

    if len(ciphertext) == 0 or len(ciphertext) % 16 != 0:
        raise ValueError(f"Şifreli veri 16 byte'ın katı olmalıdır (mevcut: {len(ciphertext)} byte).")

    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    decrypted = decryptor.update(ciphertext) + decryptor.finalize()

    if len(decrypted) < 36:
        raise ValueError("Deşifre başarısız; Config Passphrase hatalı olabilir.")

    plain_len = int.from_bytes(decrypted[:4], "little")
    if 4 + plain_len + 32 > len(decrypted):
        raise ValueError("Deşifre başarısız; Config Passphrase hatalı.")

    plaintext = decrypted[4 : 4 + plain_len]
    expected_digest = decrypted[4 + plain_len : 4 + plain_len + 32]
    if hashlib.sha256(plaintext).digest() != expected_digest:
        raise ValueError("Deşifre başarısız; SHA-256 doğrulaması geçmedi.")

    return plaintext.decode("utf-8")


def _parse_securecrt_sessions(existing_hosts: set) -> list:
    base_dir = os.path.expandvars(r"%APPDATA%\VanDyke\Config\Sessions")
    if not base_dir or not os.path.isdir(base_dir):
        return []

    out = []
    enc_map = {}
    for dirpath, _, filenames in os.walk(base_dir):
        rel_folder = os.path.relpath(dirpath, base_dir)
        folder = "" if rel_folder in (".", "") else rel_folder.replace("\\", " / ")
        for fn in filenames:
            if not fn.lower().endswith(".ini") or fn.lower() == "__folderdata__.ini":
                continue
            fpath = os.path.join(dirpath, fn)
            try:
                raw = open(fpath, "r", encoding="utf-8", errors="ignore").read()
            except Exception:
                continue

            m_host = re.search(r'^S:"Hostname"=(.*)$', raw, re.M)
            host = m_host.group(1).strip() if m_host else ""
            if not host:
                continue

            m_proto = re.search(r'^S:"Protocol Name"=(.*)$', raw, re.M)
            proto = (m_proto.group(1).strip().upper() if m_proto else "SSH2")
            if proto and not proto.startswith("SSH"):
                continue

            m_user = re.search(r'^S:"Username"=(.*)$', raw, re.M)
            user = m_user.group(1).strip() if m_user else ""

            m_password = re.search(r'^S:"Password V2"=(.*)$', raw, re.M)
            raw_password = m_password.group(1).strip() if m_password else ""
            has_password = bool(re.search(r"0[23]:[0-9a-fA-F]+", raw_password))

            port = 22
            m_port = re.search(r'^D:"\[SSH2?\] Port"=([0-9a-fA-F]+)$', raw, re.M)
            if m_port:
                try:
                    p_val = int(m_port.group(1), 16)
                    if 1 <= p_val <= 65535:
                        port = p_val
                except Exception:
                    pass

            name = os.path.splitext(fn)[0]
            if has_password:
                sig = ("SecureCRT", name.lower(), host.lower(), port, user.lower())
                enc_map[sig] = raw_password

            out.append({
                "name": name,
                "host": host,
                "port": port,
                "user": user,
                "folder": folder,
                "source": "SecureCRT",
                "has_password": has_password,
                "already_exists": (host.lower(), port) in existing_hosts,
            })

    with _DISCOVERED_PASSWORDS_LOCK:
        _DISCOVERED_ENCRYPTED_PASSWORDS.clear()
        _DISCOVERED_ENCRYPTED_PASSWORDS.update(enc_map)

    return out


def _parse_filezilla_sessions(existing_hosts: set) -> list:
    fpath = os.path.expandvars(r"%APPDATA%\FileZilla\sitemanager.xml")
    if not fpath or not os.path.isfile(fpath):
        return []

    out = []
    try:
        import xml.etree.ElementTree as ET
        tree = ET.parse(fpath)
        root = tree.getroot()
        for srv in root.iter("Server"):
            proto = (srv.findtext("Protocol") or "").strip()
            # FileZilla'da Protocol=1 SFTP (SSH) demektir
            if proto != "1":
                continue
            host = (srv.findtext("Host") or "").strip()
            if not host:
                continue
            port_txt = (srv.findtext("Port") or "22").strip()
            port = int(port_txt) if port_txt.isdigit() else 22
            user = (srv.findtext("User") or "").strip()
            name = (srv.findtext("Name") or host).strip()
            out.append({
                "name": name,
                "host": host,
                "port": port,
                "user": user,
                "folder": "Site Manager",
                "source": "FileZilla",
                "already_exists": (host.lower(), port) in existing_hosts,
            })
    except Exception as e:
        print(f"[FILEZILLA PARSE UYARI] {e}")
    return out


def _parse_openssh_config(existing_hosts: set) -> list:
    fpath = os.path.expandvars(r"%USERPROFILE%\.ssh\config")
    if not fpath or not os.path.isfile(fpath):
        return []

    out = []
    try:
        cur = None
        for line in open(fpath, "r", encoding="utf-8", errors="ignore"):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split(None, 1)
            if len(parts) < 2:
                continue
            key, val = parts[0].lower(), parts[1].strip()
            if key == "host":
                if cur and cur.get("host"):
                    out.append(cur)
                alias = val.split()[0]
                if "*" in alias or "?" in alias:
                    cur = None
                else:
                    cur = {"name": alias, "host": "", "port": 22, "user": "", "folder": ".ssh/config", "source": "OpenSSH", "already_exists": False}
            elif cur is not None:
                if key == "hostname":
                    cur["host"] = val
                elif key == "user":
                    cur["user"] = val
                elif key == "port" and val.isdigit():
                    cur["port"] = int(val)
        if cur and cur.get("host"):
            out.append(cur)
        for item in out:
            item["already_exists"] = (item["host"].lower(), item["port"]) in existing_hosts
    except Exception as e:
        print(f"[OPENSSH PARSE UYARI] {e}")
    return out


def discover_ssh_sessions() -> dict:
    """PC'deki SecureCRT, FileZilla (SFTP) ve OpenSSH oturumlarını (şifresiz metadata) tarar."""
    profiles = load_profiles()
    existing_hosts = set()
    for s in profiles:
        dh = str(s.get("default_host") or "").strip().lower()
        dp = int(s.get("default_port") or 22)
        if dh:
            existing_hosts.add((dh, dp))
        for a in s.get("actions", []):
            ah = str(a.get("host") or "").strip().lower()
            ap = int(a.get("port") or 22)
            if ah:
                existing_hosts.add((ah, ap))

    raw_items = (
        _parse_securecrt_sessions(existing_hosts)
        + _parse_filezilla_sessions(existing_hosts)
        + _parse_openssh_config(existing_hosts)
    )

    seen = set()
    items = []
    for it in raw_items:
        sig = (it["source"], it["name"].lower(), it["host"].lower(), it["port"], it["user"].lower())
        if sig not in seen:
            seen.add(sig)
            items.append(it)

    items.sort(key=lambda x: (x["already_exists"], x["source"], x["folder"].lower(), x["name"].lower()))
    counts = {}
    for it in items:
        counts[it["source"]] = counts.get(it["source"], 0) + 1
    return {"success": True, "sessions": items, "counts": counts}


def import_ssh_sessions(items: list) -> dict:
    """Seçilen SSH oturumlarını config/ssh_profiles.json'a ekler (SecureCRT şifrelerini deşifre ederek aktarır)."""
    if not isinstance(items, list) or not items:
        return {"success": False, "error": "İçe aktarılacak SSH oturumu seçilmedi."}

    added = 0
    with _DISCOVERED_PASSWORDS_LOCK:
        enc_snapshot = dict(_DISCOVERED_ENCRYPTED_PASSWORDS)

    with _PROFILES_LOCK:
        profiles = json.load(open(PROFILES_FILE, "r", encoding="utf-8")) if os.path.exists(PROFILES_FILE) else copy.deepcopy(DEFAULT_SSH_SYSTEMS)
        for it in items:
            name = str(it.get("name") or "").strip()
            host = str(it.get("host") or "").strip()
            if not name or not host:
                continue
            port = int(it.get("port") or 22)
            user = str(it.get("user") or "").strip()
            src = str(it.get("source") or "SSH").strip()
            folder = str(it.get("folder") or "").strip()

            resolved_pass = str(it.get("password") or "")
            if not resolved_pass and src == "SecureCRT":
                sig = ("SecureCRT", name.lower(), host.lower(), port, user.lower())
                raw_enc = enc_snapshot.get(sig, "")
                if raw_enc:
                    try:
                        resolved_pass = decrypt_securecrt_password(raw_enc)
                    except Exception as e:
                        print(f"[SECURECRT DECRYPT UYARI] {name}: {e}")
                        resolved_pass = ""

            slug = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or "ssh"
            sys_id = f"imp_{slug}_{uuid.uuid4().hex[:5]}"
            if resolved_pass:
                desc = f"{src}" + (f" ({folder})" if folder else "") + " üzerinden şifresiyle birlikte içe aktarıldı."
            else:
                desc = f"{src}" + (f" ({folder})" if folder else "") + " üzerinden içe aktarıldı. Şifrenizi 'IP & Şifre Düzenle'den girebilirsiniz."
            profiles.append({
                "id": sys_id,
                "name": name,
                "badge": f"{host}:{port}" if port != 22 else host,
                "icon": "fa-terminal",
                "description": desc,
                "default_host": host,
                "default_port": port,
                "default_user": user,
                "default_pass": resolved_pass,
                "actions": [
                    {
                        "id": f"ls_{uuid.uuid4().hex[:6]}",
                        "name": "Bağlan & Dizin Listele (pwd / ls -ltr)",
                        "desc": "Sunucuya bağlanıp mevcut dizini ve son dosyaları listeler.",
                        "host": host,
                        "port": port,
                        "user": user,
                        "pass": resolved_pass,
                        "command": "pwd\nls -ltr | tail -n 25",
                        "needs_filter": False,
                        "is_stream": False,
                    }
                ],
            })
            added += 1
        _save_profiles_unlocked(profiles)

    return {"success": True, "added": added, "systems": get_public_systems()}
