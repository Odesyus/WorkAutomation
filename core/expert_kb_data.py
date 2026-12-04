# -*- coding: utf-8 -*-
"""
100% Yerel (Offline) Test Asistanı için Dokümanlardan Öğrenilmiş Uzman Bilgi Kartları (Expert Knowledge Cards).
Bu modüldeki tüm IP adresleri, kullanıcı adı/şifreler, dizinler, komutlar, SQL sorguları ve ekran görüntüleri
SADECE ve SADECE kullanıcının 34 şirket içi test dokümanından birebir çıkarılarak
doğal, akıcı ve asistan tarzı Türkçe anlatıma dönüştürülmüştür.
"""

EXPERT_CARDS = [
    # =========================================================================
    # 1. ES (ENTITLEMENT SERVER) TEST DESTEK DOKÜMANI
    # =========================================================================
    {
        "id": "es_log_cekme",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "entitlement", "entitlement server"],
        "intent": "log",
        "keywords": ["log", "log çekilir", "log alımı", "log alma", "logları", "server.log", "imp24", "jboss", "log dizini", "tail", "6100", "6101", "6000", "kodların anlamları"],
        "title": "ES (Entitlement Server) Log Çekme ve Log Kodları",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre ES sunucusundan log çekmek için şu adımları izleyebilirsiniz:\n\n"
            "1. **ES Sunucusuna Bağlanın:**\n"
            "   SSH (PuTTY / SecureCRT) üzerinden **`10.132.1.22`** sunucusuna giriş yapın:\n"
            "   - **Kullanıcı Adı:** `cdpadmin`\n"
            "   - **Şifre:** `cdpadmin123`\n\n"
            "2. **Log Dizinine Gidin:**\n"
            "   Komut satırında aşağıdaki dizine geçin:\n"
            "   ```bash\n"
            "   cd /data/imp24/jboss/standalone/log\n"
            "   ```\n\n"
            "3. **Logları Çekin:**\n"
            "   - **Anlık logları** takip etmek için:\n"
            "     ```bash\n"
            "     tail -f server.log\n"
            "     ```\n"
            "   - **Geçmiş loglara** geriye dönük bakmak için:\n"
            "     ```bash\n"
            "     tail -500f server.log\n"
            "     tail -1000f server.log\n"
            "     ```\n\n"
            "4. **ES Loglarındaki Durum Kodlarının Anlamları:**\n"
            "   - **`6000`** : Websheet'in cihaza başarılı bir şekilde geldiğini gösterir.\n"
            "   - **`6100` (`STATUS_ENABLED_ENTITLEMENT`)** : Yetki abone için etkinleştirildi (`VoLTE true`, `VoWiFi true`).\n"
            "   - **`6101` (`STATUS_DISABLED_ENTITLEMENT`)** : Yetkilendirme abone için devre dışı bırakıldı (`VoLTE false`, `VoWiFi false`).\n"
            "   - **`6102` (`STATUS_INVALID_ENTITLEMENT`)** : Yetki tanınmıyor, abone için geçersiz.\n"
            "   - **`6103` (`STATUS_PROVISIONING_ENTITLEMENT`)** : Yetkilendirmenin sağlanması devam ediyor (`VoLTE inprogress`).\n"
            "   - **`6104` (`STATUS_BIZACCT_ENTITLEMENT`)** : Ticari (Kurumsal) hesaplar için yetkilendirme desteklenmez.\n"
            "   - **`6105` (`STATUS_PPACCT_ENTITLEMENT`)** : Ön ödemeli (Prepaid) hesaplar için yetkilendirme desteklenmez.\n"
            "   - **`6106` (`STATUS_INCOMPATIBLE_ENTITLEMENT`)** : Ağ, geçici bir hata nedeniyle eylemi işleyemedi."
        ),
        "images": [],
        "follow_ups": [
            "ES sunucu ve arayüz erişim bilgileri nelerdir?",
            "ES'de cihaz tanımlaması ve silme nasıl yapılır?",
            "ES ortam değişikliği (Sanal/Fiziksel) nasıl yapılır?",
            "ES'de Camel dosyası nasıl deploy edilir?"
        ]
    },
    {
        "id": "es_sunucu_erisim",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "entitlement", "entitlement server"],
        "intent": "access",
        "keywords": ["sunucu", "ip", "erişim", "şifre", "kullanıcı adı", "cdpadmin", "superadmin", "gui", "arayüz", "url", "ldap", "ssh"],
        "title": "ES (Entitlement Server) Sunucu ve GUI Erişim Bilgileri",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre ES sunucu (SSH) ve web arayüzü (GUI) erişim bilgileri şunlardır:\n\n"
            "### 1. Sunucu (SSH) Bilgileri\n"
            "- **Sunucu IP'leri:** `10.132.1.22` ve `10.132.1.111`\n"
            "- **Username:** `cdpadmin`\n"
            "- **Password:** `cdpadmin123`\n\n"
            "### 2. ES Web Arayüzü (GUI) Bilgileri\n"
            "- **ES Arayüz URL:** `http://10.132.1.11:8080/ui/home.html?logoutSuccess=1#/dashboard`\n"
            "  - **User / Password:** `superadmin` / `superadmin`\n"
            "- **ES Arayüz LDAP Giriş:** `http://testesui.tt-tim.tr:8080/ui`\n"
            "  - **User:** Kendi siciliniz\n"
            "  - **Password:** `Tlkm2025Tlkm2025!`"
        ),
        "images": [
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_003.png"
        ],
        "follow_ups": [
            "ES'de nasıl log çekilir?",
            "ES'de cihaz tanımlaması nasıl yapılır?",
            "ES'de sanal / fiziksel ortam yönlendirmesi nasıl yapılır?"
        ]
    },
    {
        "id": "es_cihaz_tanimlama",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "entitlement", "entitlement server"],
        "intent": "device",
        "keywords": ["cihaz tanımlama", "cihaz ekleme", "add device", "view device", "cihaz silme", "deaktif", "in use", "subscriberid", "deviceid"],
        "title": "ES'de Cihaz Tanımlama, Arama, Deaktif Etme ve Silme",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre ES GUI üzerinden cihaz ekleme, sorgulama, deaktif etme ve silme adımları şöyle yapılır:\n\n"
            "### 1. ES'de Cihaz Tanımlaması (Add Device)\n"
            "1. ES GUI'ye (`http://10.132.1.11:8080/ui` - `superadmin`/`superadmin`) giriş yapılır ve **Devices -> Add Device** menüsüne tıklanır.\n"
            "2. Alanlar şu şekilde doldurulup **Save** butonuna basılır:\n"
            "   - **Device ID:** Cihazın `IMEI` bilgisi\n"
            "   - **Subscriber ID:** Başında **`90`** olacak şekilde `MSISDN` (örn. `905012250609`)\n"
            "   - **Network ID:** Hatta ait `IMSI` bilgisi (örn. `286037200100609`)\n\n"
            "### 2. Eklenen Cihazı Sorgulama (View Device)\n"
            "- **Devices -> View Device** ekranına gidilir:\n"
            "  - **MSISDN ile aramak için:** `Select Criteria` alanında **`ct.find.devices.subscriberId`** seçilir ve `90` ile başlayan MSISDN girilir. `In Use` ve `Managed` alanı aktif ise cihaz tanımı aktiftir.\n"
            "  - **IMEI ile aramak için:** **`ct.find.devices.deviceId`** seçilir ve IMEI girilir.\n"
            "  - **Tüm cihazları görmek için:** **`ct.find.devices.all`** seçilir.\n"
            "  - **Modele göre aramak için:** **`ct.find.devices.model`** seçilir.\n\n"
            "### 3. Cihazı Silme veya Deaktif Etme\n"
            "- **Silmek için:** Arama sonuçlarında sağdaki **çöp kutusu (Delete)** ikonuna tıklanır.\n"
            "- **Deaktif etmek için:** `Device ID` üzerine tıklanır -> Açılan sayfada **Additional Info** seçilip **`In Use`** kutucuğu deaktif edilerek kaydedilir."
        ),
        "images": [
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_003.png",
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_004.png",
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_006.png"
        ],
        "follow_ups": [
            "ES'de nasıl log çekilir?",
            "ES'de ortam değişikliği ve Camel deploy nasıl yapılır?",
            "One Number sanal token nasıl oluşturulur?"
        ]
    },
    {
        "id": "es_ortam_ve_camel_deploy",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "entitlement", "entitlement server"],
        "intent": "deploy",
        "keywords": ["ortam değişikliği", "sanal", "fiziksel", "yönlendirme", "camel", "deploy", "tmp.diy.aka", "system settings", "fonksiyonel", "regresyon"],
        "title": "ES Ortam Değişikliği, Sanal/Fiziksel Yönlendirme ve Camel Dosyası Deploy Etme",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre ES GUI üzerinden ortam yönlendirmesi ve Camel dosyası deploy işlemleri şu adımlarla yapılır:\n\n"
            "### 1. Fonksiyonel (Test) / Regresyon Ortam Değişikliği\n"
            "1. ES GUI'de **Settings -> System Settings** menüsüne girilir.\n"
            "2. Arama alanına `test` veya `reg` (ya da `onlineislemler`) yazılır.\n"
            "3. Aşağıdaki property'lerin URL değerleri test yapılacak ortama göre **`testonlineislemler`** veya **`regonlineislemler`** olarak değiştirilip **Save** denir:\n"
            "   - `ios.entitlement.multisim.websheet.manage.account.url`\n"
            "   - `ios.entitlement.multisim.websheet.signup.url`\n"
            "   - `ios.entitlement.transfer.account.websheet.url`\n"
            "   - `odsa.entitlement.subscribe.service.url`\n\n"
            "### 2. ES'i Sanal veya Fiziksel Ortama Yönlendirme (`tmp.diy.aka`)\n"
            "1. **Settings -> System Settings** ekranında arama kutusuna **`tmp`** yazılır.\n"
            "2. **`tmp.diy.aka`** parametresi:\n"
            "   - **Sanal ortama** yönlendirirken -> **`true`** yapılır.\n"
            "   - **Fiziksel ortama** yönlendirirken -> **`false`** yapılır ve **Actions -> Save** tıklanır.\n\n"
            "### 3. Camel Dosyası Deploy Etme\n"
            "1. **Settings -> System Settings** ekranında arama kısmına **`CAMEL`** yazılır.\n"
            "2. Geri alma ihtimaline karşı önce mevcut deploy edilmiş olan Camel XML dosyası **indirilir (yedeklenir) ve silinir**.\n"
            "3. Yeni deploy edilecek Camel dosyası seçilip **Save** butonuna basılarak deploy tamamlanır."
        ),
        "images": [
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_012.png",
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_014.png",
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_015.png"
        ],
        "follow_ups": [
            "ES'de nasıl log çekilir?",
            "One Number sanal ve fiziksel testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 2. ONE NUMBER (TEK NUMARA) TEST DOKÜMANI
    # =========================================================================
    {
        "id": "one_number_token_ve_sanal_test",
        "doc_id": "one_number_test_dokumani_b8a8b2",
        "doc_title": "One Number Test Dokümanı",
        "system": "one_number",
        "system_aliases": ["one number", "onenumber", "tek numara", "apple watch", "samsung watch", "saat"],
        "intent": "test",
        "keywords": ["one number", "tek numara", "token", "token oluşturma", "sanal test", "prop_pstest", "ps_ts43", "vildan_apple", "mock", "aktivasyon", "deaktivasyon", "ison"],
        "title": "One Number (Tek Numara) Sanal Testi ve SSH Üzerinden Token Oluşturma",
        "answer": (
            "**One Number Test Dokümanı**'na göre sanal One Number testi ve ES üzerinden token oluşturma adımları şunlardır:\n\n"
            "### 1. Ön Koşullar ve ES Ayarı\n"
            "- Hat **Postpaid (Faturalı)** olmalı, hem **Opera** hem **CUDB**'de **4.5G (LTE)** ve **VoLTE** `TRUE` olmalıdır.\n"
            "- Kurumsal (SME) hatlarda Opera'da **Müşteri Yönetimi -> Satış Sonrası İşlemler -> Tek Numara Kurumsal İşlemler** ekranından `VKN`, `MSISDN` ve izni `Y` olan Excel listesi yüklenmelidir.\n"
            "- ES GUI (`http://10.132.1.11:8080/ui/#/dashboard`) -> **Settings -> System Settings** altında **`tmp.diy.aka`** değeri **`true`** yapılmalıdır.\n"
            "- MDM ve ES GUI'de **Add Device** ekranından hattın `MSISDN` (başında `90` ile), `IMSI` ve `IMEI` kaydı yapılmalıdır.\n\n"
            "### 2. Properties Dosyasını Düzenleme ve Token Oluşturma (`10.132.1.111`)\n"
            "1. **SSH / SFTP ile ES Sunucusuna Bağlanın:**\n"
            "   - **Host:** `10.132.1.111` (Port `22`)\n"
            "   - **User / Password:** `cdpadmin` / `cdpadmin123`\n"
            "2. **Simülatör Dizinine Gidin:**\n"
            "   ```bash\n"
            "   cd /opt/simulator/entitlement-client-23.0.0.15-20230227151044678\n"
            "   ls -ltr\n"
            "   ```\n"
            "3. **Properties Dosyasını Güncelleyin:**\n"
            "   - **iOS için (`prop_pstest.properties` veya `vildan_apple.properties`):**\n"
            "     - `entitlement.subscriber-id` kısmına hattın **IMSI**'si başına **`0`** eklenerek yazılır (`02860372...@nai.epc...`).\n"
            "     - `entitlement.unique-id` ve `secondary-device-imei` kısmına sanal cihaz **IMEI**'si, `primary-iccid` kısmına hattın **ICCID**'si yazılır.\n"
            "   - **Android için (`ps_ts43Device.properties`):**\n"
            "     - `entitlement.IMSI` (başında `0` ile IMSI) ve `entitlement.terminal_id` (IMEI) güncellenir.\n"
            "4. **Scripti Çalıştırıp Token'ı Alın:**\n"
            "   ```bash\n"
            "   ./prop_pstest.sh\n"
            "   ```\n"
            "   - **iOS için:** Çıktıdaki **`signup-url-post-data`** alanından sonraki token kopyalanır.\n"
            "   - **Android için:** `./ps_ts43.sh` çalıştırılıp **`SubscriptionServiceUserData`** alanından sonraki token kopyalanır.\n\n"
            "### 3. Mock Ekranı ve CUDB / Opera Kontrolü\n"
            "1. **One Number Mock** sayfasına gidilir:\n"
            "   - **Fonksiyonel:** `https://testonlineislemler.turktelekom.com.tr/html/onenumber-mock.html`\n"
            "   - **Regresyon:** `https://regonlineislemler.turktelekom.com.tr/html/onenumber-mock.html`\n"
            "2. Kopyalanan token ilgili alana (Activation / Deactivation / Transfer) yapıştırılır.\n"
            "3. Açılan Tekil OIM ekranında `MSISDN` ve (Swagger + Graylog `http://10.6.240.88:9000/` veya CMPDB'den alınan) **OTP şifresi** girilerek **Devam -> Satın Al -> İşlemi Tamamla** adımları izlenir.\n"
            "4. **Kontrol:** Tanımlama job'ı **15 dakikada bir** (00, 15, 30, 45 geçe) çalışır. İşlem sonunda **CUDB**'de **`ISON = TRUE`** olduğu ve **Opera**'da **İkincil SIM (ICCID2)** alanında eSIM bilgilerinin göründüğü doğrulanır."
        ),
        "images": [
            "/api/assistant/image/one_number_test_dokumani_b8a8b2/img_021.png",
            "/api/assistant/image/one_number_test_dokumani_b8a8b2/img_023.png",
            "/api/assistant/image/one_number_635588/img_020.png"
        ],
        "follow_ups": [
            "One Number fiziksel saat testi nasıl yapılır?",
            "ES'de nasıl log çekilir?",
            "OIM'de Swagger ve Graylog ile OTP şifre nasıl alınır?"
        ]
    },
    {
        "id": "one_number_fiziksel_test",
        "doc_id": "one_number_test_dokumani_b8a8b2",
        "doc_title": "One Number Test Dokümanı",
        "system": "one_number",
        "system_aliases": ["one number", "onenumber", "tek numara", "apple watch", "samsung watch"],
        "intent": "test",
        "keywords": ["fiziksel", "apple watch", "samsung watch", "3745", "wear", "watch uygulaması", "iccid stok"],
        "title": "One Number Fiziksel Testi (iOS Apple Watch & Android Samsung Watch)",
        "answer": (
            "**One Number Test Dokümanı**'na göre fiziksel cihaz ve akıllı saat ile One Number testi şu adımlarla yapılır:\n\n"
            "### 1. Ön Hazırlık\n"
            "- İzmir PRM ekibinden (`IZMIR_PRM_MOBIL_TEST@turktelekom.com.tr`) stokta aktif ICCID olduğu teyit edilir.\n"
            "- ES GUI (`http://10.132.1.11:8080/ui/#/dashboard`) -> **Settings -> System Settings** altında **`tmp.diy.aka`** değeri **`false`** yapılır.\n"
            "- Telefonun 4.5G'ye attach olduğu, SIM'in MDM ve ES'te cihazın IMEI'sine kayıtlı olduğu kontrol edilir.\n"
            "- **Samsung Watch kullanılıyorsa:** Saat üzerinden **`*#3745#`** tuşlanarak test yapılacak ortam (`STAGING` / `PRE-PROD`) seçilir.\n\n"
            "### 2. iOS (iPhone + Apple Watch) Koşumu\n"
            "1. iPhone ile Apple Watch eşleştirildikten sonra **Watch** uygulamasına girilir.\n"
            "2. **Hücresel -> Hücresel Plan Ekle** seçilir.\n"
            "3. Açılan **Tekil OIM** sayfasında telefon numarası girilip **Şifre Al** denir (SMS gelmezse numara SMSC Admin Portal'da A2P Whitelist'e eklenir veya OTP kodu **Graylog** `http://10.6.240.88:9000/` ya da **CMP DB** `10.248.71.115:1521/CMPDBT` üzerinden alınır).\n"
            "4. Yönergeler takip edilerek One Number satın alınır ve saate eSIM profilinin indiği doğrulanır.\n\n"
            "### 3. Android (Samsung + Galaxy Watch) Koşumu\n"
            "1. Telefon ile saat eşleştirildikten sonra **Galaxy Wearable (Wear)** uygulamasına girilir.\n"
            "2. **Hücresel -> Hücresel Plan Ekle** denir ve **Select ES Address** ekranında üstteki test ES adresi (`https://es-test.turktelekom.com.tr/...`) seçilir.\n"
            "3. Açılan Tekil OIM ekranında OTP şifresi girilerek aktivasyon tamamlanır."
        ),
        "images": [
            "/api/assistant/image/one_number_test_dokumani_b8a8b2/img_005.jpeg",
            "/api/assistant/image/one_number_test_dokumani_b8a8b2/img_007.jpeg",
            "/api/assistant/image/one_number_test_dokumani_b8a8b2/img_008.jpeg"
        ],
        "follow_ups": [
            "One Number sanal testi ve token oluşturma nasıl yapılır?",
            "ES'de nasıl log çekilir?"
        ]
    },

    # =========================================================================
    # 3. APPLE MAGNOLIA (e-SIM TRANSFER AKIŞLARI)
    # =========================================================================
    {
        "id": "apple_magnolia_esim_transfer",
        "doc_id": "apple_magnolia_e_sim_transfer_akislari_test_d_574a13",
        "doc_title": "Apple Magnolia e-Sim Transfer Akışları Test Dokümanı",
        "system": "magnolia",
        "system_aliases": ["magnolia", "apple magnolia", "esim transfer", "e-sim transfer", "esim aktarım"],
        "intent": "test",
        "keywords": ["magnolia", "esim transfer", "e-sim transfer", "aktarım", "source", "target", "iphone", "triplet"],
        "title": "Apple Magnolia (Cihaz Üzerinden e-SIM Transferi) Testi",
        "answer": (
            "**Apple Magnolia e-SIM Transfer Akışları Test Dokümanı** ve **ES Test Destek Dokümanı**'na göre iPhone cihazlar arasında e-SIM aktarımı şu adımlarla yapılır:\n\n"
            "1. **Ön Hazırlık:**\n"
            "   - Her iki iPhone cihazda da **Ekran Kilidi (Parola)** aktif olmalıdır.\n"
            "   - ES üzerinde kayıtlı olan **triplet (`MSISDN - IMSI - IMEI`)** alınır ve **MDM**'e IMEI'nin son hanesi olmadan eklenir.\n"
            "   - TestPortal'dan eSIM ICCID talep edilerek İzmir PRM test ekibine stok tanımı yaptırılır.\n"
            "   - ES'de Camel dosyası (`TT_PreProd_Camel_Magnolia...xml`) yüklü ve `tmp.diy.aka` fiziksel test için `false` olmalıdır.\n\n"
            "2. **Cihaz Üzerinden Aktarım Adımları:**\n"
            "   - **Target (Hedef)** veya **Source (Kaynak)** telefondan **Ayarlar -> Hücresel -> eSIM Ekle** tıklanır ve hedef telefondan ilerletilir.\n"
            "   - Kaynak telefondan gelen doğrulama parolası hedef telefon ekranına girilir.\n"
            "   - Aktarılacak telefon numarası seçilir, hedef telefonda kilit ekranına çift tıklanarak **OTP giriş ekranı (Websheet)** açılır.\n"
            "   - Farklı bir iOS telefondan **MOIM** ekranına telefon numarasıyla giriş yapılarak yönergeler izlenir ve alınan **OTP kodu** hedef telefondaki OTP ekranına girilir.\n"
            "   - eSIM profilinin hedef cihaza geçip şebekeye kayıt olduğu ve ES loglarında (`/data/imp24/jboss/standalone/log/server.log`) `6000` / `6100` kodlarının döndüğü kontrol edilir."
        ),
        "images": [
            "/api/assistant/image/apple_magnolia_e_sim_transfer_akislari_test_d_574a13/img_002.jpeg",
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_014.png"
        ],
        "follow_ups": [
            "ES'de nasıl log çekilir?",
            "eSIM ICCID yeni talep süreci nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 4. OIM (ONLINE İŞLEM MERKEZİ - WEB)
    # =========================================================================
    {
        "id": "oim_log_alma",
        "doc_id": "oim_9c81ca",
        "doc_title": "OIM / OIM Test Dokümanı",
        "system": "oim",
        "system_aliases": ["oim", "online işlem merkezi", "online işlemler", "weboim"],
        "intent": "log",
        "keywords": ["oim log", "oim de log", "oim'de log", "log nasıl alınır", "log çekilir", "oim_m1", "oim_m2", "oim_m11", "oim_fonksiyonel", "oim_reg", "233", "235"],
        "title": "OIM (Online İşlemler Merkezi) Sunucularından Log Çekme",
        "answer": (
            "**OIM Test Dokümanı**'na göre OIM Fonksiyonel (Test-1) ve Regresyon (Test-3) sunucularından log çekmek için aşağıdaki SSH bilgileri ve dizinler kullanılır:\n\n"
            "### 1. OIM Test-1 (Fonksiyonel) Log Çekme\n"
            "- **SSH Hostname / Port:** `10.248.67.233` (Port: `22`)\n"
            "- **User / Password:** `testuser` / `testuser123`\n"
            "- OIM Fonksiyonel ortamda **`m1`, `m2`, `m3` ve `m4`** portları bulunur. Paketiniz hangi portta yüklüyse o dizine gidilir:\n"
            "  ```bash\n"
            "  # M1 portu için:\n"
            "  cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_fonksiyonel/servers/oim_m1/logs\n"
            "  tail -f oim_m1.out\n"
            "  grep 501XXXXXXX oim_m1.out\n\n"
            "  # M2, M3 veya M4 için dizindeki oim_m1 yerine oim_m2, oim_m3, oim_m4 yazılır:\n"
            "  cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_fonksiyonel/servers/oim_m2/logs\n"
            "  tail -f oim_m2.out\n"
            "  ```\n\n"
            "### 2. OIM Test-3 (Regresyon) Log Çekme\n"
            "- **SSH Hostname / Port:** `10.248.67.235` (Port: `22`)\n"
            "- **User / Password:** `testuser` / `testuser123`\n"
            "- Regresyon ortamında **`m11` ve `m12`** portları bulunur:\n"
            "  ```bash\n"
            "  cd /appdata/Oracle/Middleware/Oracle_Home/user_projects/domains/oim_reg/servers/oim_m11/logs\n"
            "  tail -f oim_m11.out\n"
            "  grep 501XXXXXXX oim_m11.out\n"
            "  ```\n"
            "  *(M12 portu için `oim_m12.out` / `oim_m12.log` dosyaları `tail` veya `grep` ile kontrol edilir.)*"
        ),
        "images": [],
        "follow_ups": [
            "OIM'e bireysel ve kurumsal giriş için şifre (OTP) nasıl alınır?",
            "OIM'de paket kurulumu (Jenkins ve WebLogic deployment) nasıl yapılır?",
            "MOIM'de log nasıl alınır?"
        ]
    },
    {
        "id": "oim_giris_ve_sifre_alma",
        "doc_id": "oim_9c81ca",
        "doc_title": "OIM / OIM Test Dokümanı",
        "system": "oim",
        "system_aliases": ["oim", "online işlem merkezi", "online işlemler"],
        "intent": "access",
        "keywords": ["oim giriş", "şifre", "otp", "swagger", "graylog", "bireysel", "kurumsal", "aaa_user", "001234", "usercreatewithsso"],
        "title": "OIM Bireysel ve Kurumsal Giriş Linkleri, Swagger & Graylog OTP Şifre Alma",
        "answer": (
            "**OIM Test Dokümanı**'na göre OIM arayüz linkleri ve Bireysel / Kurumsal şifre (OTP) alma adımları şunlardır:\n\n"
            "### 1. OIM Giriş ve Swagger / Graylog Linkleri\n"
            "- **Fonksiyonel (Test-1) Ortam:**\n"
            "  - **Bireysel Login:** `https://testonlineislemler.turktelekom.com.tr`\n"
            "  - **Kurumsal Login:** `https://testonlineislemler.turktelekom.com.tr/mps/portal?cmd=login`\n"
            "  - **Swagger (OTP Üretme):** `https://10.6.240.82:30070/oim/swagger-ui/index.html#/sms_resource/generateOtpUsingPOST`\n"
            "- **Regresyon (Test-3) Ortamı:**\n"
            "  - **Bireysel Login:** `https://regonlineislemler.turktelekom.com.tr`\n"
            "  - **Kurumsal Login:** `https://regonlineislemler.turktelekom.com.tr/mps/portal?cmd=login`\n"
            "  - **Swagger (OTP Üretme):** `https://10.6.240.81:30170/internal/oim/swagger-ui/index.html`\n"
            "- **Graylog (Tek Ortam):** `http://10.6.240.88:9000/` (**User / Pass:** `tekiloim` / `tekiloim`)\n\n"
            "### 2. Bireysel Müşteri Şifre (OTP) Alma Adımları\n"
            "1. Hattın **Opera**'da kaydı olmalıdır.\n"
            "2. Ortama uygun **Swagger** linkine gidilir -> `sms_resource > POST /oim/sms/otp` seçilir -> **Try it out** denir -> `msisdn` yazılıp **Execute** tıklanır ve `200 - İşlem Başarılı` görülür.\n"
            "3. **Graylog**'a (`http://10.6.240.88:9000/`) girilir, arama alanına `msisdn` yazılıp aratılır.\n"
            "4. **`authentication-deployment`** kaydına tıklanır; `full_message` içindeki `{\"otp\":\"123456\"}` değeri alınıp OIM giriş ekranına yazılır.\n\n"
            "### 3. Kurumsal Müşteri Şifre (`001234`) Oluşturma Adımları\n"
            "1. Kurumsal hat için aşağıdaki SSO linkinde `userMsisdn` alanı değiştirilerek tarayıcıda çalıştırılır (bu işlem `aaa_user` tablosuna kayıt atar):\n"
            "   - **Fonksiyonel:** `http://10.248.67.233:8080/mps/customercare/interfaces/userCreateWithSSO.jsp?userMsisdn=905012693241&userName=test&sms=false&channel=9`\n"
            "   - **Regresyon:** `http://10.248.67.235:9004/mps/customercare/interfaces/userCreateWithSSO.jsp?userMsisdn=905012694973&userName=test&sms=false&channel=9`\n"
            "2. OIM DB'de **`aaa_user`** tablosunda (`user_name` = MSISDN):\n"
            "   - `LOGIN_STATUS` = `'3'`\n"
            "   - `IS_ALLOWED_LOGINSMS` = `'N'`\n"
            "   - `PASSWORD` = `'8E81F0CC5096BB055884C79AEA201A6ABDA0F5F6'` (veya `get_hash_val('001234', UPPER('sh1'))`)\n"
            "   olarak güncellenip commit edilir (DB yetkisi yoksa Afif Şafak Erer'e script mail atılır).\n"
            "3. Kurumsal OIM ekranından **`001234`** şifresi ile giriş yapılır."
        ),
        "images": [
            "/api/assistant/image/oim_9c81ca/img_002.png",
            "/api/assistant/image/oim_9c81ca/img_003.png",
            "/api/assistant/image/oim_9c81ca/img_004.png"
        ],
        "follow_ups": [
            "OIM'de log nasıl alınır?",
            "OIM'de gelen paketler nasıl kurulur (Deployment)?"
        ]
    },
    {
        "id": "oim_deployment",
        "doc_id": "oim_9c81ca",
        "doc_title": "OIM / OIM Test Dokümanı",
        "system": "oim",
        "system_aliases": ["oim", "online işlem merkezi", "weboim"],
        "intent": "deploy",
        "keywords": ["oim deploy", "deployment", "paket kurulumu", "jenkins", "weblogic", "console", "7001", "lock & edit", "mps"],
        "title": "OIM Paket Kurulumu (Jenkins ve WebLogic Console Deployment)",
        "answer": (
            "**OIM Test Dokümanı**'na göre OIM Fonksiyonel ve Regresyon ortamlarına paket çıkma (deployment) adımları şöyle yapılır:\n\n"
            "### 1. Test-1 (Fonksiyonel) Ortam Deployment (Jenkins)\n"
            "1. Armada'dan talep açılarak Jenkins yetkisi alınır.\n"
            "2. **`http://10.6.226.213:8080/job/WebOIM_TEST_Master/`** adresine gidilir.\n"
            "3. Arama kısmına ODD'de yazan çalıştırılacak job aratılır ve ODD'deki tag ismine ve port bilgisine göre yapılandırılıp çalıştırılır.\n\n"
            "### 2. Test-3 (Regresyon) Ortam Deployment (Oracle WebLogic Console)\n"
            "1. Deployment öncesinde mutlaka **CRM ekibi (Afif Şafak Erer)** ile iletişime geçilerek hangi portun (`mps1`, `mps2`...) boş olduğu öğrenilir.\n"
            "2. **`http://10.248.67.235:7001/console/login/LoginForm.jsp`** adresine kişisel WebLogic kullanıcı bilgileriyle giriş yapılır.\n"
            "3. Sol menüden **Deployments** sekmesine tıklanır:\n"
            "   - **Eski Paketi Durdurma:** Sol üstten **Lock & Edit** tıklanır -> **Control** tabına geçilir -> Paket seçilip **Stop -> Force stop now** tıklanır -> **Release Configuration** tıklanır (Statü `Prepared` olur).\n"
            "   - **Eski Paketi Silme:** Tekrar **Lock & Edit** tıklanır -> Durdurulan paket seçilip **Delete** butonuna basılır -> **Release Configuration** tıklanır.\n"
            "   - **Yeni Paketi Yükleme:** Tekrar **Lock & Edit** tıklanır -> **Install -> Upload your file(s)** ile yeni paket seçilir -> Boş olan **Target (Port)** seçilerek kurulum tamamlanır.\n"
            "   - **Paketi Başlatma:** **Deployments -> Control** tabından yeni paket (`Prepared`) seçilir ve **Start -> Servicing all requests** tıklanır. Statü **`Active`** olduğunda deployment tamamlanmıştır.\n"
            "- **İpucu (Port İsmini Bulma):** Eğer port numarası (örn. `8005`) verilip target ismi bilinmiyorsa, sol menüden **Environment -> Servers** ekranına gidilerek `Listen Port` sütunundan `8005`'e karşılık gelen `Name` bulunur."
        ),
        "images": [
            "/api/assistant/image/oim_9c81ca/img_007.png",
            "/api/assistant/image/oim_9c81ca/img_008.png"
        ],
        "follow_ups": [
            "OIM'de log nasıl alınır?",
            "OIM'e nasıl giriş yapılır?"
        ]
    },

    # =========================================================================
    # 5. MOIM (MOBİL ONLINE İŞLEM MERKEZİ)
    # =========================================================================
    {
        "id": "moim_log_ve_test",
        "doc_id": "moim_test_dokumani_55f4a5",
        "doc_title": "MOIM Test Dokümanı",
        "system": "moim",
        "system_aliases": ["moim", "mobil online işlemler", "mobil oim"],
        "intent": "log",
        "keywords": ["moim", "moim log", "cihaz sallama", "client log", "backend log", "pars_domain", "pars_pars", "pars_macs", "174", "123", "aveaceptst"],
        "title": "MOIM (Mobil Online İşlemler) Backend SSH Log, Client Log (Cihaz Sallama) ve DB Bilgileri",
        "answer": (
            "**MOIM Test Dokümanı**'na göre MOIM (Mobil Online İşlemler) uygulamasında Backend log, Client log ve erişim bilgileri şunlardır:\n\n"
            "### 1. MOIM Test1 (Fonksiyonel) Backend Log Alma\n"
            "- **SSH Hostname / Port:** `10.248.72.174` (Port: `22`)\n"
            "- **Username / Password:** `testuser` / `testuser123`\n"
            "- **Log Dizini ve Komut:**\n"
            "  ```bash\n"
            "  cd /appdata/Oracle_12C/domains/pars_domain/logs\n"
            "  tail -f pars_pars_8023.log\n"
            "  ```\n"
            "  *(Not: `8023` yerine test ettiğiniz paketin kurulu olduğu port numarası yazılır: `pars_pars_<PORT>.log`)*\n\n"
            "### 2. MOIM Test3 (Regresyon) Backend Log Alma\n"
            "- **SSH Hostname / Port:** `10.248.70.123` (Port: `22`)\n"
            "- **Username / Password:** `testuser` / `testuser123`\n"
            "- **Log Dizini ve Komut:**\n"
            "  ```bash\n"
            "  cd /appdata/moim_reg/Oracle/Middleware/Oracle_Home/user_projects/domains/moim_reg/logs\n"
            "  tail -f pars_macs_m11.log\n"
            "  ```\n\n"
            "### 3. Cihaz Sallayarak (Client Log) Alma ve Ortam Kontrolü\n"
            "- Telefonda VPN açılır ve MOIM uygulaması başlatılır.\n"
            "- Uygulamayı kapatmadan **cihaz fiziksel olarak sallanır (Shake)**.\n"
            "- Açılan menüden uygulamanın hangi ortama/porta baktığı kontrol edilir ve **\"Request - Response Gönder\"** butonu ile client logu alınır.\n\n"
            "### 4. MOIM Giriş (OTP) ve DB Bilgileri\n"
            "- **Test1 SwaggerUI:** `https://10.6.240.81:30070/oim/swagger-ui.html#/sms_resource/generateOtpUsingPOST`\n"
            "- **Test3 SwaggerUI:** `https://10.6.240.81:30170/internal/oim/swagger-ui/index.html#/sms_resource/generateOtpUsingPOST`\n"
            "- **Graylog:** `http://10.6.240.88:9000/` (`tekiloim` / `tekiloim`)\n"
            "- **MOIM DB:** `10.248.65.17:1521/AVEACEPTST` (User/Pass için Support'a ticket açılır)"
        ),
        "images": [
            "/api/assistant/image/moim_test_dokumani_55f4a5/img_010.png"
        ],
        "follow_ups": [
            "OIM'de log nasıl alınır?",
            "MDM'de MOIM kontrolü nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 6. MDM TEST DOKÜMANI
    # =========================================================================
    {
        "id": "mdm_test_ve_cihaz_islemleri",
        "doc_id": "mdm_test_dokumani_113ba9",
        "doc_title": "MDM Test Dokümanı",
        "system": "mdm",
        "system_aliases": ["mdm", "mobile device management", "smp", "cdp", "dpadb", "aveamerkez"],
        "intent": "test",
        "keywords": ["mdm", "cihaz ekleme", "cihaz silme", "imsi değişikliği", "job", "smp", "cdp", "dpadb", "aveamerkez", "wsdl", "checkvoiceover"],
        "title": "MDM Cihaz Tanımlama/Silme, Job Kontrolü, SMP/CDP ve DB Bilgileri",
        "answer": (
            "**MDM Test Dokümanı**'na göre MDM (Mobile Device Management) cihaz işlemleri, servis kontrolleri ve sunucu/DB erişim bilgileri şunlardır:\n\n"
            "### 1. MDM GUI Üzerinden Cihaz Ekleme, Sorgulama ve Silme\n"
            "- **CDP / MDM GUI:** `https://test-cdp.turktelekom.com.tr/ui/home.html#/dashboard` (`superadmin` / `superadmin`)\n"
            "- **Cihaz Ekleme (Add Device):** `Devices -> Add Device` menüsünden `Device Id` (IMEI), `Subscriber Id` (`90` ile başlayan MSISDN) ve `Network Id` (IMSI) girilerek kaydedilir.\n"
            "- **Cihaz Sorgulama / Silme / IMSI & MSISDN Değişikliği:** `Devices -> View Devices` menüsünden `Select Criteria` olarak **`ct.find.devices.subscriberId`** (veya işletim sistemine göre **`AVEA_findSQLByOSName`** -> `IOS` / `Android`) seçilip aratılır. Buradan cihaz silinebilir, IMSI/MSISDN güncellenebilir, aktif/pasif **Job**'lar, gelen **SMS**'ler ve **MMS/Email** ayarları kontrol edilebilir.\n"
            "- **MDM SOAP WSDL:** `http://10.248.68.188/MDM_DEVICE_OPERATIONS_WS_PS?wsdl`\n\n"
            "### 2. SMP, CDP, Aveamerkez ve MDM DB Erişim Bilgileri\n"
            "- **MDM DB (Tek Ortam):** `10.248.71.102:1522/MDMTEST` (**User / Pass:** `DPADB` / `dpadb`)\n"
            "- **SMP Workflow:** `https://test-smp.turktelekom.com.tr/wf/Start.do?subscriberId=dummy&workflow=CheckVoiceOver_WF` (`workflowuser` / `Workflowuser1@motive`)\n"
            "- **SMP Config:** `https://test-smp.turktelekom.com.tr/config` (`configuser` / `Configuser1@motive`)\n"
            "- **SMP CSC:** `https://test-smp.turktelekom.com.tr/csc` (`consoleuser` / `Consoleuser1@motive`)\n"
            "- **SMP JBoss Console:** `http://10.248.69.45/console` (`jboss` / `jb0ssAdm!n`)\n"
            "- **Aveamerkez VAS Kontrolü:** `http://10.248.68.183:8011/aveamerkez/index.vas` (`USER: 034893` -> Sol menüden `VAS -> GPRS Erişim Kontrolleri`)"
        ),
        "images": [
            "/api/assistant/image/mdm_test_dokumani_113ba9/img_010.png"
        ],
        "follow_ups": [
            "ES'de cihaz tanımlaması nasıl yapılır?",
            "Opera'da internet tercihlerinin kontrolü nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 7. ACR TEST DOKÜMANI (ANONYMOUS CALL REJECTION)
    # =========================================================================
    {
        "id": "acr_test_log_db",
        "doc_id": "acr_test_dokumani_0f73e5",
        "doc_title": "ACR Test Dokümanı",
        "system": "acr",
        "system_aliases": ["acr", "anonymous call rejection", "gizli numara", "gizli numara engelleme"],
        "intent": "test",
        "keywords": ["acr", "gizli numara", "acr log", "acr db", "acr testi", "acr_pcfs_db", "subscriber_service_status", "sct_cc", "1700", "97.54", "98.51"],
        "title": "ACR (Gizli Numara Engelleme) Testi, Log/CDR Dizinleri, DB ve CLI Bilgileri",
        "answer": (
            "**ACR Test Dokümanı**'na göre ACR (Gizli Numara Engelleme) testi, DB sorguları, log/CDR dizinleri ve CLI restart adımları şunlardır:\n\n"
            "### 1. ACR Test Senaryosu ve DB Kontrolü (`10.248.98.51`)\n"
            "- **MySQL DB Bilgileri:**\n"
            "  - **IP / Port:** `10.248.98.51:3306`\n"
            "  - **Schema:** `acr_pcfs_db`\n"
            "  - **User / Pass:** `pcfs` / `New_2022`\n"
            "- **Önemli SQL Sorguları:**\n"
            "  ```sql\n"
            "  SELECT * FROM SUBSCRIBER_SERVICE_STATUS sss WHERE MSISDN = '905538173148';\n"
            "  SELECT * FROM SUBSCRIBER_SERVICE_STATUS sss WHERE ACR_STATUS = '1';\n"
            "  SELECT * FROM subscriber WHERE msisdn = '905538173148';\n"
            "  ```\n"
            "- **Test Koşumu:** OIM (`https://testonlineislemler.turktelekom.com.tr` veya `regonlineislemler`) üzerinden *Gizli Numara Engelleme* servisi açılır. DB'de `ACR_STATUS` ve `acr_enable` alanları `'1'` olan numaranın başına **`#31#`** eklenerek arama yapıldığında çağrının engellendiği doğrulanır.\n\n"
            "### 2. ACR Sunucu, CLI (`telnet 0 1700`) ve Log / CDR Dizinleri (`10.248.97.54`)\n"
            "- **Uygulama Sunucusu (SSH):** `10.248.97.54` (`Zubat00mat0`)\n"
            "  - **User / Pass:** `appuser` / `appuser123`\n"
            "- **CLI Bağlantısı:** Sunucuda `telnet 0 1700` komutu çalıştırılır (`admin` / `admin`). ACR, `SCT-CC` üzerinde çalışır ve `ENT.ID`'si **`207`**'dir.\n"
            "- **Log ve CDR Dizinleri:**\n"
            "  ```bash\n"
            "  # Uygulama Dizin:\n"
            "  cd /appdata/appuser/argela_sw/deploy/SCT_CC\n\n"
            "  # Uygulama Logları (SCT_CC ile başlayan loglar incelenir):\n"
            "  cd /appdata/appuser/argela_sw/deploy/LOGS\n\n"
            "  # Güncel Call CDR Dizini (Son 1 saatlik çağrı CDR'ları):\n"
            "  cd /appdata/appuser/argela_sw/deploy/SCT_CC/cdr\n\n"
            "  # Arşiv Call CDR Dizini (Saatlik yedeklenen CDR'lar):\n"
            "  cd /appdata/SCT_CDR\n"
            "  ```"
        ),
        "images": [
            "/api/assistant/image/acr_test_dokumani_0f73e5/img_002.png",
            "/api/assistant/image/acr_test_dokumani_0f73e5/img_003.png"
        ],
        "follow_ups": [
            "SCT (Çağrı Engelleme) testi ve logları nasıl kontrol edilir?",
            "PCFS testi ve logları nasıl kontrol edilir?"
        ]
    },

    # =========================================================================
    # 8. SCT TEST DOKÜMANI (SMART CALL TERMINATION)
    # =========================================================================
    {
        "id": "sct_test_log_db",
        "doc_id": "sct_test_dokumani_e1062a",
        "doc_title": "SCT Test Dokümanı",
        "system": "sct",
        "system_aliases": ["sct", "smart call termination", "çağrı engelleme", "whitelist", "blacklist"],
        "intent": "test",
        "keywords": ["sct", "smart call termination", "çağrı engelleme", "subscriber_list", "whitelist_id", "blacklist_id", "sct log", "sct db"],
        "title": "SCT (Çağrı Engelleme - Whitelist/Blacklist) Testi, DB, CLI ve Log/CDR Dizinleri",
        "answer": (
            "**SCT Test Dokümanı**'na göre SCT (Smart Call Termination - Çağrı Engelleme) testi, DB sorguları ve log/CDR dizinleri şunlardır:\n\n"
            "### 1. SCT Veritabanı (MySQL) Kontrolü (`10.248.98.51`)\n"
            "- **IP / Port:** `10.248.98.51:3306`\n"
            "- **User / Pass:** `pcfs` / `New_2022`\n"
            "- OIM üzerinden Çağrı Engelleme servisi açılan hattın `whitelist` ve `blacklist` kayıtları şu sorgularla kontrol edilir:\n"
            "  ```sql\n"
            "  SELECT * FROM subscriber_list WHERE MSISDN = '905552168015';\n"
            "  SELECT * FROM whitelist WHERE whitelist_id = '17375';\n"
            "  SELECT * FROM blacklist WHERE blacklist_id = '17376';\n"
            "  ```\n\n"
            "### 2. SCT Sunucu, CLI (`telnet 0 1700`) ve Log / CDR Dizinleri (`10.248.97.54`)\n"
            "- **SSH Sunucu:** `10.248.97.54` (`Zubat00mat0`) -> **User / Pass:** `appuser` / `appuser123`\n"
            "- **CLI Ekranı:** `telnet 0 1700` (`admin` / `admin`) -> `SCT-CC` (`ENT.ID = 207`) durumu kontrol edilir ve gerekirse restart edilir.\n"
            "- **Log ve CDR Dizinleri:**\n"
            "  ```bash\n"
            "  # Uygulama Logları (SCT_CC ile başlayan loglar):\n"
            "  cd /appdata/appuser/argela_sw/deploy/LOGS\n\n"
            "  # Güncel Call CDR Dizini (Son 1 saat):\n"
            "  cd /appdata/appuser/argela_sw/deploy/SCT_CC/cdr\n\n"
            "  # Arşiv Call CDR Dizini:\n"
            "  cd /appdata/SCT_CDR\n"
            "  ```"
        ),
        "images": [
            "/api/assistant/image/sct_test_dokumani_e1062a/img_002.png",
            "/api/assistant/image/sct_test_dokumani_e1062a/img_003.png"
        ],
        "follow_ups": [
            "ACR (Gizli Numara Engelleme) testi nasıl yapılır?",
            "PCFS testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 9. PCFS TEST DOKÜMANI (888 / 898 / 900)
    # =========================================================================
    {
        "id": "pcfs_test_log_db",
        "doc_id": "pcfs_test_dokumani_077d24",
        "doc_title": "PCFS Test Dokümanı",
        "system": "pcfs",
        "system_aliases": ["pcfs", "888", "898", "900", "pcfs_test"],
        "intent": "test",
        "keywords": ["pcfs", "888", "898", "900", "pcfs_test", "isallowed", "pcfs log", "pcfs db", "pcfs cdr"],
        "title": "PCFS (888 / 898 / 900) Testi, DB Sorguları ve Log/CDR Dizinleri",
        "answer": (
            "**PCFS Test Dokümanı**'na göre PCFS servisi DB kontrolleri, sunucu CLI bağlantısı ve log/CDR dizinleri şunlardır:\n\n"
            "### 1. PCFS Veritabanı (MySQL) Bilgileri ve Sorguları\n"
            "- **IP / Port:** `10.248.98.51:3306`\n"
            "- **Schema:** `pcfs_test`\n"
            "- **User / Password:** `pcfs` / `New_2022`\n"
            "- **Sorgu ve Tanım Örneği:**\n"
            "  ```sql\n"
            "  SELECT * FROM SUBSCRIBER s WHERE MSISDN = '905538173148';\n"
            "  INSERT INTO SUBSCRIBER(PREFIX, MSISDN, ISALLOWED, UPDATETIME)\n"
            "  VALUES (888, 905538173148, 1, '2025-07-03 10:38:22');\n"
            "  ```\n\n"
            "### 2. PCFS Sunucu, CLI ve Log / CDR Dizinleri (`10.248.97.54`)\n"
            "- **SSH Sunucu:** `10.248.97.54` (`Zubat00mat0`) -> **User / Pass:** `appuser` / `appuser123`\n"
            "- **CLI Ekranı:** `telnet 0 1700` komutuyla bağlanılarak çalışan uygulamaların durumu kontrol edilir.\n"
            "- **Log ve CDR Dizinleri:**\n"
            "  ```bash\n"
            "  # Deployment Dizini:\n"
            "  cd /appdata/appuser/argela_sw/deploy/PCFS\n\n"
            "  # Uygulama Logları:\n"
            "  cd /appdata/appuser/argela_sw/deploy/LOGS\n\n"
            "  # Güncel Call CDR Dizini (Son 1 saat):\n"
            "  cd /appdata/appuser/argela_sw/deploy/PCFS/cdr\n\n"
            "  # Arşiv Call CDR Dizini:\n"
            "  cd /appdata2/PCFS_CDR\n"
            "  ```"
        ),
        "images": [
            "/api/assistant/image/pcfs_test_dokumani_077d24/img_002.png",
            "/api/assistant/image/pcfs_test_dokumani_077d24/img_003.png"
        ],
        "follow_ups": [
            "ACR testi ve log dizinleri nelerdir?",
            "BTK JRT kriz anonsu nasıl aktif edilir?"
        ]
    },

    # =========================================================================
    # 10. BTK JRT TEST DOKÜMANI (KRİZ ANONSU)
    # =========================================================================
    {
        "id": "btk_jrt_test_log_db",
        "doc_id": "btk_jrt_test_dokumani_e0008d",
        "doc_title": "BTK JRT Test Dokümanı",
        "system": "btk_jrt",
        "system_aliases": ["btk jrt", "jrt", "btk", "kriz anonsu", "scp_ocs", "mvpn_ocs", "crisisannounceid"],
        "intent": "test",
        "keywords": ["btk", "jrt", "btk jrt", "kriz anonsu", "scp_ocs", "mvpn_ocs", "crisisannounceid", "crisis_announce_id", "57.34", "57.35", "post_jrt_ocs"],
        "title": "BTK JRT (Kriz Anonsu) Aktif/Pasif Etme, DB, CLI ve Log/CDR Dizinleri",
        "answer": (
            "**BTK JRT Test Dokümanı**'na göre BTK Kriz Anonsu (`SCP_OCS` ve `MVPN_OCS`) aktif/pasif etme, sunucu/DB erişim bilgileri ve log/CDR dizinleri şunlardır:\n\n"
            "### 1. Veritabanı (DB) Konfigürasyonu\n"
            "- **Bireysel (`SCP_OCS` - MySQL):**\n"
            "  - **Bağlantı:** `mysql://10.245.57.35:3306/avea_test_scp`\n"
            "  - **User / Password:** `mysqldba` / `argPass123*`\n"
            "  - **Tablo / Parametre:** `general_properties` tablosundaki **`CRISISANNOUNCEID`** değeri güncellenir.\n"
            "- **Kurumsal (`MVPN_OCS` - Oracle):**\n"
            "  - **Bağlantı:** `Oracle://10.248.71.149:1521/mvpn`\n"
            "  - **User / Password:** `MVPN_OCS` / `MVPN_OCS123***`\n"
            "  - **Tablo / Parametre:** `SYSTEMPROPERTY` tablosundaki **`CRISIS_ANNOUNCE_ID`** değeri güncellenir.\n\n"
            "### 2. Sunucu (SSH) ve CLI (`telnet 0 1700`) Kontrolleri\n"
            "- **JRT / OCS Sunucusu (SSH):** `10.245.57.34` (Port: `22`)\n"
            "  - **User / Password:** `root` / `ertanse123*`\n"
            "- **JRT CLI Ekranı:** Sunucu üzerinden `telnet 0 1700` ile bağlanılır (**User / Pass:** `admin` / `admin`) ve JRT servisi aktif/pasif yönetimi yapılır.\n\n"
            "### 3. Log ve CDR Dizinleri (`10.245.57.34`)\n"
            "```bash\n"
            "# Uygulama Log Dizini:\n"
            "cd /argela/deploy/LOGS\n\n"
            "# Postpaid Kriz Anonsu CDR Dizini:\n"
            "cd /argela_data/CDR/POST_JRT_OCS\n\n"
            "# Prepaid Kriz Anonsu CDR Dizini:\n"
            "cd /argela_data/CDR/PRE_JRT_OCS\n\n"
            "# MVPN Kurumsal Kriz Anonsu CDR Dizini:\n"
            "cd /argela_data/CDR/MVPN_OCS\n"
            "```"
        ),
        "images": [
            "/api/assistant/image/btk_jrt_test_dokumani_e0008d/img_002.png",
            "/api/assistant/image/btk_jrt_test_dokumani_e0008d/img_004.png"
        ],
        "follow_ups": [
            "CMAS (Acil Durum Hücre Yayını) testi nasıl yapılır?",
            "MNP Tone testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 11. CMAS TEST DOKÜMANI
    # =========================================================================
    {
        "id": "cmas_test_kuyruk_log",
        "doc_id": "cmas_test_dokumani_c29846",
        "doc_title": "CMAS Test Dokümanı",
        "system": "cmas",
        "system_aliases": ["cmas", "cell broadcast", "cbe", "acil durum", "hücre yayını", "rabbitmq"],
        "intent": "test",
        "keywords": ["cmas", "pcs status", "rabbitmq", "rabbitmqctl", "purge_queue", "kuyruk temizleme", "selected_cells", "request_5g", "99.31", "99.42", "99.35", "125.68"],
        "title": "CMAS (2G/3G/4G/5G) Testi, Servis/Kuyruk Yönetimi, DB ve Erişim Bilgileri",
        "answer": (
            "**CMAS Test Dokümanı**'na göre CMAS sunucu/servis yönetimi, RabbitMQ kuyruk temizleme, DB üzerinden 2G/3G/4G/5G mesaj gönderimi ve trace kontrolleri şöyle yapılır:\n\n"
            "### 1. CMAS Sunucu, GUI, RabbitMQ ve DB Erişim Bilgileri\n"
            "- **Uygulama Sunucuları (SSH):** `10.248.99.42` (`cmasappp02` / `Noibat03mat0`) ve `10.248.99.31` (`cmasappp03` / `Noibat04mat0`)\n"
            "  - **User / Password:** `cmasuser` / `cmas123`\n"
            "- **CMAS Web GUI:** `http://10.248.125.68/messages/create-message`\n"
            "  - **User / Password:** `operator@operator.com` / `istlink_oper1234`\n"
            "- **RabbitMQ GUI:** `http://10.248.99.42:15672/#/queues/%2F/4G_module`\n"
            "  - **User / Password:** `rabbituser` / `CmasUser123`\n"
            "- **CMAS DB (MySQL):** `10.248.99.35` (`cmasdbt04`)\n"
            "  - **Database:** `cbe` | **User / Password:** `cmas_app` / `Cmas_App2527`\n\n"
            "### 2. Cluster Servis Kontrolü (`pcs`) ve RabbitMQ Kuyruk Temizleme\n"
            "```bash\n"
            "# Makine ve servislerin ayakta olduğunu kontrol etme:\n"
            "sudo pcs status\n\n"
            "# Servisleri açma / kapatma (enable / disable):\n"
            "sudo pcs resource enable scheduler_service\n"
            "sudo pcs resource enable MME_MOD\n"
            "sudo pcs resource enable GEO_4G\n"
            "sudo pcs resource enable responseworker_service_4G\n\n"
            "# RabbitMQ kuyruktaki mesajları listeleme ve temizleme:\n"
            "sudo rabbitmqctl list_queues\n"
            "sudo rabbitmqctl purge_queue 4G\n"
            "```\n\n"
            "### 3. CMAS DB (`cbe`) Üzerinden 2G / 3G / 4G / 5G Gönderimi\n"
            "- **Sorgular:**\n"
            "  ```sql\n"
            "  -- 4G ve 5G NSA için:\n"
            "  SELECT * FROM cbe._main WHERE msg_generation = 4 ORDER BY timeStamp DESC LIMIT 10;\n"
            "  -- 3G için msg_generation = 3, 2G için msg_generation = 2\n"
            "  ```\n"
            "- **`selected_cells` Formatları:**\n"
            "  - **Nokia 4G:** `[{\"C\":\"10.245.78.148\",\"N\":[{\"s\":10310}]}]`\n"
            "  - **Huawei 4G:** `[{\"C\":\"10.245.78.148\",\"N\":[{\"s\":8705035}]}]`\n"
            "  - **Huawei 3G:** `[{\"C\":\"10.248.183.245\",\"N\":[{\"s\":55501,\"l\":43490}]}]`\n"
            "  - **Nokia 3G:** `[{\"C\":\"10.245.88.13\",\"N\":[{\"s\":57376,\"l\":43490}]}]`\n"
            "  - **Huawei 2G:** `[{\"C\":\"10.245.58.127\",\"T\":2,\"N\":[{\"s\":1111,\"l\":53402}]}]`\n"
            "- **5G Gönderimi:** `request_5g` tablosunda ilgili ID için `serial_number` alanı son değerin **`+16`** fazlası olacak şekilde update edilir; `_main` tablosunda `status_id = 2` yapılarak gönderim tetiklenir ve Wireshark SSH Remote Capture (`10.248.99.42` / `10.248.99.31`) ile trace kontrol edilir."
        ),
        "images": [
            "/api/assistant/image/cmas_test_dokumani_c29846/img_010.png"
        ],
        "follow_ups": [
            "Cihazlarda 2G/3G/4G/5G şebeke sabitleme nasıl yapılır?",
            "BTK JRT kriz anonsu nasıl aktif edilir?"
        ]
    },

    # =========================================================================
    # 12. CENTREX TEST DOKÜMANI
    # =========================================================================
    {
        "id": "centrex_test_log_db",
        "doc_id": "centrex_test_dokumani_9afa7d",
        "doc_title": "Centrex Test Dokümanı",
        "system": "centrex",
        "system_aliases": ["centrex", "la generate", "iwis", "mps_faz1", "kurumsal santral"],
        "intent": "test",
        "keywords": ["centrex", "la generate", "kısa kod", "şube", "iwis.log", "mps_faz1.log", "oimt1", "oimt3", "237", "248", "68.68"],
        "title": "Centrex Testi, LA Generate, Kurumsal OIM Şifre Setleme, DB ve Log Bilgileri",
        "answer": (
            "**Centrex Test Dokümanı**'na göre Centrex data hazırlığı, Kurumsal OIM girişi, DB ve log kontrol adımları şunlardır:\n\n"
            "### 1. LA Generate ile Kurumsal Data Oluşturma\n"
            "- **Fonksiyonel LA Generate:** `http://10.248.68.68:8202/ccapps/login.aspx`\n"
            "- **Regresyon LA Generate:** `http://10.248.68.68:8302/ccapps/login.aspx`\n"
            "- Zorunlu alanlar doldurularak aktivasyon başlatılır (10-15 dk içinde tamamlanır).\n\n"
            "### 2. Admin Data İçin Kurumsal OIM Şifre (`001234`) Tanımlama\n"
            "1. SSO kullanıcı oluşturma linki çalıştırılır:\n"
            "   - **Fonksiyonel:** `http://10.248.67.233:8080/mps/customercare/interfaces/userCreateWithSSO.jsp?userMsisdn=905012632299&userName=test&sms=false&channel=9`\n"
            "   - **Regresyon:** `http://10.248.67.235:9004/mps/customercare/interfaces/userCreateWithSSO.jsp?userMsisdn=905012254623&userName=test&sms=false&channel=9`\n"
            "2. OIM DB'de aşağıdaki şifre scripti çalıştırılır:\n"
            "   ```sql\n"
            "   UPDATE aaa_user\n"
            "   SET password = get_hash_val('001234', UPPER('sh1')),\n"
            "       LOGIN_STATUS = '3',\n"
            "       IS_ALLOWED_LOGINSMS = 'N',\n"
            "       PASSWORD_EXPIRE_DATE = '12.12.2026'\n"
            "   WHERE user_name = '05538173126';\n"
            "   ```\n"
            "3. Kurumsal OIM'e (`https://testonlineislemler.turktelekom.com.tr/mps/portal?cmd=login` veya `regonlineislemler`) **`001234`** şifresi ile girilerek Centrex kısa kod, şube ve mobil hat ekleme işlemleri yapılır.\n\n"
            "### 3. Centrex / OIM DB ve Log Sunucu Bilgileri\n"
            "- **OIM Fonksiyonel DB:** `10.248.67.236:1521` | **DB:** `OIMT1` | **User:** `AAA05`\n"
            "- **OIM Regresyon DB:** `10.248.67.252:1521` | **DB:** `OIMT3` | **User / Pass:** `AA05` / `oimtest123`\n"
            "- **Fonksiyonel Log Sunucusu (`10.248.67.237` - `oimtest`/`oimtest123`):**\n"
            "  ```bash\n"
            "  cd /appdata/domains/oim_test1\n"
            "  # mps_faz1.log ve iwis.log dosyaları kontrol edilir\n"
            "  # Server logları için:\n"
            "  cd /appdata/domains/oim_test1/servers/oim_m3/logs\n"
            "  ```\n"
            "- **Regresyon Log Sunucusu (`10.248.67.248` - `oimtest`/`oimtest123`):**\n"
            "  ```bash\n"
            "  cd /appdata/domains/oim_test3\n"
            "  # mps_faz1.log ve iwis.log dosyaları kontrol edilir\n"
            "  cd /appdata/domains/oim_test3/servers/oim_admin/logs\n"
            "  ```"
        ),
        "images": [
            "/api/assistant/image/centrex_test_dokumani_9afa7d/img_002.png",
            "/api/assistant/image/centrex_test_dokumani_9afa7d/img_005.png"
        ],
        "follow_ups": [
            "OIM'de log nasıl alınır?",
            "5G Kurumsal Sistem Bilgileri testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 13. MAP-GW TEST DOKÜMANI
    # =========================================================================
    {
        "id": "map_gw_test_curl_log",
        "doc_id": "map_gw_test_dokumani_0a9a43",
        "doc_title": "MAP-GW Test Dokümanı",
        "system": "map_gw",
        "system_aliases": ["map-gw", "map gw", "mapgw", "map gateway", "mapgwservlet", "sendati4lte"],
        "intent": "test",
        "keywords": ["map-gw", "map gw", "mapgw", "curl", "servlet", "mapgwservlet.log", "70.103", "sendati4lte", "log"],
        "title": "MAP-GW Sunucu Erişimi, Curl Sorgusu ve Servlet Log Kontrolü",
        "answer": (
            "**MAP-GW Test Dokümanı**'na göre MAP-GW sunucusuna bağlantı, `curl` ile sorgu atma ve log çekme işlemleri şöyle yapılır:\n\n"
            "### 1. MAP-GW Sunucu (SSH) Bilgileri\n"
            "- **Hostname / IP:** `10.248.70.103` (`MAP-GW`)\n"
            "- **User / Password:** `appuser` / `Appuser123`\n\n"
            "### 2. MAP-GW Log Çekme (`mapgwservlet.log`)\n"
            "MAP-GW sunucusuna bağlandıktan sonra servlet log dizinine gidilerek `mapgwservlet.log` dosyası takip edilir:\n"
            "```bash\n"
            "cd /appdata/logs/servlet\n"
            "tail -f mapgwservlet.log\n"
            "```\n"
            "Uygulamalar tarafından test dataları için gönderilen tüm XML Request ve Response'lar bu log dosyasında görülür.\n\n"
            "### 3. MAP-GW Üzerinden `curl` Sorgusu Çalıştırma\n"
            "Sunucuda dizin fark etmeksizin aşağıdaki `curl` komutuyla (`request operation` ve `msisdn` alanları güncellenerek) doğrudan istek gönderilebilir:\n"
            "```bash\n"
            "curl -vvv --location 'http://10.248.70.103:8080/servlet/servletler' \\\n"
            "  --header 'Content-Type: application/xml' \\\n"
            "  --data '<request operation=\"SendATI4LTE\" ref=\"test\">...</request>'\n"
            "```"
        ),
        "images": [
            "/api/assistant/image/map_gw_test_dokumani_0a9a43/img_010.png"
        ],
        "follow_ups": [
            "Konumlandırma Servisleri (ENL / LGW / AÇK) testi nasıl yapılır?",
            "SMSC log ve trace alma nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 14. KONUMLANDIRMA SERVİSLERİ TEST DOKÜMANI (ENL - LGW - AÇK)
    # =========================================================================
    {
        "id": "konumlandirma_test_log",
        "doc_id": "konumlandirma_servisleri_test_dokumani_713b88",
        "doc_title": "Konumlandırma Servisleri Test Dokümanı",
        "system": "konumlandirma",
        "system_aliases": ["konumlandırma", "konumlandirma", "enl", "lgw", "açk", "ack", "nlg", "nls", "fdspm", "acil_lbs"],
        "intent": "test",
        "keywords": ["konumlandırma", "enl", "lgw", "açk", "nlg", "nls", "wget", "fdspm.log", "tcpdump", "69.26", "69.115", "10083", "acil_lbs"],
        "title": "Konumlandırma Servisleri (ENL-LGW-AÇK) Testi, wget Komutu, fdspm.log ve NLG/NLS Bilgileri",
        "answer": (
            "**Konumlandırma Servisleri Test Dokümanı**'na göre ENL, LGW ve AÇK (MT-LR / NI-LR) konum testleri, log takibi ve sunucu/GUI erişim bilgileri şunlardır:\n\n"
            "### 1. Sunucu (SSH), NLG/NLS GUI ve AÇK DB Bilgileri\n"
            "- **SSH Sunucuları (`mpcadmin` / `Mpc_adm123`):**\n"
            "  - `enltestnlg01`: `10.248.69.26` | `enltestnls01`: `10.248.69.27`\n"
            "  - `enltestnlg02`: `10.248.69.115` | `enltestnls02`: `10.248.69.116`\n"
            "- **Test1 NLG / NLS GUI (`SysAdmin` / `Yedrena#%61453`):**\n"
            "  - NLG: `http://10.248.69.26:10083` | NLS: `http://10.248.69.27:10083`\n"
            "- **Test2 NLG / NLS GUI (`SysAdmin` / `Wind_#10`):**\n"
            "  - NLG: `http://10.248.69.115:10083` | NLS: `http://10.248.69.116:10083`\n"
            "- **AÇK DB Bilgileri:** **User:** `ACIL_LBS` | **Password:** `ACIL_LBS_123`\n\n"
            "### 2. Test Koşumu (`wget`), Log (`fdspm.log`) ve Trace (`tcpdump`)\n"
            "1. **Trace Başlatma:** Test başlamadan önce paket kaydı başlatılır:\n"
            "   ```bash\n"
            "   tcpdump -s 0 -vv -i any -w LgwTTaboneACK1205.pcap\n"
            "   ```\n"
            "2. **Log Takibi (`fdspm.log`):**\n"
            "   ```bash\n"
            "   cd /var/opt/fds/logs\n"
            "   tail -f fdspm.log\n"
            "   ```\n"
            "3. **`wget` ile XML Konum İsteği Gönderme:**\n"
            "   XML dosyasındaki (`eme_deneme.xml`) `MSISDN` güncellendikten sonra aşağıdaki komut çalıştırılır:\n"
            "   ```bash\n"
            "   wget -q -S -O - --header=\"Content-Type: text/xml\" --no-check-certificate --post-file=eme_deneme.xml http://10.248.144.34:10035/newrequest\n"
            "   ```"
        ),
        "images": [
            "/api/assistant/image/konumlandirma_servisleri_test_dokumani_713b88/img_001.jpeg"
        ],
        "follow_ups": [
            "MAP-GW curl sorgusu ve log kontrolü nasıl yapılır?",
            "CMAS trace kontrolü nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 15. FWA - MAGNET TEST DOKÜMANI
    # =========================================================================
    {
        "id": "fwa_magnet_test_log",
        "doc_id": "fwa_magnet_test_dokumani_c64357",
        "doc_title": "FWA-MAGNET Test Dokümanı",
        "system": "fwa_magnet",
        "system_aliases": ["fwa", "magnet", "fwa magnet", "asb", "simlock", "locationlock"],
        "intent": "test",
        "keywords": ["fwa", "magnet", "asb", "osb_m01", "submitdataspeedprofileupdate", "sms_outgoing", "cmpdb", "68.165", "68.164", "simlock", "locationlock"],
        "title": "FWA - MAGNET Testi, ASB Log Çekme ve CMPDB SMS Sorgusu",
        "answer": (
            "**FWA-MAGNET Test Dokümanı**'na göre FWA Magnet (Simlock / Locationlock) testlerinde ön hazırlık, ASB log kontrolü ve CMPDB SMS doğrulaması şöyle yapılır:\n\n"
            "### 1. Ön Hazırlık\n"
            "- Case koşumu öncesinde data numarası ve iletişim numarası **SMSC Admin Portal** üzerinden **WhiteList**'e eklenmelidir.\n\n"
            "### 2. ASB Sunucularından Log Çekme (`10.248.68.165` / `10.248.68.164`)\n"
            "- **ASB Fonksiyonel SSH:** `10.248.68.165`\n"
            "- **ASB Regresyon SSH:** `10.248.68.164`\n"
            "- ASB makinelerinde data numarası ile loglar `grep` komutuyla çekilir:\n"
            "  ```bash\n"
            "  grep 5513599452 osb_m01_n*_app.log\n"
            "  ```\n"
            "- Log içerisinde **`EBS_LINE_OPERATIONS_WS_PS|submitDataSpeedProfileUpdate`** servisinin içeriğine bakılarak test koşulan numara ve location/simlock aksiyonu kontrol edilir.\n\n"
            "### 3. CMP DB Üzerinden SMS Kontrolü\n"
            "- **CMPDB (Fonksiyonel):** `10.248.71.115:1521`\n"
            "- **CMPDB1 (Regresyon):** `10.248.98.10:1529`\n"
            "- Tetikleme sonrası mesajın gidip gitmediği şu SQL sorgusuyla kontrol edilir:\n"
            "  ```sql\n"
            "  SELECT * FROM CMP_MOBILE.SMS_OUTGOING\n"
            "  WHERE TARGET_ADDRES = '905513599452'\n"
            "  ORDER BY CREATE_DATE DESC;\n"
            "  ```"
        ),
        "images": [
            "/api/assistant/image/fwa_magnet_test_dokumani_c64357/img_002.png",
            "/api/assistant/image/fwa_magnet_test_dokumani_c64357/img_003.png"
        ],
        "follow_ups": [
            "SMSC Admin Portal'da WhiteList ekleme nasıl yapılır?",
            "5G Kurumsal Sistem Bilgileri Magnet testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 16. MNP TONE TEST DOKÜMANI
    # =========================================================================
    {
        "id": "mnp_tone_test_db",
        "doc_id": "mnp_tone_test_dokumani_cc4dd1",
        "doc_title": "MNP Tone Test Dokümanı",
        "system": "mnp_tone",
        "system_aliases": ["mnp tone", "mnp", "numara taşınabilirliği", "uyarı tonu"],
        "intent": "test",
        "keywords": ["mnp", "mnp tone", "is_tone_enabled", "subscription", "71.149", "57.34", "uyarı tonu"],
        "title": "MNP Tone (Numara Taşınabilirliği Uyarı Tonu) Testi, DB ve Sunucu Bilgileri",
        "answer": (
            "**MNP Tone Test Dokümanı**'na göre Numara Taşınabilirliği Uyarı Tonu testi, DB sorguları ve sunucu bilgileri şunlardır:\n\n"
            "### 1. MNP Tone DB Bilgileri ve SQL Sorguları (`10.248.71.149`)\n"
            "- **DB Bağlantı:** `10.248.71.149:1521`\n"
            "- **Username / Password:** `MNP_TONE` / `argPass123*`\n"
            "- **Sorgulama ve Aktif Etme:**\n"
            "  ```sql\n"
            "  SELECT * FROM SUBSCRIPTION WHERE MSISDN = '905550657556';\n\n"
            "  UPDATE SUBSCRIPTION\n"
            "  SET IS_TONE_ENABLED = 'Y'\n"
            "  WHERE MSISDN = '905550657556';\n"
            "  ```\n\n"
            "### 2. Test Koşumu ve Sunucu Bilgisi\n"
            "- OIM (`https://testonlineislemler.turktelekom.com.tr` veya `regonlineislemler`) üzerinden *Numara Taşınabilirliği Uyarı Tonu* servisi açık olan ve DB'de `SUBSCRIPTION` tablosunda `IS_TONE_ENABLED = 'Y'` olan numaradan B numarasına arama yapılır ve uyarı tonunun duyulduğu kontrol edilir.\n"
            "- **Uygulama Sunucusu (`Testocsargela1`):** `10.245.57.34` (**User / Pass:** `root` / `ertanse123*`)"
        ),
        "images": [
            "/api/assistant/image/mnp_tone_test_dokumani_cc4dd1/img_002.png"
        ],
        "follow_ups": [
            "BTK JRT testi nasıl yapılır?",
            "RBT (İşitme Engelli Anonsu) testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 17. RBT TEST DOKÜMANI (RING BACK TONE / İŞİTME ENGELLİ ANONSU)
    # =========================================================================
    {
        "id": "rbt_test_log_db",
        "doc_id": "rbt_test_dokumani_e179a2",
        "doc_title": "RBT Test Dokümanı",
        "system": "rbt",
        "system_aliases": ["rbt", "ring back tone", "işitme engelli", "aa_aural_announce", "enans"],
        "intent": "test",
        "keywords": ["rbt", "ring back tone", "işitme engelli", "aa_aural_announce", "rbt_enans_subcriber", "ps_subscriber_services", "avea_ref_scl_ctgry", "72.32", "rbt log", "rbt db"],
        "title": "RBT (Ring Back Tone & İşitme Engelli Anonsu) Testi, SoapUI, DB ve Log Bilgileri",
        "answer": (
            "**RBT Test Dokümanı**'na göre RBT ve İşitme Engelli Bilgilendirme Anonsu testleri, SoapUI servisleri, DB tabloları ve log dizinleri şunlardır:\n\n"
            "### 1. SoapUI ve Opera DB Ön Hazırlık\n"
            "- **SoapUI WSDL / Endpoint:**\n"
            "  - **Test1:** `http://10.248.68.188:80/EBS_ASSET_MODIFY_OPERATIONS` (`?wsdl`)\n"
            "  - **Test3:** `http://10.248.68.161:80/EBS_ASSET_MODIFY_OPERATIONS`\n"
            "  - **Opera Doküman Servisi:** `http://10.248.67.23:8001/MTS/webservices/AVTEPDOCWSDocumentService`\n"
            "- **Opera DB Özel Kategori Kontrolü:**\n"
            "  ```sql\n"
            "  SELECT * FROM unicorn.AVEA_REF_SCL_CTGRY WHERE nat_id = '88330673750';\n"
            "  ```\n"
            "- İşitme engelli anonsu için `EbsAssetModifyCharsRequest` içerisinde `<name>aa_aural_announce</name>` (`Bilgilendirme anonsunun dinletilmesini istiyorum`) karakteristiği gönderilir.\n\n"
            "### 2. Argela DB ve RBT DB Kontrolleri\n"
            "- **Argela DB (MariaDB - `10.248.98.51`):** `RBT_ENANS_SUBCRIBER` tablosunda abonenin rbt/enans kaydı kontrol edilir.\n"
            "- **RBT DB (MS SQL Server):**\n"
            "  - **IP / Port:** `10.248.72.32:1433` (`Hostname: UMOVCDBT00`, `TNS: 10.248.72.32\\RBT,1433`)\n"
            "  - **User / Password:** `RBT` / `RBT_2025*`\n"
            "  - **Tablo:** `ps_subscriber_services` tablosunda kullanılan `msisdn`'in `status` değeri **`1`** olmalıdır.\n\n"
            "### 3. RBT Sunucu ve Log Dizini (`10.248.97.54`)\n"
            "- **Sunucu IP / User:** `10.248.97.54` (`appuser` / `appuser123`)\n"
            "- **Log Dizini:**\n"
            "  ```bash\n"
            "  cd /appdata/appuser/argela_sw/deploy/LOGS\n"
            "  ```"
        ),
        "images": [
            "/api/assistant/image/rbt_test_dokumani_e179a2/img_010.png"
        ],
        "follow_ups": [
            "ACR ve SCT log dizinleri nelerdir?",
            "MNP Tone testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 18. SMSC TEST DOKÜMANI
    # =========================================================================
    {
        "id": "smsc_log_cdr_trace",
        "doc_id": "smsc_4e6616",
        "doc_title": "SMSC / SMSC Test Dokümanı",
        "system": "smsc",
        "system_aliases": ["smsc", "sms", "a2p", "p2p", "p2a", "canvas", "submit sm"],
        "intent": "log",
        "keywords": ["smsc log", "smsc cdr", "edr", "trace", "tcpdump", "cluster_7_a2p", "cluster_7_p2p", "coeadmin", "78.149", "78.139", "spill", "sweep"],
        "title": "SMSC (A2P / P2P / P2A) Sunucu SSH, Log, CDR, EDR Dizinleri ve Trace Alma",
        "answer": (
            "**SMSC Test Dokümanı**'na göre SMSC (A2P ve P2P/P2A) sunucu SSH bilgileri, log/CDR/EDR dizinleri ve `tcpdump` ile trace alma komutları şunlardır:\n\n"
            "### 1. A2P SMSC Sunucu (SSH) ve Log Dizinleri\n"
            "- **A2P Test1 Sunucuları:** `10.248.78.149`, `10.248.78.159`\n"
            "- **A2P Test2 Sunucuları:** `10.248.78.214`, `10.248.78.215`\n"
            "- **A2P Sinyalleşme Makineleri:** `10.248.78.222`, `10.248.78.223`\n"
            "- **User / Password:** `coeadmin` / `T3l3Vcp@2021!`\n"
            "- **A2P Log Dizini:**\n"
            "  ```bash\n"
            "  cd /space/log/cluster_7_a2p/logs\n"
            "  ls -ltr\n"
            "  tail -f <son_olusan_log_dosyasi>\n"
            "  ```\n\n"
            "### 2. P2P & P2A SMSC Sunucu (SSH) ve Log Dizinleri\n"
            "- **P2P Test1 Sunucuları:** `10.248.78.139`, `10.248.78.225`\n"
            "- **P2P Test2 Sunucuları:** `10.248.78.183`, `10.248.78.184`\n"
            "- **P2P Sinyalleşme Makineleri:** `10.248.78.181`, `10.248.78.182`\n"
            "- **User / Password:** `coeadmin` / `T3l3Vcp@2021!999`\n"
            "- **P2P Log Dizini:**\n"
            "  ```bash\n"
            "  cd /space/log/cluster_7_p2p/logs\n"
            "  ls -ltr\n"
            "  ```\n\n"
            "### 3. CDR ve EDR Dizinleri\n"
            "```bash\n"
            "# Anlık CDR için:\n"
            "cd /space/cdr/smsc/spill/ChargingServiceName/0\n"
            "tail -f <olusan_cdr_dosyasi>\n\n"
            "# Geçmiş (Önceden Oluşan) CDR'lar için:\n"
            "cd /space/cdr/smsc/sweep/ChargingServiceName/0\n"
            "tail -f TLNC_smsscappt20_************_****.cdr\n\n"
            "# EDR Dizini:\n"
            "cd /space/edr/smsc/eventcdr/\n"
            "tail -f SmscCdr.smsscappt00\n"
            "```\n\n"
            "### 4. Trace (`tcpdump`) Alma Komutu\n"
            "İlgili SSH makinesinde aşağıdaki komut çalıştırılır ve oluşan `.pcap` dosyası SFTP ile `/tmp` dizininden indirilip Wireshark'ta (`sccp` filtresiyle) incelenir:\n"
            "```bash\n"
            "sudo /usr/sbin/tcpdump -i any -s0 -vvv -w /tmp/NWOriginal_`hostname`_$(date +%F_%H%M%S).pcap\n"
            "```"
        ),
        "images": [
            "/api/assistant/image/smsc_4e6616/img_006.png",
            "/api/assistant/image/smsc_4e6616/img_008.png"
        ],
        "follow_ups": [
            "SMSC Admin Portal WhiteList ekleme ve Submit SM Demo kullanımı nasıl yapılır?",
            "FWA Magnet CMPDB SMS kontrolü nasıl yapılır?"
        ]
    },
    {
        "id": "smsc_whitelist_ve_submit_sm",
        "doc_id": "smsc_4e6616",
        "doc_title": "SMSC / SMSC Test Dokümanı",
        "system": "smsc",
        "system_aliases": ["smsc", "sms", "admin portal", "canvas tool", "submit sm", "whitelist"],
        "intent": "test",
        "keywords": ["whitelist", "submit sm", "admin portal", "canvas", "canvas tool", "a2p", "p2p", "p2a", "070749", "5124"],
        "title": "SMSC Admin Portal WhiteList Ekleme, Canvas Tool ve Submit SM Demo ile SMS Gönderimi",
        "answer": (
            "**SMSC Test Dokümanı**'na göre SMSC Admin Portal'da WhiteList ekleme, Canvas Tool ve Submit SM Demo ile SMS testi şu adımlarla yapılır:\n\n"
            "### 1. SMSC Admin Portal Giriş ve WhiteList Ekleme\n"
            "- **Test 1 (Fonksiyonel) URL:** `https://smsctest.turktelekom.com.tr/adminportal/app.html#!/login` (`https://10.248.68.86/adminportal/app.html#!/login`)\n"
            "- **Test 2 (Regresyon) URL:** `https://smsctest2.turktelekom.com.tr/adminportal/app.html#!/dashboard` (`https://10.248.68.87/adminportal/app.html#!/login`)\n"
            "- **Kullanıcı Adı / Şifre:** `070749` / `123_testQ`\n"
            "- **WhiteList Ekleme Adımları:**\n"
            "  1. **Products -> SMSC Center [A2P] -> Screening List -> White List** menüsüne tıklanır.\n"
            "  2. **Add new entry** denilerek numara veya numara aralığı (`905538173269-905538173275`) hem **incoming traffic** hem de **outgoing traffic** alanına eklenir.\n\n"
            "### 2. Canvas Tool (System ID & Password Öğrenme)\n"
            "- **Test 1 Canvas Tool:** `https://10.248.78.166:8020/`\n"
            "- **Test 2 Canvas Tool:** `https://10.248.78.218:8020/`\n"
            "- **User / Password:** `coeadmin` / `T3l3Vcp@2021!`\n"
            "- A2P için `test1_cluster_7_a2p`, P2P için `test1_cluster_7_p2p` seçilir. `smsc -> applications` kısmından uygulamanın **System ID** ve **Password** bilgilerine ulaşılır.\n\n"
            "### 3. Submit SM Demo ile A2P SMS Gönderimi ve Kontrolü\n"
            "1. **Submit SM Demo** (`.exe`) çalıştırılır.\n"
            "2. **IP Address** alanı Test 1 için **`10.248.66.86`** (veya `10.248.68.86`), Test 2 için **`10.248.68.87`** seçilir.\n"
            "3. Canvas Tool'dan alınan `System ID` ve `Password` girilir -> **Init Interface** tıklanır -> **Login T+R** seçilir.\n"
            "4. `Origin Address` kısmına uygulamanın kısa numarası/başlığı, `Destination Address` kısmına `905XXXXXXXXX` yazılıp gönderim sağlanır.\n"
            "5. **Gönderim Kontrolü:** Admin Portal'da **Products -> SMSC Center [A2P] -> Troubleshootings** ekranından `90**********` ile sorgulama yapılır (`DELIVERY SUCCESSFUL`). **Actions -> Show details** içindeki `hostname` alanından hangi makineye düştüğü görülür."
        ),
        "images": [
            "/api/assistant/image/smsc_4e6616/img_001.png",
            "/api/assistant/image/smsc_4e6616/img_003.png",
            "/api/assistant/image/smsc_4e6616/img_006.png"
        ],
        "follow_ups": [
            "SMSC log, CDR ve EDR dizinleri nerededir?",
            "SMSC'de tcpdump ile trace nasıl alınır?"
        ]
    },

    # =========================================================================
    # 19. 5G KURUMSAL SİSTEM BİLGİLERİ TEST DOKÜMANI
    # =========================================================================
    {
        "id": "5g_kurumsal_sistem_bilgileri",
        "doc_id": "5g_kurumsal_sistem_bilgileri_test_dokumani_04d782",
        "doc_title": "5G_Kurumsal Sistem Bilgileri Test Dokümanı",
        "system": "5g_kurumsal",
        "system_aliases": ["5g", "5g kurumsal", "kurumsal apn", "statik ip", "msisdn forwarding", "free url", "url apn", "radius", "3gbackup"],
        "intent": "test",
        "keywords": ["5g", "5g kurumsal", "msisdn forwarding", "free url", "statik ip", "url apn", "kurumsal apn", "radius", "3gbackup", "ggsn"],
        "title": "5G Kurumsal Sistem Bilgileri Testi (MSISDN Forwarding, Free URL, Statik IP, Kurumsal APN, Radius, 3GBackup)",
        "answer": (
            "**5G Kurumsal Sistem Bilgileri Test Dokümanı**'na göre kurumsal 5G/data servislerinin tanımı ve test koşum adımları şunlardır:\n\n"
            "1. **MSISDN Forwarding:**\n"
            "   - Tanımlı web sayfasına erişildiğinde GGSN üzerinden abonenin `MSISDN`, `APN`, `Rat Type` ve `Bearer Type` bilgilerinin müşteri sunucusuna iletilmesini sağlar (*Not: İnternet APN üzerinden HTTPS protokolünde MSISDN forwarding mümkün değildir*).\n"
            "   - **Testi:** Data oluşturulur -> Mobil Network test ekibine MSISDN ve URL iletilip trace açtırılır -> Telefondan test şebekesine attach olunup URL'e girilir ve saatler not edilerek CDR kontrolü yapılır.\n\n"
            "2. **Free URL:**\n"
            "   - Belirli sunucu ve IP'ye giriş yapan MSISDN'lerin **ücretlendirilmemesini** sağlar.\n"
            "   - **Testi:** 5G moduna göre (**NSA için `NR LTE`**, **SA için `NR Only`**) seçim yapılır, ilgili URL'e girilip data yapılır ve Furkan Doğan / Metin Emre Yeliz ekibinden CDR'da ücretlenmediği teyit edilir.\n\n"
            "3. **Statik IP APN:**\n"
            "   - Mobil NW test ekibi static APN tanımlar, cihazda APN yerine **`statikip`** yazılır. Oracle DB'den atanan statik IP'nin alındığı, internet erişimi olduğu, trace ve CDR'ların doğru oluştuğu kontrol edilir.\n\n"
            "4. **URL APN & Kurumsal APN:**\n"
            "   - Data çıkılır (LA ise Billingnet üzerinden), OCS ekibine SA/NSA tanımlatılır, cihazdan ilgili APN seçilerek sadece izin verilen kurumsal sitelere/ağa erişildiği doğrulanır.\n\n"
            "5. **Kurumsal Radius & 3GBackup & Magnet:**\n"
            "   - **Kurumsal Radius:** M2M platformundaki Kurumsal APN cihazlarının Radius Authentication ve Accounting işlemleri test edilir.\n"
            "   - **3GBackup:** TTVPN bulutlarının mobil servis üzerinden yedeklenmesi test edilir."
        ),
        "images": [
            "/api/assistant/image/5g_kurumsal_sistem_bilgileri_test_dokumani_04d782/img_002.png",
            "/api/assistant/image/5g_kurumsal_sistem_bilgileri_test_dokumani_04d782/img_004.png"
        ],
        "follow_ups": [
            "Cihazlarda 5G SA/NSA seçimi ve hücre sabitleme nasıl yapılır?",
            "FWA Magnet testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 20. CİHAZ KONTROLLERİ DOKÜMANI
    # =========================================================================
    {
        "id": "cihaz_kontrolleri_kodlar",
        "doc_id": "cihaz_kontrolleri_8c1610",
        "doc_title": "Cihaz Kontrolleri",
        "system": "cihaz_kontrolleri",
        "system_aliases": ["cihaz kontrolleri", "cihaz ayarları", "4636", "9646633", "3745", "cell lock", "hücre sabitleme", "tecno"],
        "intent": "test",
        "keywords": ["cihaz kontrolleri", "4636", "9646633", "3745", "tecno", "hücre sabitleme", "cell lock", "2g", "3g", "4g", "5g", "rat", "samsung saat"],
        "title": "Cihaz Kontrolleri (Android `*#*#4636#*#*`, Tecno `*#*#9646633#*#*` Cell Lock, Samsung `*#3745#`)",
        "answer": (
            "**Cihaz Kontrolleri Dokümanı**'na göre test cihazlarında şebeke teknolojisi seçimi, hücre sabitleme ve saat ortam kodları şunlardır:\n\n"
            "1. **Android Şebeke (RAT) Seçimi (`*#*#4636#*#*`):**\n"
            "   - Telefon arama ekranında **`*#*#4636#*#*`** tuşlanır -> **Telefon Bilgileri** menüsünden **Tercih Edilen Şebeke Türü** seçilir (`GSM only` = 2G, `WCDMA only` = 3G, `LTE only` = 4.5G, `NR only` = 5G SA, `NR/LTE` = 5G NSA).\n\n"
            "2. **Tecno Cihazda Hücre Sabitleme / Cell Lock (`*#*#9646633#*#*`):**\n"
            "   - Tecno telefonda **`*#*#9646633#*#*`** tuşlanarak **EngineerMode** açılır; **Network Selecting / Channel Lock** menüsünden hedef hücreye (ARFCN / PCI) sabitleme yapılır.\n\n"
            "3. **Samsung Watch Test Ortamı Seçimi (`*#3745#`):**\n"
            "   - Samsung akıllı saatte **`*#3745#`** tuşlanarak `Lookup Server Type` menüsünden test ortamı (`STAGING` / `PRE-PROD` / `PROD`) seçilir."
        ),
        "images": [
            "/api/assistant/image/cihaz_kontrolleri_8c1610/img_002.jpeg",
            "/api/assistant/image/cihaz_kontrolleri_8c1610/img_003.png"
        ],
        "follow_ups": [
            "CMAS 2G/3G/4G/5G testi nasıl yapılır?",
            "One Number fiziksel saat testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 21. eSIM ICCID YENİ TALEP SÜRECİ DOKÜMANI
    # =========================================================================
    {
        "id": "esim_iccid_talep_sureci",
        "doc_id": "esim_iccid_yeni_talep_sureci_dokumani_9d45d9",
        "doc_title": "eSIM ICCID Yeni Talep Süreci Dokümanı",
        "system": "esim_iccid",
        "system_aliases": ["esim iccid", "iccid talep", "protahub", "testportal", "malzeme kodu"],
        "intent": "test",
        "keywords": ["esim iccid", "iccid talep", "yeni talep", "testportal", "protahub", "malzeme kodu", "hat temizleme"],
        "title": "eSIM ICCID Yeni Talep Süreci (TestPortal / Protahub)",
        "answer": (
            "**eSIM ICCID Yeni Talep Süreci Dokümanı**'na göre yeni eSIM ICCID temin etme ve hat temizleme süreci şöyle işler:\n\n"
            "1. **TestPortal (Protahub) Üzerinden Talep Açma:**\n"
            "   - TestPortal / Protahub ekranına giriş yapılır.\n"
            "   - Test ortamı (Fonksiyonel / Regresyon) ve uygun **eSIM Malzeme Kodu** seçilerek ICCID talebi oluşturulur.\n"
            "2. **İzmir PRM Stok Tanımı ve Hat Temizleme:**\n"
            "   - Temin edilen ICCID'lerin stoğa eklenmesi veya pasifse aktife çekilmesi için İzmir PRM ekibine (`IZMIR_PRM_MOBIL_TEST@turktelekom.com.tr`) bilgi verilir.\n"
            "   - Kullanılacak ICCID veya MSISDN üzerinde eski bir eşleşme varsa ES GUI ve MDM üzerinden eski cihaz/hat kayıtları silinerek temizlenir."
        ),
        "images": [
            "/api/assistant/image/esim_iccid_yeni_talep_sureci_dokumani_9d45d9/img_001.png"
        ],
        "follow_ups": [
            "Apple Magnolia e-SIM transfer testi nasıl yapılır?",
            "One Number testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 22. OPERA İNTERNET TERCİHLERİNİN KONTROLÜ
    # =========================================================================
    {
        "id": "opera_internet_tercihleri_sql",
        "doc_id": "opera_internet_tercihlerinin_kontrolu_442777",
        "doc_title": "OPERA_İnternet Tercihlerinin Kontrolü",
        "system": "opera",
        "system_aliases": ["opera", "opera internet", "internet tercihleri", "handset_parameter"],
        "intent": "db",
        "keywords": ["opera internet", "internet tercihleri", "handset_parameter", "parameter_value", "opera db", "sql"],
        "title": "Opera İnternet Tercihlerinin DB (SQL) Üzerinden Kontrolü",
        "answer": (
            "**OPERA İnternet Tercihlerinin Kontrolü Dokümanı**'na göre bir hattın Opera'daki internet ve cihaz parametre tercihlerini veritabanından kontrol etmek için aşağıdaki SQL sorgusu kullanılır:\n\n"
            "```sql\n"
            "SELECT a.msisdn, a.parameter_name, a.parameter_value, a.create_date, a.status\n"
            "FROM handset_parameter a\n"
            "WHERE a.msisdn = '5XXXXXXXXX';\n"
            "```\n"
            "*(Numara başında `0` veya `90` olmadan 10 haneli olarak yazılır.)*"
        ),
        "images": [],
        "follow_ups": [
            "MDM testi ve cihaz kontrolü nasıl yapılır?",
            "5G Kurumsal Sistem Bilgileri testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 23. HP ALM KULLANIMI: CASE YAZIMI, TEST LAB KOŞUMU, DEFECT AÇMA, STEPLERİ ÇEKME, GEREKSİNİM & TEST CALL
    # =========================================================================
    {
        "id": "alm_test_case_yazimi",
        "doc_id": "hp_alm_kulllanim_hk_8131cc",
        "doc_title": "HP ALM Kullanım hk. & Test Case Yazım",
        "system": "alm",
        "system_aliases": ["alm", "hp alm", "quality center"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["case", "case nasıl yazılır", "case yazımı", "test case", "test plan", "new test", "design steps", "new step", "klasör", "yazılır", "oluşturulur"],
        "title": "ALM'de Test Case Nasıl Yazılır? (Test Plan, Klasör Açma, New Test ve Design Steps)",
        "answer": (
            "**HP ALM Kullanım Dokümanı**'na göre ALM üzerinde sıfırdan Test Case yazmak için şu adımlar izlenir:\n\n"
            "### 1. ALM'ye Giriş ve Test Plan Klasörüne Gitme\n"
            "1. VPN açıkken **`http://alm:8080/qcbin/start_a.jsp`** adresinden TT sicil numaranız ve şifrenizle giriş yapılır.\n"
            "2. Sol menüden **`Testing -> Test Plan`** sekmesine tıklanır.\n"
            "3. Sağdaki klasör ağacından **`01 - MOBIL -> Ürün ve Servis (Product and Service)`** altına girilir ve üzerinde çalışılan uygulamanın klasörü (örn. `eSIM`, `Entitlement Server`, `MDM`, `Opera` vb.) seçilir.\n\n"
            "### 2. Yeni Klasör Oluşturma (`New Test Folder`)\n"
            "- Sol üst köşedeki **Klasör (`New Test Folder`)** ikonuna tıklanarak proje/talep klasörü açılır.\n"
            "- **Önemli Kurallar:**\n"
            "  - Klasör adı **Türkçe karakter içermemelidir** (Örn: `Ornek Case Yazimi`).\n"
            "  - Koşum sırasında ekranlar arasında vakit kaybetmemek için klasör altında **Bireysel** ve **Kurumsal** müşteri kırılımları ayrı oluşturulmalıdır.\n\n"
            "### 3. Yeni Test Case Oluşturma (`New Test`)\n"
            "1. Klasör seçiliyken sol üstteki klasör ikonunun yanındaki **`New Test`** ikonuna tıklanır.\n"
            "2. Açılan pencerede zorunlu alanlar doldurulur:\n"
            "   - **`Test Name` (Başlık):** `<Proje>_<Uygulama>_<Yapılacak_İşlem>_<Müşteri_Segmenti>` formatında açık ve anlaşılır yazılır (Örn: **`eSIM_Opera_hat_aktivasyonu_bireysel_postpaid`**).\n"
            "   - **`Node Type`:** İşlemin yapıldığı uygulama seçilir (Örn: `Telaura`, `Entitlement Server`).\n"
            "   - **`Test Type`:** `00 - Functional Testing` / `MANUAL` seçilir ve sağ alttaki **OK** butonuna basılır.\n\n"
            "### 4. Test Adımlarını Yazma (`Design Steps -> New Step`)\n"
            "1. Oluşturulan test case seçiliyken **`Design Steps`** sekmesine geçilir ve sol üstteki **`New Step`** ikonuna tıklanır.\n"
            "2. Açılan **Design Step Details** ekranında iki alan doldurulup **OK** denir:\n"
            "   - **`Description` (Açıklama):** İşlemin nasıl yapılacağına dair net adım (Örn: *\"Bireysel postpaid hat aktivasyonu Opera kanalı üzerinden yapılır.\"*)\n"
            "   - **`Expected Result` (Beklenen Sonuç):** İşlem sonunda başarılı görülmesi gereken çıktı (Örn: *\"eSIM hat aktivasyonunun başarılı şekilde yapıldığı, hattın tüm sistemlerde aktif edildiği ve postpaid sisteme yansıdığı görülür.\"*)\n"
            "3. **Dikkat Edilecekler:**\n"
            "   - **Tek stepli case yazmamaya** özen gösterilmeli; case'i sizden sonra koşacak kişinin ek bilgiye ihtiyaç duymadan anlayabileceği şekilde adım adım (`Step 1`, `Step 2`...) yazılmalıdır.\n"
            "   - Adım sırasını değiştirmek için üstteki **çift yönlü ok** butonları, adımı silmek için **kırmızı çarpı (`X`)** butonu kullanılır."
        ),
        "images": [
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_003.png",
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_010.png",
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_015.png"
        ],
        "follow_ups": [
            "ALM'de yazılan caseler Test Lab'a nasıl taşınır ve koşulur?",
            "ALM'de Defect (Hata Kaydı) nasıl açılır ve case'e nasıl bağlanır?",
            "Test Case yazım kuralları (Pozitif / Negatif örnek) nelerdir?"
        ]
    },
    {
        "id": "alm_test_lab_tasima_ve_kosum",
        "doc_id": "hp_alm_kulllanim_hk_8131cc",
        "doc_title": "HP ALM Kullanım hk.",
        "system": "alm",
        "system_aliases": ["alm", "hp alm", "quality center"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["test lab", "taşınması", "taşıma", "koşum", "test run", "begin run", "test set", "select tests", "passed", "failed", "blocked", "not completed", "attachment", "kanıt"],
        "title": "ALM'de Caselerin Test Lab'a Taşınması, Test Koşumu (Run) ve Statüler",
        "answer": (
            "**HP ALM Kullanım Dokümanı**'na göre `Test Plan` kütüphanesinde yazılan caselerin **`Test Lab`**'a taşınması ve koşulması şu adımlarla yapılır:\n\n"
            "### 1. Test Lab'da Klasör ve Test Set Oluşturma (`New Test Set`)\n"
            "1. Sol menüden **`Testing -> Test Lab`** sekmesine tıklanır.\n"
            "2. İlgili kategori altına gidilir (Örn: `02 - TALEPLER -> ongoing` altında `I_<TalepID>_<TalepAdı>`; buradaki **`I`** İzmir ekibini temsil eder).\n"
            "3. Sol üstteki **`New Test Set`** ikonuna tıklanır, sete başlık verilir ve **`Owner`** kısmı **`SnP` (Service and Product)** seçilerek kaydedilir.\n\n"
            "### 2. Test Plan'dan Caseleri Çekme (`Select Tests`)\n"
            "1. Oluşturulan Test Set içerisindeyken üstteki **`Select Tests`** butonuna tıklanır.\n"
            "2. Sağ tarafta açılan `Test Plan` ağacından caselerin yazıldığı klasöre (`01 - MOBIL -> Servis ve Ürün -> ...`) gidilir.\n"
            "3. Caseler seçilip (çoklu seçim için ilk case'e tıklayıp `Shift` tuşuyla son case'e tıklanır) üstteki **Yeşil Ok (`Add Tests to Lab`)** butonuna basılarak sete aktarılır.\n\n"
            "### 3. Test Case Koşumu (`Run -> Begin Run`) ve Kanıt Ekleme (`Attachment`)\n"
            "1. **`Run -> Begin Run`** butonuna tıklanarak koşum başlatılır.\n"
            "2. **Kanıt Ekleme (Zorunlu):** Hem başarılı (`Passed`) hem de hatalı (`Failed`) adımlarda ekran görüntüleri ve loglar **ataç (`Attachment`)** ikonuna tıklanarak (`File`, `Clipboard` veya ortadaki `Kamera` ikonu ile) ilgili step'in içine eklenmelidir.\n\n"
            "### 4. Koşum Statülerinin Anlamları\n"
            "- **`Passed`:** Tüm adımlar başarılıysa yeşil `Pass` (veya ok yanından `Pass All`) seçilip **`End Run`** ile sonlandırılır.\n"
            "- **`Failed`:** Herhangi bir adımda hata alındıysa kırmızı `Fail` butonuna basılır (ekran görüntüsü ve log eklenip defect açılır).\n"
            "- **`Blocked`:** Fail olan bir case yüzünden ona bağlı diğer caseler koşulamıyorsa statüleri `Blocked` yapılır.\n"
            "- **`Not Completed`:** Koşumu tamamlanmadan çıkılan caseler.\n"
            "- **`N/A (Not Acceptable)`:** Kapsam dışı kalan caseler.\n"
            "- **`No Run`:** Henüz üzerinde işlem yapılmamış caseler."
        ),
        "images": [
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_022.png",
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_025.png",
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_030.png"
        ],
        "follow_ups": [
            "ALM'de Defect nasıl açılır ve Fail olan case'e nasıl bağlanır?",
            "ALM'de Test Case nasıl yazılır?"
        ]
    },
    {
        "id": "alm_defect_acma_ve_baglama",
        "doc_id": "hp_alm_kulllanim_hk_8131cc",
        "doc_title": "HP ALM Kullanım hk.",
        "system": "alm",
        "system_aliases": ["alm", "hp alm", "defect"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["defect", "defect açma", "hata kaydı", "new defect", "support ticket", "test defect", "reopen", "linked", "defect bağlama", "severity"],
        "title": "ALM'de Defect (Hata Kaydı) Açma ve Fail Olan Case'e Defect Bağlama",
        "answer": (
            "**HP ALM Kullanım Dokümanı**'na göre fail olan caseler için defect açma, takip etme ve case'e bağlama adımları şunlardır:\n\n"
            "### 1. Yeni Defect Açma (`Defects -> New Defect`)\n"
            "Sol menüden **`Defects`** sekmesine gidilip **`New Defect`** butonuna tıklanır ve alanlar şöyle doldurulur:\n"
            "- **`Summary`:** Hatanın ne olduğunu net anlatan başlık.\n"
            "- **`Category` (Çok Önemli Ayrım):**\n"
            "  - **`Support Ticket`:** Sunucuların çalışmaması, yetki veya ortam kaynaklı sorunlarda seçilir ve **Test Support** ekibine atanır.\n"
            "  - **`Test Defect`:** Kod veya uygulama hatası varsa seçilir ve ilgili **Çözüm / Developer** ekibine atanır.\n"
            "- **`Defect Type`:** Hatanın türü (Örn: Ekranda buton kayması = `GUI`, yanlış yanıt dönmesi = `Code Defect`, dokümanda gereksinim eksikliği = `Analiz Defect`).\n"
            "- **`Detected on Node`:** İşlem yapılan uygulama.\n"
            "- **`Severity`:** Ortalama hatalar için `2-Medium` / `3-High`, projeyi veya çok sayıda case'i bloke ediyorsa `Very High` / `5-Urgent`.\n"
            "- **`Project` & `Project Phase`:** Çalışılan proje/talep ve aşaması (Fonksiyonel, Regresyon, Demo vb.).\n"
            "- **`Assigned To` & `Assigned to Group`:** Defectin atanacağı kişi ve müdürlüğü.\n"
            "- **`Attachments`:** Sağdaki `Attachments` sekmesinden hata ekran görüntüleri ve loglar mutlaka eklenir.\n\n"
            "### 2. Defect Takibi (`Retest`, `Closed`, `Reopen`, `Rejected`)\n"
            "- Developer hatayı düzelttiğinde (`Fixed`) tekrar test edilir: Düzeldiyse **`Closed`** yapılır; aynı veya yeni hata devam ediyorsa sağdaki `Comments` alanına yorum yazılıp **`Reopen`** statüsüne alınır.\n"
            "- Hata test uzmanının yanlış kullanımından kaynaklıysa ve çözüm ekibi `Rejected` yaptıysa **`Rejected & Closed`** statüsüne çekilir.\n\n"
            "### 3. Fail Olan Case'e Defect Bağlama (`1 Fail = 1 Defect`)\n"
            "1. **`Test Lab`**'da fail olan case'in üzerine çift tıklanır.\n"
            "2. Açılan **Test Instance Details** penceresinde sol menüden **`Linked Defects`** sekmesine tıklanır.\n"
            "3. Sol üstten ikinci ikon olan **`Link Existing Defect`** butonuna tıklanır, açılan kutuya **`Defect ID`** yazılıp **OK** denir."
        ),
        "images": [
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_036.png",
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_040.png",
            "/api/assistant/image/hp_alm_kulllanim_hk_8131cc/img_042.png"
        ],
        "follow_ups": [
            "ALM'de Test Case nasıl yazılır?",
            "ALM'de Test Lab koşumu nasıl yapılır?"
        ]
    },
    {
        "id": "alm_test_steplerini_cekme",
        "doc_id": "alm_den_test_steplerini_cekme_be6f05",
        "doc_title": "ALM den Test Steplerini Çekme",
        "system": "alm",
        "system_aliases": ["alm", "hp alm", "quality center"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["steplerini çekme", "test steplerini", "stepleri çekme", "export selected tests", "design steps çekme", "caseleri çekme", "dışa aktarma"],
        "title": "ALM'den Test Steplerini (Adımlarını) Çekme (Export Selected Tests with Design Steps)",
        "answer": (
            "**ALM'den Test Steplerini Çekme Dokümanı**'na göre OpenText ALM (CE 25.1) üzerinde bir klasördeki test caseleri adımlarıyla (Design Steps) birlikte çekmek için:\n\n"
            "1. ALM'de **`Testing -> Test Plan`** ekranına gidilir.\n"
            "2. Sol ağaçtan caselerini çekmek istediğiniz klasöre (veya seçili test caselere) **sağ tıklanır**.\n"
            "3. Açılan menünün en altındaki **`Export Selected Tests with Design Steps`** seçeneğine tıklanarak tüm caseler stepleriyle birlikte dışa aktarılır."
        ),
        "images": [
            "/api/assistant/image/alm_den_test_steplerini_cekme_be6f05/img_001.png"
        ],
        "follow_ups": [
            "ALM'de Test Case nasıl yazılır?",
            "ALM'de gereksinim ekleme ve Test Call nasıl yapılır?"
        ]
    },
    {
        "id": "alm_gereksinim_ve_test_call",
        "doc_id": "alm_gereksinim_ekleme_e82c6c",
        "doc_title": "ALM-Gereksinim Ekleme & ALM Test Call",
        "system": "alm",
        "system_aliases": ["alm", "hp alm", "gereksinim", "requirement", "test call"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["gereksinim", "gereksinim ekleme", "requirement", "req coverage", "test coverage", "test call", "call to test", "mark as template test", "template test"],
        "title": "ALM'de Gereksinim (Requirement) Ekleme ve Test Call (Mark as Template Test)",
        "answer": (
            "**ALM-Gereksinim Ekleme** ve **ALM Test Call** dokümanlarına göre gereksinim tanımlama ve şablon test çağırma adımları şunlardır:\n\n"
            "### 1. ALM'de Gereksinim (Requirement) Ekleme ve Case Bağlama\n"
            "1. OpenText ALM (25.1) ekranında sol menüden **`Requirements`** sekmesine tıklanır.\n"
            "2. Bulunulan yılın (örn. `Projects -> 2026`) altına ilgili projenin klasörü (`New Requirement Folder`) oluşturulur.\n"
            "3. Üstteki **`New Requirement`** butonuna tıklanır:\n"
            "   - **Name (Başlık):** GTD veya TTD'deki ilgili **UC (Use Case)** başlığı girilir.\n"
            "   - **Requirement Type:** **`Functional`** seçilir.\n"
            "   - **Creation Date:** Bugünün tarihi girilir (`Reviewed` kısmı değiştirilmez).\n"
            "   - **Description:** GTD'deki açıklama yazılıp **`Submit`** denir.\n"
            "4. **Gereksinime Case Bağlama:** Eklenen gereksinimin **`Req ID`**'sine tıklanır -> Sol taraftaki **`Test Coverage`** sekmesinden **`Select Test`** tıklanır -> Sağdaki Test Plan ağacından ilgili caseler seçilip eklenir. (Kontrolü `Test Plan -> Req Coverage` sekmesinden yapılır; bir case birden fazla gereksinime bağlanabilir.)\n\n"
            "### 2. ALM'de Test Call (`Mark as Template Test`) Nasıl Yapılır?\n"
            "1. **`Testing -> Test Plan`** ekranında başka testlerin içinde ortak çağrılacak olan case seçilip **sağ tıklanır** ve **`Mark as Template Test`** seçilir.\n"
            "2. Çalıştığınız proje/talep için kullanacağınız ana test case'e gidilir ve **`Design Steps`** sekmesi açılır.\n"
            "3. Üst barda bulunan **`Call to Test`** ikonuna basılarak Template olarak işaretlenen case seçilir ve adımları mevcut testin içine çağrılır."
        ),
        "images": [
            "/api/assistant/image/alm_gereksinim_ekleme_e82c6c/img_004.png",
            "/api/assistant/image/alm_gereksinim_ekleme_e82c6c/img_005.png",
            "/api/assistant/image/alm_test_call_21bc50/img_001.png"
        ],
        "follow_ups": [
            "ALM'de Test Case nasıl yazılır?",
            "ALM'den test steplerini nasıl çekerim?"
        ]
    },

    # =========================================================================
    # 24. TEST CASE YAZIM KURALLARI
    # =========================================================================
    {
        "id": "test_case_yazim_kurallari",
        "doc_id": "test_case_yazim_4743ff",
        "doc_title": "Test Case Yazım",
        "system": "test_case",
        "system_aliases": ["test case", "test senaryosu", "senaryo yazımı", "test case yazım"],
        "intent": "test",
        "keywords": ["test case", "test case yazım", "senaryo yazımı", "ön koşul", "beklenen sonuç", "pozitif", "negatif", "avatar"],
        "title": "Test Case (Test Senaryosu) Yazım Kuralları ve Standartları",
        "answer": (
            "**Test Case Yazım Sunumu**'na göre standartlara uygun bir Test Case (Pozitif ve Negatif) yazılırken şu unsurlar eksiksiz belirtilmelidir:\n\n"
            "1. **Test Başlığı ve Description (Açıklama):** Başlık net ve kısa olmalı; açıklama kısmında testin amacı (örn. *\"Uç cihaz yardımı ile SMS kanalı kullanılarak müşterinin Avatar'ını başarılı bir şekilde değiştirdiği gözlemlenmektedir\"*) yazılmalıdır.\n"
            "2. **Prerequest (Ön Koşullar):** İlgili sistemlerin (örn. SMS kanalı, OTA, Aveamerkez) ayakta olması, abone/tarife tipi (örn. Woops abonesi), SIM kart tipi (USIM / USIM olmayan) ve cihaz desteği madde madde belirtilmelidir.\n"
            "3. **Test Steps, Expected Result ve System:**\n"
            "   - Her adımda **ne yapılacağı** (hangi URL/ekrana girileceği, hangi numaraya ne mesaj atılacağı),\n"
            "   - **Beklenen Sonuç (`Expected Result`)** kısmında hangi kontrollerden geçeceği ve aboneye dönecek **tam SMS/uyarı metni**,\n"
            "   - **System** kısmında adımın hangi sistemde (`ACME`, `OTA`, `CİHAZ`, `MTS`, `SYS`) gerçekleştiği açıkça yazılmalıdır."
        ),
        "images": [
            "/api/assistant/image/test_case_yazim_4743ff/slide_08_img_001.png",
            "/api/assistant/image/test_case_yazim_4743ff/slide_09_img_002.png"
        ],
        "follow_ups": [
            "HP ALM'de Test Plan ve Test Lab nasıl kullanılır?",
            "ALM'den test steplerini nasıl çekerim?"
        ]
    },

    # =========================================================================
    # 25. MİKRO-KONU KARTLARI (TEKİL İŞLEMLER & NOKTA ATIŞI CEVAPLAR)
    # =========================================================================
    {
        "id": "es_log_kodlari_anlamlari",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "entitlement", "entitlement server"],
        "intent": "log",
        "is_micro": True,
        "keywords": ["6000", "6100", "6101", "6102", "6103", "6104", "6105", "6106", "kodların anlamları", "log kodları", "status_enabled", "status_disabled", "status_bizacct", "status_ppacct"],
        "title": "ES Loglarındaki Durum ve Hata Kodlarının Anlamları (6000 - 6106)",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre `server.log` içerisinde dönen durum kodlarının anlamları şunlardır:\n\n"
            "- **`6000`** : Websheet ekranının cihaza başarılı bir şekilde ulaştığını gösterir.\n"
            "- **`6100` (`STATUS_ENABLED_ENTITLEMENT`)** : Yetki abone için etkinleştirildi (**VoLTE = true**, **VoWiFi = true**).\n"
            "- **`6101` (`STATUS_DISABLED_ENTITLEMENT`)** : Yetkilendirme abone için devre dışı bırakıldı (**VoLTE = false**, **VoWiFi = false**).\n"
            "- **`6102` (`STATUS_INVALID_ENTITLEMENT`)** : Yetki tanınmıyor, abone için geçersiz.\n"
            "- **`6103` (`STATUS_PROVISIONING_ENTITLEMENT`)** : Yetkilendirmenin sağlanması devam ediyor (**VoLTE = inprogress**).\n"
            "- **`6104` (`STATUS_BIZACCT_ENTITLEMENT`)** : Ticari (Kurumsal) hesaplar için yetkilendirme desteklenmez (Kurumsal hatta Tek Numara yetkisi / Excel listesi tanımlanmamışsa bu kod döner).\n"
            "- **`6105` (`STATUS_PPACCT_ENTITLEMENT`)** : Ön ödemeli (Prepaid / Faturasız) hesaplar için yetkilendirme desteklenmez.\n"
            "- **`6106` (`STATUS_INCOMPATIBLE_ENTITLEMENT`)** : Ağ, geçici bir hata nedeniyle işlemi gerçekleştiremedi."
        ),
        "images": [],
        "follow_ups": [
            "ES'de nasıl log çekilir?",
            "ES'de sanal / fiziksel yönlendirme (tmp.diy.aka) nasıl yapılır?"
        ]
    },
    {
        "id": "es_sanal_fiziksel_yonlendirme",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "entitlement", "entitlement server"],
        "intent": "deploy",
        "is_micro": True,
        "keywords": ["tmp.diy.aka", "sanal ortama", "fiziksel ortama", "sanala yönlendirme", "fiziksele yönlendirme", "sanal fiziksel"],
        "title": "ES'i Sanal veya Fiziksel Ortama Yönlendirme (tmp.diy.aka)",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre Entitlement Server'ı sanal veya fiziksel ortama yönlendirmek için:\n\n"
            "1. **ES GUI**'ye (`http://10.132.1.11:8080/ui/#/dashboard` - `superadmin` / `superadmin`) giriş yapılır.\n"
            "2. **Settings -> System Settings** menüsüne gidilir ve arama kutusuna **`tmp`** yazılır.\n"
            "3. **`tmp.diy.aka`** parametresi:\n"
            "   - **Sanal test** yapılacaksa -> **`true`** yapılır.\n"
            "   - **Fiziksel cihazla test** yapılacaksa -> **`false`** yapılır ve **Actions -> Save** tıklanır."
        ),
        "images": [
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_015.png"
        ],
        "follow_ups": [
            "ES'de Camel dosyası nasıl deploy edilir?",
            "One Number sanal token nasıl oluşturulur?"
        ]
    },
    {
        "id": "es_camel_dosyasi_deploy",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "entitlement", "entitlement server"],
        "intent": "deploy",
        "is_micro": True,
        "keywords": ["camel", "camel dosyası", "camel deploy", "ios.entitlement.camel.file.location"],
        "title": "ES'de Camel Dosyası Deploy Etme",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre ES üzerinde Camel XML dosyası deploy etmek için:\n\n"
            "1. ES GUI'ye (`http://10.132.1.11:8080/ui/#/dashboard` - `superadmin` / `superadmin`) giriş yapılır.\n"
            "2. **Settings -> System Settings** menüsünden arama kısmına **`CAMEL`** yazılır (`ios.entitlement.camel.file.location`).\n"
            "3. Yeni dosyada hata olması veya geri alınmak istenmesi ihtimaline karşı önce mevcut deploy edilmiş olan Camel dosyası **bilgisayara indirilir (yedeklenir) ve silinir**.\n"
            "4. Yeni deploy edilecek Camel XML dosyası seçilerek **Save** butonuna basılır."
        ),
        "images": [
            "/api/assistant/image/es_test_destek_dokumani_4f6cae/img_014.png"
        ],
        "follow_ups": [
            "ES'de nasıl log çekilir?",
            "ES'de sanal / fiziksel yönlendirme nasıl yapılır?"
        ]
    },
    {
        "id": "cihaz_uzerinden_volte_vowifi_aktivasyonu",
        "doc_id": "es_test_destek_dokumani_4f6cae",
        "doc_title": "ES Test Destek Dokümanı",
        "system": "es",
        "system_aliases": ["es", "volte", "vowifi", "wi-fi ile arama"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["volte aktivasyonu", "vowifi aktivasyonu", "cihaz üzerinden volte", "cihaz üzerinden vowifi", "wi-fi ile arama"],
        "title": "Cihaz Üzerinden VoLTE ve VoWiFi Aktivasyonu Testi",
        "answer": (
            "**ES Test Destek Dokümanı**'na göre fiziksel iPhone cihaz üzerinden VoLTE ve VoWiFi aktivasyonu şöyle test edilir:\n\n"
            "### 1. Cihaz Üzerinden VoLTE Aktivasyonu\n"
            "1. VoLTE servisi kapalı olan hat telefona takılır.\n"
            "2. **Ayarlar -> Hücresel -> Seçenekler -> Ses ve Veri** menüsüne gidilir ve VoLTE açılır.\n"
            "3. ES loglarında (`server.log`) durum önce **`6103` (`inprogress`)**, ardından VoLTE'nin aktif olmasıyla **`6100` (`true`)** statüsüne geçer.\n\n"
            "### 2. Cihaz Üzerinden VoWiFi Aktivasyonu\n"
            "1. VoWiFi servisi kapalı hat telefona takılır.\n"
            "2. **Ayarlar -> Hücresel -> Wi-Fi ile Arama** ekranına gidilir.\n"
            "3. **\"Bu iPhone'da Wi-Fi ile Arama\"** anahtarı açılır ve ekrana gelen **Websheet** (`6000` kodu) üzerindeki doküman onaylanır (`6100` -> `vowifi true`)."
        ),
        "images": [],
        "follow_ups": [
            "ES loglarındaki 6000, 6100, 6101 kodları ne anlama gelir?",
            "ES'de nasıl log çekilir?"
        ]
    },
    {
        "id": "cmas_rabbitmq_kuyruk_temizleme",
        "doc_id": "cmas_test_dokumani_c29846",
        "doc_title": "CMAS Test Dokümanı",
        "system": "cmas",
        "system_aliases": ["cmas", "rabbitmq", "cbc"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["kuyruk temizleme", "purge_queue", "list_queues", "rabbitmq", "rabbitmqctl", "15672"],
        "title": "CMAS RabbitMQ Kuyruk Listeleme ve Temizleme (purge_queue)",
        "answer": (
            "**CMAS Test Dokümanı**'na göre CMAS sunucusunda (`10.248.99.42` veya `10.248.99.31` - `cmasuser` / `cmas123`) RabbitMQ mesaj kuyruğunu kontrol etmek ve temizlemek için:\n\n"
            "### 1. SSH Komut Satırı (`rabbitmqctl`) ile Kuyruk Temizleme\n"
            "```bash\n"
            "# Kuyruktaki bekleyen mesaj sayılarını listeleme:\n"
            "sudo rabbitmqctl list_queues\n\n"
            "# 4G kuyruğundaki mesajları temizleme (Purge):\n"
            "sudo rabbitmqctl purge_queue 4G\n"
            "```\n\n"
            "### 2. RabbitMQ Web Arayüzü (GUI) Üzerinden\n"
            "- **URL:** `http://10.248.99.42:15672/#/queues/%2F/4G_module`\n"
            "- **User / Password:** `rabbituser` / `CmasUser123`\n"
            "- Arayüzden ilgili kuyruğa tıklanıp **Purge Messages** butonuyla da kuyruk temizlenebilir."
        ),
        "images": [
            "/api/assistant/image/cmas_test_dokumani_c29846/img_010.png"
        ],
        "follow_ups": [
            "CMAS servisleri (pcs status) nasıl açılır ve kapatılır?",
            "CMAS DB üzerinden 2G/3G/4G/5G mesaj gönderimi nasıl yapılır?"
        ]
    },
    {
        "id": "cmas_pcs_servis_yonetimi",
        "doc_id": "cmas_test_dokumani_c29846",
        "doc_title": "CMAS Test Dokümanı",
        "system": "cmas",
        "system_aliases": ["cmas", "pcs"],
        "intent": "deploy",
        "is_micro": True,
        "keywords": ["pcs status", "pcs resource", "scheduler_service", "mme_mod", "geo_4g", "servisleri ayağa kaldırmak", "servisleri kapatmak"],
        "title": "CMAS Cluster Servislerini Kontrol Etme, Başlatma ve Durdurma (pcs status)",
        "answer": (
            "**CMAS Test Dokümanı**'na göre `10.248.99.31` veya `10.248.99.42` (`cmasuser` / `cmas123`) sunucularında cluster servislerini yönetmek için şu komutlar kullanılır:\n\n"
            "```bash\n"
            "# 1. Servislerin hangi makinede ayakta olduğunu kontrol etme:\n"
            "sudo pcs status\n\n"
            "# 2. Servisleri ayağa kaldırmak (Enable) için:\n"
            "sudo pcs resource enable scheduler_service\n"
            "sudo pcs resource enable MME_MOD\n"
            "sudo pcs resource enable GEO_4G\n"
            "sudo pcs resource enable responseworker_service_4G\n\n"
            "# 3. Servisleri kapatmak (Disable) için:\n"
            "sudo pcs resource disable scheduler_service\n"
            "sudo pcs resource disable MME_MOD\n"
            "sudo pcs resource disable GEO_4G\n"
            "sudo pcs resource disable responseworker_service_4G\n"
            "```"
        ),
        "images": [],
        "follow_ups": [
            "CMAS RabbitMQ kuyruk temizleme nasıl yapılır?",
            "CMAS DB üzerinden mesaj gönderimi nasıl yapılır?"
        ]
    },
    {
        "id": "acr_sadece_log_ve_cdr",
        "doc_id": "acr_test_dokumani_0f73e5",
        "doc_title": "ACR Test Dokümanı",
        "system": "acr",
        "system_aliases": ["acr", "gizli numara"],
        "intent": "log",
        "is_micro": True,
        "keywords": ["acr log", "acr cdr", "sct_cc", "sct_cdr", "acr logları", "acr log çekilir"],
        "title": "ACR Sunucu, Log ve CDR Dizinleri",
        "answer": (
            "**ACR Test Dokümanı**'na göre ACR uygulama logları ve çağrı CDR kayıtlarını çekmek için:\n\n"
            "1. **Sunucuya SSH ile Bağlanın:**\n"
            "   - **IP / Host:** `10.248.97.54` (`Zubat00mat0`)\n"
            "   - **User / Password:** `appuser` / `appuser123`\n\n"
            "2. **Log ve CDR Dizinlerine Gidin:**\n"
            "   ```bash\n"
            "   # Uygulama Logları (SCT_CC ile başlayan loglar incelenir):\n"
            "   cd /appdata/appuser/argela_sw/deploy/LOGS\n"
            "   ls -ltr SCT_CC*\n\n"
            "   # Son 1 Saatlik Güncel Call CDR Dizini:\n"
            "   cd /appdata/appuser/argela_sw/deploy/SCT_CC/cdr\n\n"
            "   # Saatlik Yedeklenen Arşiv Call CDR Dizini:\n"
            "   cd /appdata/SCT_CDR\n"
            "   ```\n"
            "3. **CLI Kontrolü:** Servisin (`ENT.ID = 207`) `UP` durumda olduğunu görmek için sunucuda `telnet 0 1700` (`admin` / `admin`) komutu kullanılır."
        ),
        "images": [
            "/api/assistant/image/acr_test_dokumani_0f73e5/img_003.png"
        ],
        "follow_ups": [
            "ACR DB bilgileri ve SQL sorguları nelerdir?",
            "SCT log ve DB bilgileri nelerdir?"
        ]
    },
    {
        "id": "acr_sadece_db_sorgusu",
        "doc_id": "acr_test_dokumani_0f73e5",
        "doc_title": "ACR Test Dokümanı",
        "system": "acr",
        "system_aliases": ["acr", "gizli numara"],
        "intent": "db",
        "is_micro": True,
        "keywords": ["acr db", "acr veritabanı", "acr sql", "acr_pcfs_db", "subscriber_service_status", "acr_status"],
        "title": "ACR Veritabanı (MySQL) Erişim Bilgileri ve SQL Sorguları",
        "answer": (
            "**ACR Test Dokümanı**'na göre ACR servisinin veritabanı bilgileri ve kontrol sorguları şunlardır:\n\n"
            "- **MySQL IP / Port:** `10.248.98.51:3306`\n"
            "- **Schema:** `acr_pcfs_db`\n"
            "- **User / Password:** `pcfs` / `New_2022`\n\n"
            "```sql\n"
            "-- Numaranın ACR servis durumunu sorgulama (ACR_STATUS = '1' ve acr_enable = '1' ise aktiftir):\n"
            "SELECT * FROM SUBSCRIBER_SERVICE_STATUS sss WHERE MSISDN = '905538173148';\n\n"
            "-- Abone tablosundan kontrol:\n"
            "SELECT * FROM subscriber WHERE msisdn = '905538173148';\n\n"
            "-- ACR servisi açık olan tüm hatları listeleme:\n"
            "SELECT * FROM SUBSCRIBER_SERVICE_STATUS sss WHERE ACR_STATUS = '1';\n"
            "```"
        ),
        "images": [
            "/api/assistant/image/acr_test_dokumani_0f73e5/img_002.png"
        ],
        "follow_ups": [
            "ACR log ve CDR dizinleri nerededir?",
            "PCFS DB sorgusu nedir?"
        ]
    },
    {
        "id": "map_gw_sadece_log",
        "doc_id": "map_gw_test_dokumani_0a9a43",
        "doc_title": "MAP-GW Test Dokümanı",
        "system": "map_gw",
        "system_aliases": ["map-gw", "map gw", "mapgw", "map gateway"],
        "intent": "log",
        "is_micro": True,
        "keywords": ["map-gw log", "map gw log", "mapgw log", "mapgwservlet.log", "servlet log"],
        "title": "MAP-GW Log Çekme (mapgwservlet.log)",
        "answer": (
            "**MAP-GW Test Dokümanı**'na göre MAP-GW sunucusundan log çekmek için:\n\n"
            "1. **`10.248.70.103`** sunucusuna SSH ile bağlanılır (**User:** `appuser` / **Pass:** `Appuser123`).\n"
            "2. Servlet log dizinine gidilip `mapgwservlet.log` dosyası `tail` ile takip edilir:\n"
            "   ```bash\n"
            "   cd /appdata/logs/servlet\n"
            "   tail -f mapgwservlet.log\n"
            "   ```\n"
            "   *(Belirli bir numarayı filtrelemek için: `grep \"905538173148\" mapgwservlet.log`)*"
        ),
        "images": [],
        "follow_ups": [
            "MAP-GW üzerinden curl sorgusu nasıl atılır?",
            "Konumlandırma fdspm.log nasıl çekilir?"
        ]
    },
    {
        "id": "map_gw_sadece_curl",
        "doc_id": "map_gw_test_dokumani_0a9a43",
        "doc_title": "MAP-GW Test Dokümanı",
        "system": "map_gw",
        "system_aliases": ["map-gw", "map gw", "mapgw", "map gateway"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["map-gw curl", "map gw curl", "curl sorgusu", "sendati4lte", "servletler"],
        "title": "MAP-GW Üzerinden Curl Sorgusu Çalıştırma",
        "answer": (
            "**MAP-GW Test Dokümanı**'na göre `10.248.70.103` (`appuser` / `Appuser123`) sunucusuna bağlandıktan sonra herhangi bir dizinde aşağıdaki `curl` komutu çalıştırılır (sadece `operation` ve `msisdn` alanı güncellenir):\n\n"
            "```bash\n"
            "curl -vvv --location 'http://10.248.70.103:8080/servlet/servletler' \\\n"
            "  --header 'Content-Type: application/xml' \\\n"
            "  --data '<request operation=\"SendATI4LTE\" ref=\"test\"><msisdn>905538173148</msisdn></request>'\n"
            "```"
        ),
        "images": [
            "/api/assistant/image/map_gw_test_dokumani_0a9a43/img_010.png"
        ],
        "follow_ups": [
            "MAP-GW loglarına (mapgwservlet.log) nasıl bakılır?",
            "Konumlandırma wget komutu nasıl çalıştırılır?"
        ]
    },

    # =========================================================================
    # 26. GENEL TEKNİK & TAMAMLAYICI BİLGİ BANKASI (LINUX, WIRESHARK, SQL, TELEKOM)
    # =========================================================================
    {
        "id": "genel_linux_log_komutlari",
        "doc_id": "genel_teknik_rehber",
        "doc_title": "Genel Teknik Bilgi Bankası (Linux & SSH)",
        "system": "linux",
        "system_aliases": ["linux", "ssh", "putty", "mobaxterm", "grep", "zgrep", "tail", "vi", "vim"],
        "intent": "log",
        "is_micro": True,
        "keywords": ["grep", "zgrep", "tail", "son oluşan log", "ls -ltr", "gz", "sıkıştırılmış log", "vi", "vim", ":wq", "dosya kaydetme", "linux log"],
        "title": "Linux / SSH Üzerinde Log Filtreleme (grep, zgrep, tail) ve vi ile Dosya Düzenleme",
        "answer": (
            "Test sunucularında (ES, OIM, MOIM, SMSC, ACR, MAP-GW vb.) SSH üzerinden log incelerken ve dosya düzenlerken en çok kullanılan pratik Linux komutları şunlardır:\n\n"
            "### 1. Canlı ve Geçmiş Log Takibi (`tail` & `ls -ltr`)\n"
            "```bash\n"
            "# Dizindeki en son güncellenen log dosyasını en altta görmek için:\n"
            "ls -ltr\n\n"
            "# Logu canlı takip etmek (durdurmak için Ctrl + C):\n"
            "tail -f server.log\n\n"
            "# Son 500 satırı görmek:\n"
            "tail -n 500 server.log\n"
            "```\n\n"
            "### 2. Numara veya Kelimeye Göre Log Filtreleme (`grep` & `zgrep`)\n"
            "```bash\n"
            "# Anlık log içinde sadece belirli bir MSISDN'i canlı yakalamak:\n"
            "tail -f server.log | grep \"5012634456\"\n\n"
            "# Eşleşen satırın 10 satır öncesini (-B 10) ve 20 satır sonrasını (-A 20) görmek (XML/JSON paketleri için):\n"
            "grep -B 10 -A 20 \"5012634456\" server.log\n\n"
            "# Geçmiş güne ait sıkıştırılmış (.gz) log dosyalarında arama yapmak:\n"
            "zgrep \"5012634456\" server.log.2026-*.gz\n"
            "```\n\n"
            "### 3. `vi` Editörü ile `.properties` veya `.xml` Dosyası Düzenleme\n"
            "1. Dosyayı açmak için: `vi dosya_adi.properties`\n"
            "2. Yazı yazma (Insert) moduna geçmek için klavyeden **`i`** tuşuna basılır.\n"
            "3. Değişiklik yapıldıktan sonra **`ESC`** tuşuna basılır.\n"
            "4. **Kaydedip çıkmak için:** `:wq!` yazılıp `Enter`'a basılır.\n"
            "5. **Kaydetmeden çıkmak için:** `:q!` yazılıp `Enter`'a basılır."
        ),
        "images": [],
        "follow_ups": [
            "Wireshark'ta pcap trace dosyası nasıl filtrelenir?",
            "ES'de nasıl log çekilir?",
            "SMSC'de tcpdump ile trace nasıl alınır?"
        ]
    },
    {
        "id": "genel_wireshark_tcpdump_filtreleri",
        "doc_id": "genel_teknik_rehber",
        "doc_title": "Genel Teknik Bilgi Bankası (Wireshark & Trace)",
        "system": "wireshark",
        "system_aliases": ["wireshark", "pcap", "tcpdump", "trace", "sccp", "diameter", "sip", "s1ap"],
        "intent": "log",
        "is_micro": True,
        "keywords": ["wireshark", "pcap", "sccp", "gsm_map", "diameter", "sip", "smpp", "s1ap", "filtre", "trace inceleme"],
        "title": "Wireshark PCAP Trace İnceleme ve Telekom Protokol Filtreleri",
        "answer": (
            "Sunuculardan `tcpdump` ile alınan `.pcap` trace dosyalarını **Wireshark** üzerinde incelerken üstteki filtre çubuğuna yazabileceğiniz temel telekom filtreleri şunlardır:\n\n"
            "- **SMSC / MAP / HLR Sinyalleşmesi İçin:**\n"
            "  - `sccp` veya `gsm_map` veya `gsm_sms`\n"
            "  - Belirli bir MSISDN veya IMSI geçen MAP paketlerini bulmak için: `gsm_map contains \"5012634456\"` veya `frame contains \"5012634456\"`\n"
            "- **SMPP (A2P / P2P SMS) Paketleri İçin:**\n"
            "  - `smpp`\n"
            "  - Sadece gönderim isteklerini görmek için: `smpp.command_id == 0x00000004` (`submit_sm`)\n"
            "- **VoLTE / IMS Çağrı Sinyalleşmesi İçin:**\n"
            "  - `sip` veya `diameter`\n"
            "- **CMAS (4G MME / Hücre Yayını) İçin:**\n"
            "  - `s1ap` veya `sbc-ap` (`Write-Replace Warning Request / Response`)\n"
            "- **HTTP / XML / SOAP Servis İstekleri İçin:**\n"
            "  - `http` veya `xml contains \"5012634456\"`"
        ),
        "images": [],
        "follow_ups": [
            "SMSC'de tcpdump ile trace nasıl alınır?",
            "Konumlandırma testinde tcpdump nasıl başlatılır?",
            "CMAS trace kontrolü nasıl yapılır?"
        ]
    },
    {
        "id": "genel_5g_sa_nsa_volte_kavramlari",
        "doc_id": "genel_teknik_rehber",
        "doc_title": "Genel Teknik Bilgi Bankası (Telekom Kavramları)",
        "system": "telekom_genel",
        "system_aliases": ["nsa", "sa", "5g sa", "5g nsa", "ims", "epap", "cudb", "hlr", "hss"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["sa nsa farkı", "nsa nedir", "sa nedir", "nr only", "nr lte", "cudb nedir", "ims nedir", "hlr nedir", "hss nedir"],
        "title": "5G SA / NSA Farkı ve Temel Şebeke Düğümleri (CUDB, HLR/HSS, IMS, GGSN)",
        "answer": (
            "Test dokümanlarında sıkça geçen şebeke modları ve düğümlerinin görevleri şunlardır:\n\n"
            "### 1. 5G NSA (Non-Standalone) vs 5G SA (Standalone)\n"
            "- **5G NSA (`NR/LTE`):** Kontrol sinyalleşmesi 4.5G (LTE / EPC) şebekesi üzerinden yapılırken yüksek hızlı veri aktarımı için 5G (NR) baz istasyonu kullanılır. Cihaz ayarlarında (`*#*#4636#*#*`) **`NR/LTE`** seçilir.\n"
            "- **5G SA (`NR Only`):** Hem kontrol sinyalleşmesi hem veri trafiği tamamen 5G Core (5GC / AMF / SMF / UPF) üzerinden çalışır. Cihaz ayarlarında **`NR Only`** seçilir.\n\n"
            "### 2. Temel Şebeke Bileşenleri\n"
            "- **CUDB (Centralized User Database):** Abonenin HLR/HSS/IMS profil verilerinin (LTE, VoLTE, `ISON` One Number durumu vb.) merkezi olarak tutulduğu veritabanıdır.\n"
            "- **HLR / HSS:** 2G/3G (HLR) ve 4.5G (HSS) şebekesinde abonenin IMSI-MSISDN eşleşmesini, yetkilerini ve o an hangi MSC/MME'de kayıtlı olduğunu tutan düğümdür.\n"
            "- **IMS (IP Multimedia Subsystem):** 4.5G/5G ve Wi-Fi üzerinden ses/görüntü aramalarını (**VoLTE, ViLTE, VoWiFi**) yöneten sistemdir."
        ),
        "images": [],
        "follow_ups": [
            "5G Kurumsal Sistem Bilgileri testi nasıl yapılır?",
            "Cihazlarda 5G SA/NSA seçimi (*#*#4636#*#*) nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 27. KONUMLANDIRMA SERVİSLERİ DETAYLI AKIŞLAR (NI-LR, MT-LR, LGW, AÇK, ENL)
    # =========================================================================
    {
        "id": "konumlandirma_nilr_mtlr_akisi",
        "doc_id": "konumlandirma_servisleri_test_dokumani_713b88",
        "doc_title": "Konumlandırma Servisleri Test Dokümanı",
        "system": "konumlandirma",
        "system_aliases": ["ni-lr", "nilr", "mt-lr", "mtlr", "konumlandırma", "konumlandirma", "enl", "açk", "ack", "lgw", "nlg", "nls"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["ni-lr", "nilr", "mt-lr", "mtlr", "ni-lr akışı", "mt-lr akışı", "acil çağrı", "requestlocationestimate", "lcs service request", "psl", "plr", "udr", "uda", "e-cgi", "stp", "dra"],
        "title": "NI-LR ve MT-LR Konumlandırma Akışları (2G/3G ve 4G Şebeke Adımları)",
        "answer": (
            "**Konumlandırma Servisleri Test Dokümanı**'na göre **NI-LR** (*Network Induced Location Report*) ve **MT-LR** (*Mobile Terminated Location Request*) akışlarının çalışma prensibi ve farkları şöyledir:\n\n"
            "### 1. NI-LR ile MT-LR Arasındaki Temel Fark Nedir?\n"
            "- **NI-LR (`Network Induced Location Report`):** Abonenin **112** (veya tanımlı 16 acil çağrı kısa numarasından birini, SIM kartlı ya da SIM kartsız) **araması/acil çağrı başlatması** ile şebeke tarafından tetiklenen akıştır.\n"
            "- **MT-LR (`Mobile Terminated Location Request`):** Dışarıdan (AÇK / LCS Client veya NLG üzerinden) `MSISDN` ile **konum sorgusu atılarak** başlatılan akıştır.\n"
            "- **Birlikte Çalışması:** Abone acil çağrı (Emergency Call) yaptığında çağrının **MSC / MME**'ye ulaşmasıyla **`RequestLocationEstimate`** isteği **NLS**'e kadar gider ve response **AÇK (Acil Çağrı Konumlandırma)** tarafına ulaşır. Böylece AÇK'ya abonenin `MSISDN` bilgisi düşer (**bu kısım NI-LR akışıdır**). Hemen ardından AÇK'nın bu `MSISDN` ile NLG'ye **`LCS Service Request`** göndererek hassas konumu sorgulaması ise **MT-LR akışı** olarak devam eder.\n\n"
            "---\n\n"
            "### 2. 2G ve 3G Şebekede NI-LR & MT-LR Akışı (STP Üzerinden)\n"
            "> **Not:** NLG ve NLS, 2G ve 3G şebekede her zaman **STP** üzerinden haberleşir.\n\n"
            "1. **Acil Çağrı (NI-LR Başlangıcı):** Abone acil çağrı başlatır -> Çağrı **MSC**'ye ulaşır -> `RequestLocationEstimate` ile **NLS** üzerinden **AÇK**'ya abonenin `MSISDN` bilgisi iletilir.\n"
            "2. **LCS Service Request (MT-LR Başlangıcı):** **AÇK**, elindeki `MSISDN` bilgisiyle **NLG**'ye **`LCS Service Request`** sorgusu atar.\n"
            "3. **HLR Sorgusu (`SRI-LCS`):** **NLG**, **STP** üzerinden **HLR**'a çıkarak müşterinin **`IMSI`** ve o an hizmet aldığı **`MSC`** adresini çeker (bu bilgiyle hangi MSC'ye sorgu atılacağına karar verilir).\n"
            "4. **MSC'ye `PSL` Sorgusu:** **NLG**, ilgili **MSC**'ye **`PSL (Provide Subscriber Location)`** isteği başlatır ve konum hesaplaması için gerekli saha bilgilerini çeker.\n"
            "5. **Konum Hesaplama ve Yanıt:** Hassas konum hesaplandıktan sonra **NLG**, **AÇK** tarafına **`LCS Service Response`** (koordinatlar veya hata bilgisi) dönerek akışı tamamlar.\n\n"
            "---\n\n"
            "### 3. 4G (LTE) Şebekede NI-LR & MT-LR Akışı (DRA ve MME Üzerinden)\n"
            "> **Not:** NLG ve NLS, 4G şebekede STP yerine **DRA** ile konuşur ve akış MSC yerine **MME** üzerinden ilerler.\n\n"
            "1. **NI-LR & Başlangıç:** MT-LR başlayana kadar NI-LR akışı 2G/3G ile aynı mantıkta ancak **MME** üzerinden ilerler. Ardından LCS Client (AÇK) tarafından **NLG**'ye `MSISDN` ile **`LCS Service Request`** atılır.\n"
            "2. **NLG -> HSS Sorgusu (`UDR / UDA`):**\n"
            "   - **NLG**, **DRA** üzerinden **HSS**'e **`User-Data Request (UDR)`** gönderir.\n"
            "   - **HSS**, **`User-Data Answer (UDA)`** yanıtıyla müşterinin attach olduğu **`MME`** bilgisini ve **`IMSI`**'sini döner.\n"
            "   - *(Önemli Not: Başlangıçta abonenin 2G/3G'de mi yoksa 4G'de mi olduğu bilinmediği için akış her zaman önce **NLG -> HSS** ile başlar; eğer HSS'ten yanıt alınamazsa STP üzerinden **HLR**'a çıkılır.)*\n"
            "3. **NLG -> MME (`Provide-Location-Request - PLR`):** **NLG**, HSS'ten aldığı MME ve IMSI bilgisiyle ilgili **MME**'ye **`Provide-Location-Request (PLR)`** atar.\n"
            "4. **MME -> NLS Saha Ölçümü (`E-CGI` ve `TA`):** **MME**, müşterinin attach olduğu saha bilgileri (**`E-CGI`** ve **`TA`** - *Tracking Area*, `e-CIDMeasurementInitiationInformation` / `Location-Service-Request - LSR`) ile **NLS**'e çıkar.\n"
            "5. **Yanıt (`LSRR -> PLA -> MLP`):** **NLS** hassas konum ölçümünü hesaplayıp MME'ye (`LSRR`), MME NLG'ye (**`Provide-Location-Answer - PLA`**) ve NLG de AÇK'ya (**`MLP PositioningResponseInformation: LocationCoordinates`**) koordinatları döner."
        ),
        "images": [
            "/api/assistant/image/konumlandirma_servisleri_test_dokumani_713b88/img_001.jpeg"
        ],
        "follow_ups": [
            "LGW (Location Gateway) ve National Roaming konum akışı nasıl çalışır?",
            "AÇK, ENL, NLG ve NLS nedir, görevleri nelerdir?",
            "Konumlandırma testinde wget sorgusu ve fdspm.log kontrolü nasıl yapılır?"
        ]
    },
    {
        "id": "konumlandirma_ack_enl_lgw_mimari",
        "doc_id": "konumlandirma_servisleri_test_dokumani_713b88",
        "doc_title": "Konumlandırma Servisleri Test Dokümanı",
        "system": "konumlandirma",
        "system_aliases": ["açk", "ack", "enl", "lgw", "nlg", "nls", "national roaming", "opcode 85", "sri-lcs"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["açk nedir", "enl nedir", "lgw nedir", "nlg nedir", "nls nedir", "national roaming", "opcode", "85", "translation type", "28603", "psi", "vlr"],
        "title": "AÇK, ENL (NLG / NLS) ve LGW (National Roaming - Opcode 85) Çalışma Prensibi",
        "answer": (
            "**Konumlandırma Servisleri Test Dokümanı**'na göre konumlandırma mimarisindeki servislerin görevleri ve **LGW (Location Gateway)** akışı şöyledir:\n\n"
            "### 1. AÇK, ENL (NLG / NLS) ve LGW Nedir?\n"
            "- **AÇK (Acil Çağrı Konumlandırma):** **112** gibi sistemde tanımlı **16 acil çağrı kısa numarasını** arayan veya SMS atan abonelerin (SIM kartlı veya SIM kartsız) konumlandırılmasını sağlayan uygulamadır.\n"
            "- **ENL (Ericsson Network Location):** Hassas konum hesaplaması yapan sistemdir ve iki node'dan oluşur:\n"
            "  - **NLG:** Test koşumunun ve kontrollerin yapıldığı, **2G ve 3G** testlerinde konum hesaplamalarının yürütüldüğü node'dur.\n"
            "  - **NLS:** **4G** konumlandırma hesaplaması sırasında **MME** ile akışa dahil olup ölçüm hesaplamalarını yapan node'dur.\n"
            "- **LGW (Location Gateway):** AÇK ve ENL tek başına sadece Türk Telekom abonelerinin konumunu alabilir. Diğer operatör aboneleri Türk Telekom şebekesine attach (**National Roaming**) iken konumlarının alınabilmesi için 2G/3G'de MSC ile NLG arasına **LGW** dahil edilir. LGW gelen müşteri IMSI bilgisini tutar ve **VLR** bilgisini döner.\n\n"
            "---\n\n"
            "### 2. LGW Akışı, `Opcode 85` (`SRI-LCS`) ve National Roaming (`28603`) Kontrolü\n"
            "1. **STP Yönlendirmesi (`Opcode 85` & `Translation Type`):**\n"
            "   NLG'den konum sorgulama için STP'ye atılan **`sendRoutingInfoForLCS (SRI-LCS)`** mesajında:\n"
            "   - **`opcode = 85`** ve **`Translation Type = 0`** ise paket **Location Gateway (LGW)**'ye yönlendirilir.\n"
            "   - **`opcode = 85`** ve **`Translation Type = 9`** ise paket doğrudan **HLR**'a yönlendirilir.\n"
            "2. **TT Abonesi vs National Roaming (`28603` IMSI Kontrolü):**\n"
            "   - **TT Abonesi (`IMSI 28603...`):** LGW kendi IMSI listesinden kontrol yapar; eğer IMSI **`28603`** ile başlıyorsa doğrudan STP'ye geri döner ve akış normal şekilde HLR üzerinden devam eder.\n"
            "   - **National Roaming Abonesi (`IMSI 28603 ile başlamıyorsa`):** LGW, tanımlı **VLR** adreslerine doğru **`PSI (Provide Subscriber Information)`** isteği atarak abonenin hangi VLR'da olduğunu tespit eder ve konum akışının o VLR/MSC üzerinden tamamlanmasını sağlar."
        ),
        "images": [],
        "follow_ups": [
            "NI-LR ve MT-LR akışı nasıl çalışır?",
            "Konumlandırma NLG/NLS sunucu ve GUI erişim bilgileri nelerdir?"
        ]
    },

    # =========================================================================
    # 28. BTK JRT ÇAĞRI AKIŞLARI VE CLI (oscap / mscap / cmas-activate-announce)
    # =========================================================================
    {
        "id": "btk_jrt_cagri_akislari_ve_cli_komutlari",
        "doc_id": "btk_jrt_test_dokumani_e0008d",
        "doc_title": "BTK JRT Test Dokümanı",
        "system": "btk_jrt",
        "system_aliases": ["btk jrt", "jrt", "kriz anonsu", "scp_ocs", "mvpn_ocs", "oscap", "mscap"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["jrt akışı", "çağrı akışı", "postpaid abone çağrı akışı", "prepaid abone çağrı akışı", "mvpn abone çağrı akışı", "oscap", "mscap", "shenstat", "cmas-activate-announce", "7948", "idp", "srr"],
        "title": "BTK JRT (Kriz Anonsu) Postpaid/Prepaid/MVPN Çağrı Akışları ve CLI Komutları",
        "answer": (
            "**BTK JRT Test Dokümanı**'na göre kriz durumlarında mobil abonelerin **ilk 3 çağrısında** bölgesel/il bazlı anons çalınmasını sağlayan çağrı akışları ve CLI komutları şunlardır:\n\n"
            "### 1. Abone Tipine Göre Çağrı Akışları (Postpaid / Prepaid / MVPN)\n"
            "- **Postpaid (Faturalı) Abone Çağrı Akışı:**\n"
            "  1. A abonesi arama yaptığında (`SETUP A->B`), **TT MSS** üzerinden **`IDP (DP2)`** mesajı ile çağrı **Argela Postpaid Anons (`SCP_OCS`)** servisine aktarılır.\n"
            "  2. Servis; kriz durumu, arayan numara ve lokasyon tespiti, aranan numara istisna listesi, anons bölgesi (Tüm Türkiye/Bölge/İl) ve **A abonesi sayaç kontrolünü (ilk 3 çağrı)** yapar.\n"
            "  3. **`CTR`, `PA (Play Announcement)` ve `CUE`** mesajları ile **MGW/MRF** üzerinden kriz anonsu çalınır.\n"
            "  4. **`SRR (Specialized Resource Report)`** ile abone sayacı **1 artırılır** ve **`CUE (TC_END)`** ile çağrı devam ettirilir.\n"
            "- **Prepaid (Faturasız) Abone Çağrı Akışı:**\n"
            "  - **Argela Prepaid SCP** üzerinden aynı lokasyon, istisna ve sayaç kontrolleri yapılarak MGW/MRF'de anons çalınır ve `SRR` ile sayaç 1 artırılır.\n"
            "  - Ardından çağrı kesilmeyerek **Prepaid Orijinal Akışına (`RRB`, `AC`, `CON`, `ACR`, `ERB`, `Release TC_END`)** aktarılır ve normal ücretlendirme başlar.\n"
            "- **MVPN (Kurumsal) Abone Çağrı Akışı:**\n"
            "  - **Argela MVPN (`MVPN_OCS`)** servisi tarafından kriz, lokasyon, sayaç ve istisna kontrolleri yapılır; anons dinletilip `SRR` ile sayaç 1 artırıldıktan sonra çağrı **MVPN Orijinal Akışına (`RRB`, `CON`, `FCI`, `ERB`, `TC_END`)** aktarılır.\n\n"
            "---\n\n"
            "### 2. JRT CLI (`telnet 0 1700`) Anons Aktif / Pasif Etme Komutları\n"
            "JRT sunucusuna (`10.245.57.34` - `root` / `ertanse123*`) SSH ile girildikten sonra CLI ekranına bağlanılır:\n"
            "```bash\n"
            "telnet 0 1700\n"
            "# Username: admin | Password: admin\n\n"
            "# Çalışan uygulamaların durumunu kontrol etme:\n"
            "shenstat\n\n"
            "# Açık anons kontrolü, JRT başlatma ve durdurma:\n"
            "cmas-activate-announce get\n"
            "cmas-activate-announce start CITYIDS=all\n"
            "cmas-activate-announce stop\n\n"
            "# Çalışan test anons ID'sini (7948) tanımlama:\n"
            "oscap ANNOUNCE_ID 7948\n\n"
            "# Bireysel (SCP_OCS) anonsu hızlı aktif / pasif etme:\n"
            "oscap ANNOUNCE_ENABLED true\n"
            "oscap ANNOUNCE_ENABLED false\n\n"
            "# Kurumsal (MVPN_OCS) anonsu hızlı aktif / pasif etme:\n"
            "mscap ANNOUNCE_ENABLED true\n"
            "mscap ANNOUNCE_ENABLED false\n"
            "```"
        ),
        "images": [
            "/api/assistant/image/btk_jrt_test_dokumani_e0008d/img_002.png",
            "/api/assistant/image/btk_jrt_test_dokumani_e0008d/img_003.png",
            "/api/assistant/image/btk_jrt_test_dokumani_e0008d/img_004.png"
        ],
        "follow_ups": [
            "BTK JRT DB, SSH ve CDR dizin bilgileri nelerdir?",
            "CMAS testi nasıl yapılır?"
        ]
    },

    # =========================================================================
    # 29. MAP-GW XML OPERASYONLARI VE DURUM KODLARI
    # =========================================================================
    {
        "id": "map_gw_xml_operasyonlari_ve_kodlar",
        "doc_id": "map_gw_test_dokumani_0a9a43",
        "doc_title": "MAP-GW Test Dokümanı",
        "system": "map_gw",
        "system_aliases": ["map-gw", "map gw", "mapgw", "sendati", "sendati4lte", "getocsi"],
        "intent": "test",
        "is_micro": True,
        "keywords": ["sendati", "sendati4lte", "getocsi", "getteleservicelist", "getbearerservicelist", "getcfuinfo", "getcfbinfo", "getcfnrcinfo", "getbarringinformation", "getsubscriberinformation", "sendsms", "refreshhlralert", "subscriberstate", "notreachablereason"],
        "title": "MAP-GW XML Operasyonları, SendATI / SendATI4LTE ve SubscriberState Kodları",
        "answer": (
            "**MAP-GW Test Dokümanı**'na göre MAP-GW üzerinden HLR'a gönderilebilen XML operasyonları ve dönen yanıt kodlarının anlamları şunlardır:\n\n"
            "### 1. Desteklenen MAP-GW XML Operasyonları (`operation=\"...\"`)\n"
            "- **`Login`** : Client platformun `systemId` ve `password` ile oturum açması (`return_code = 0` başarılı, `-1` hata).\n"
            "- **`GetTeleServiceList`** : Abonenin tanımlı teleservislerini döner (`<ts>17</ts>` = Telephony, `<ts>33</ts>` = shortMessageMT-PP, `<ts>34</ts>` = shortMessageMO-PP).\n"
            "- **`GetBearerServiceList`** : Taşıyıcı servis kodlarını döner (`<bs>20</bs>` = 2400bps, `21` = 4800bps, `22` = 9600bps).\n"
            "- **`GetOCSI`** : Originating CAMEL abonelik bilgilerini (`o-BcsmTriggerDetectionPoint` TDP `2` = Collected Info, `3` = Route Select Failure, `serviceKey`, `gsmSCFAddress`, `defaultCallHandling`) döner.\n"
            "- **`GetCFUInfo` / `GetCFBInfo` / `GetCFNRCInfo`** : Koşulsuz (CFU), Meşgulde (CFB), Cevapsızda (CFNRY) ve Ulaşılamadığında (CFNRC) çağrı yönlendirme numaralarını (`forwardedToNumber`) döner.\n"
            "- **`GetBarringInformation`** : Çağrı kısıt bilgilerini (`odb-GeneralData`, `odb-HPLMN-Data`, `obi` = gelen arama kısıtı, `baic` = tüm gelen çağrılar, `baoc` = tüm giden çağrılar `0/1`) döner.\n"
            "- **`GetSubscriberInformation`** : Abonenin teleservis, bearer, OCSI, yönlendirme ve kısıt bilgilerinin tamamını tek yanıtta döner.\n"
            "- **`SendSMS` & `RefreshHLRAlert`** : HLR üzerinden SMS gönderimi (`response_type`: `smssent`, abone ulaşılamazsa HLR'a alert kuran `setalertack`, veya `error`).\n"
            "- **`SendATI` & `SendATI4LTE`** : Abonenin anlık lokasyon (`cellId`, `localAreaCode`, 4G PS altında ise `eNodeBId`, `lteCellId`, `trackingAreaId`, `mmeName`, CS altında ise `vlrNumber`), `ageOfLocationInfo` ve durum (`subscriberState`) bilgisini döner.\n\n"
            "---\n\n"
            "### 2. `subscriberState` ve `notReachableReason` Kodlarının Anlamları\n"
            "- **`subscriberState` (Abone Durumu):**\n"
            "  - **`0`** : Assumed idle (Boşta)\n"
            "  - **`1`** : CAMEL busy (Görüşmede / Meşgul)\n"
            "  - **`2`** : Not reachable (Ulaşılamıyor)\n"
            "  - **`3`** : Not provided from VLR\n"
            "  - **`9`** : NULL (Yanıtta durum bilgisi yok)\n"
            "- **`notReachableReason` (Ulaşılamama Nedeni - Sadece `subscriberState = 2` iken anlamlıdır):**\n"
            "  - **`0`** : Mobile subscriber purged\n"
            "  - **`1`** : IMSI detached (Telefon kapatılmış)\n"
            "  - **`2`** : Restricted area\n"
            "  - **`3`** : Not registered\n"
            "  - **`9`** : NULL"
        ),
        "images": [
            "/api/assistant/image/map_gw_test_dokumani_0a9a43/img_033.png",
            "/api/assistant/image/map_gw_test_dokumani_0a9a43/img_035.png"
        ],
        "follow_ups": [
            "MAP-GW üzerinden curl sorgusu nasıl çalıştırılır?",
            "MAP-GW loglarına (mapgwservlet.log) nasıl bakılır?"
        ]
    },

    # =========================================================================
    # 30. HATA & SORUN GİDERME (TROUBLESHOOTING - "NEDEN OLABİLİR?") KARTLARI
    # =========================================================================
    {
        "id": "one_number_mobil_plan_hata_nedenleri",
        "doc_id": "one_number_test_dokumani_b8a8b2",
        "doc_title": "One Number Test Dokümanı & ES Test Destek Dokümanı",
        "system": "one_number",
        "system_aliases": ["one number", "onenumber", "tek numara", "apple watch", "samsung watch", "saat", "mobil plan", "hücresel plan"],
        "intent": "troubleshoot",
        "is_micro": True,
        "keywords": ["hata", "hata alıyorum", "neden olabilir", "mobil plan", "hücresel plan", "plan ekle", "saate", "eklemeye", "çalışmıyor", "sorun", "eklenmiyor", "açılmıyor"],
        "title": "One Number Saate Mobil (Hücresel) Plan Eklerken Hata Alınmasının Olası Nedenleri ve Çözümleri",
        "answer": (
            "**One Number Test Dokümanı** ve **ES Test Destek Dokümanı**'na göre akıllı saate mobil (hücresel) plan eklemeye çalışırken hata almanızın **7 temel sebebi** olabilir. Sırasıyla şunları kontrol etmelisiniz:\n\n"
            "### 1. ES `tmp.diy.aka` Ayarının Sanalda (`true`) Kalmış Olması\n"
            "- Fiziksel saat üzerinden mobil plan eklerken ES GUI (`http://10.132.1.11:8080/ui/#/dashboard` - `superadmin`/`superadmin`) -> **Settings -> System Settings** ekranında **`tmp.diy.aka`** değeri **`true`** (sanal test modunda) kalmışsa fiziksel saatte plan ekleme hata verir.\n"
            "- **Çözüm:** Fiziksel test için **`tmp.diy.aka = false`** (sanal/mock test yapıyorsanız **`true`**) yapıp **Save** deyin.\n\n"
            "### 2. Hattın Özelliği veya VoLTE / 4.5G (LTE) Eksikliği (`6101` / `6105`)\n"
            "- One Number **sadece Postpaid (Faturalı)** ve internet paketi bulunan hatlara tanımlanabilir. Hat **Prepaid (Faturasız)** veya **GPO** ise ES logunda **`6105 (STATUS_PPACCT_ENTITLEMENT)`** hatası döner.\n"
            "- Hattın hem **Opera**'da hem de **CUDB**'de **4.5G (LTE)** ve **VoLTE** servisleri **`TRUE`** olmalı ve telefon 4.5G şebekesine attach olmalıdır.\n\n"
            "### 3. Kurumsal (SME / LA) Hatta Tek Numara Yetkisinin Verilmemiş Olması (`6104`)\n"
            "- Hat kurumsal ise ES logunda **`6104 (STATUS_BIZACCT_ENTITLEMENT)`** hatası alırsınız.\n"
            "- **Çözüm:**\n"
            "  - **SME Kurumsal hatlarda:** Opera'da **Müşteri Yönetimi -> Satış Sonrası İşlemler -> Tek Numara Kurumsal İşlemler** ekranından `İşlem Tipi: Liste Yükleme` seçilerek hattın `VKN`, `MSISDN` ve izni **`Y`** olan Excel dosyası yüklenmelidir.\n"
            "  - **LA Kurumsal hatlarda:** BillingNet test ekibinden One Number yetkilendirmesi istenmelidir.\n\n"
            "### 4. Cihazın (IMEI - IMSI - MSISDN) ES ve MDM'de Kayıtlı Olmaması veya Çakışma\n"
            "- Telefonun **IMEI**'si, **`90` ile başlayan MSISDN**'i ve **IMSI**'si hem **MDM** hem de **ES GUI (`Devices -> Add Device`)** üzerinde kayıtlı olmalı; `View Device` ekranında **`In Use`** ve **`Managed`** kutucukları aktif olmalıdır.\n"
            "- **Çakışma Kontrolü:** ES GUI'de aynı IMEI üzerinde daha önceden kalmış **başka bir MSISDN** kaydı varsa plan ekleme hata verir; eski MSISDN kaydı çöp kutusundan silinmelidir.\n\n"
            "### 5. Samsung Watch Ortam Seçimi (`*#3745#`) veya ES Websheet URL Ayarı\n"
            "- **Samsung Watch kullanıyorsanız:** Saatte **`*#3745#`** tuşlanıp test ortamı (`STAGING` / `PRE-PROD`) seçilmeli ve Wear uygulamasında `Select ES Address` ekranında üstteki **`https://es-test.turktelekom.com.tr/...`** adresi seçilmelidir.\n"
            "- **Websheet Açılmıyorsa:** ES GUI -> `System Settings` altında `ios.entitlement.multisim.websheet.signup.url` ve `odsa.entitlement.subscribe.service.url` adreslerinin test ettiğiniz ortama (`testonlineislemler` veya `regonlineislemler`) baktığını kontrol edin.\n\n"
            "### 6. İzmir PRM Stokta Aktif eSIM ICCID Kalmaması\n"
            "- Fiziksel saat aktivasyonlarında stoktaki ICCID'ler tüketilir. Stokta aktif/temiz ICCID bitmiş veya pasif durumdaysa profil saate inmez. İzmir PRM ekibinden (`IZMIR_PRM_MOBIL_TEST@turktelekom.com.tr`) stok kontrolü / aktife çekme istenmelidir.\n\n"
            "### 7. Tekil OIM Ekranında OTP SMS'i Gelmiyorsa\n"
            "- Numara **SMSC Admin Portal**'da **A2P Whitelist**'e ekli değildir. Çözüm olarak numarayı A2P Whitelist'e ekleyebilir veya OTP kodunu **Graylog** (`http://10.6.240.88:9000/` - `tekiloim`/`tekiloim`) ya da **CMP DB** üzerinden alıp ekrana girebilirsiniz.\n\n"
            "---\n\n"
            "### 💡 Hatayı Kesin Olarak Görmek İçin ES Logunu Çekin:\n"
            "`10.132.1.22` (`cdpadmin` / `cdpadmin123`) sunucusunda şu komutla anlık hatayı görebilirsiniz:\n"
            "```bash\n"
            "cd /data/imp24/jboss/standalone/log\n"
            "tail -f server.log\n"
            "```"
        ),
        "images": [
            "/api/assistant/image/one_number_test_dokumani_b8a8b2/img_004.png",
            "/api/assistant/image/one_number_test_dokumani_b8a8b2/img_008.jpeg"
        ],
        "follow_ups": [
            "ES loglarındaki 6000, 6100, 6104, 6105 kodları ne anlama gelir?",
            "ES'de cihaz tanımlaması ve eski eşleşmeyi silme nasıl yapılır?",
            "One Number sanal token nasıl oluşturulur?"
        ]
    },
    {
        "id": "mdm_cihaz_yansimama_hata_nedenleri",
        "doc_id": "mdm_test_dokumani_113ba9",
        "doc_title": "MDM Test Dokümanı",
        "system": "mdm",
        "system_aliases": ["mdm", "smp", "cdp"],
        "intent": "troubleshoot",
        "is_micro": True,
        "keywords": ["hata", "yansımıyor", "yansımadığında", "gelmiyor", "neden olabilir", "pairnewdevice", "eir", "mdm hata", "cihaz görünmüyor"],
        "title": "MDM'e Cihaz Yansımadığında veya Ayar Gitmediğinde Kontrol Edilecekler",
        "answer": (
            "**MDM Test Dokümanı**'na göre MDM'e cihaz yansımadığında veya otomatik algılama çalışmadığında şu kontroller yapılmalıdır:\n\n"
            "1. **EIR / `pairNewDevice` Servis Log Kontrolü:**\n"
            "   - Dokümandaki nota göre MDM'e cihaz yansımadığında loglara bakılmalıdır. Hata **EIR** tarafında kaynaklı ise **`BPM_NETWORK_EVENT_OPERATIONS_WS_PS|pairNewDevice`** servisine gelinmediği görülür.\n"
            "2. **CUDB IMSI - MSISDN Eşleşmesi:**\n"
            "   - Middleware (MW), şebekeden gelen `IMSI` bilgisi ile **CUDB**'ye gider ve karşılık gelen `MSISDN` bilgisini alır. Hattın CUDB profilinin tam oluştuğundan emin olunmalıdır.\n"
            "3. **Eski Cihaz Kaydının Silinmesi:**\n"
            "   - Numara üzerinde MDM GUI (`Devices -> View Devices -> ct.find.devices.subscriberId`) altında daha önceden tanımlı cihaz varsa silinip tekrar attach olunmalıdır."
        ),
        "images": [],
        "follow_ups": [
            "MDM'de cihaz ekleme ve silme nasıl yapılır?",
            "Aveamerkez VAS GPRS erişim kontrolü nasıl yapılır?"
        ]
    },
    {
        "id": "oim_giris_ve_deploy_hata_nedenleri",
        "doc_id": "oim_9c81ca",
        "doc_title": "OIM Test Dokümanı",
        "system": "oim",
        "system_aliases": ["oim", "online işlemler", "weboim"],
        "intent": "troubleshoot",
        "is_micro": True,
        "keywords": ["oim hata", "şifre gelmiyor", "otp gelmiyor", "kurumsal görünmüyor", "active olmuyor", "failed", "neden olabilir", "giriş yapamıyorum"],
        "title": "OIM Giriş, OTP Şifre Alamama, Kurumsal Görünmeme ve Deployment Hataları",
        "answer": (
            "**OIM Test Dokümanı**'na göre OIM testlerinde karşılaşılan yaygın sorunlar ve nedenleri şunlardır:\n\n"
            "1. **Graylog'a OTP Şifresi Düşmüyorsa:**\n"
            "   - Login olacak hattın mutlaka **Opera'da kaydının olması** gerekir; Opera'da kaydı olmayan bir dataya Graylog'dan şifre üretilemez.\n"
            "   - Swagger'da `POST /oim/sms/otp` servisi çağrıldığında `200 - İşlem Başarılı` döndüğü kontrol edilmeli, gelmezse Swagger tetiklemesi tekrarlanmalıdır.\n"
            "2. **Opera'dan Kurumsal Çıkılan Hat OIM'de Kurumsal Görünmüyorsa:**\n"
            "   - Bazı tarifelerde test ortamında eksik tanımlama nedeniyle Opera'da kurumsal görünen data OIM'de bireysel/eksik görünebilir; bu durumda OIM developer ekibiyle iletişime geçilmelidir.\n"
            "   - Ayrıca kurumsal giriş öncesi `userCreateWithSSO.jsp` linki çalıştırılarak `aaa_user` tablosuna kayıt düştüğü ve `LOGIN_STATUS = '3'`, `IS_ALLOWED_LOGINSMS = 'N'` olduğu teyit edilmelidir.\n"
            "3. **WebLogic Deployment Sonrası Paket `Active` Olmuyor (`Failed` Kalıyor) İse:**\n"
            "   - CRM ekibine (Afif Şafak Erer) sorulmadan dolu bir porta deploy edilmiş veya pakette/ortamda hata oluşmuş olabilir. Ekran görüntüsü ve ilgili portun logu (`/appdata/Oracle/.../oim_m1.out`) alınarak developer'a iletilmelidir."
        ),
        "images": [],
        "follow_ups": [
            "OIM'de log nasıl alınır?",
            "OIM bireysel ve kurumsal şifre alma adımları nelerdir?"
        ]
    },
    {
        "id": "smsc_sms_gitmeme_hata_nedenleri",
        "doc_id": "smsc_4e6616",
        "doc_title": "SMSC Test Dokümanı",
        "system": "smsc",
        "system_aliases": ["smsc", "sms", "a2p", "p2p"],
        "intent": "troubleshoot",
        "is_micro": True,
        "keywords": ["sms gitmiyor", "sms gelmiyor", "undelivered", "smsc hata", "neden olabilir", "sccp", "whitelist"],
        "title": "SMSC'de SMS Gitmeme / Undelivered Kalma Nedenleri ve Kontrol Adımları",
        "answer": (
            "**SMSC Test Dokümanı**'na göre A2P / P2P / P2A SMS gönderimlerinde mesajın gitmeme (`Undelivered`) nedenleri ve kontrol adımları şunlardır:\n\n"
            "1. **Numaranın WhiteList'e Ekli Olmaması (En Sık Sebep):**\n"
            "   - Gönderim yapılacak MSISDN, **SMSC Admin Portal** (`Products -> SMSC Center [A2P] -> Screening List -> White List`) üzerinde hem **incoming traffic** hem de **outgoing traffic** alanına eklenmiş olmalıdır.\n"
            "2. **Submit SM Demo Bind / System ID / IP Hatası:**\n"
            "   - Fonksiyonel (Test1) için `10.248.66.86` (`10.248.68.86`), Regresyon (Test2) için `10.248.68.87` seçilmeli; **Canvas Tool**'dan (`https://10.248.78.166:8020/`) alınan doğru `System ID` ve `Password` ile `Init Interface -> Login T+R` yapılmalıdır.\n"
            "3. **Troubleshooting ve `tcpdump` (`sccp`) Hata Analizi:**\n"
            "   - Admin Portal'da `Products -> SMSC Center [A2P] -> Troubleshootings` ekranından `90**********` ile sorgulama yapılıp `Actions -> Show details` altından hangi makineye düştüğü bulunur.\n"
            "   - İlgili SSH makinesinde `tcpdump` ile alınan `.pcap` dosyası Wireshark'ta açılıp arama kutusuna **`sccp`** yazılarak şebeke/HLR dönüş hataları incelenir."
        ),
        "images": [
            "/api/assistant/image/smsc_4e6616/img_006.png"
        ],
        "follow_ups": [
            "SMSC Admin Portal'da WhiteList ekleme nasıl yapılır?",
            "SMSC log, CDR dizinleri ve tcpdump komutu nedir?"
        ]
    }
]
