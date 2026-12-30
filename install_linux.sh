#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "========================================================"
echo "  Otomasyon Dashboard — Linux Merkezi Sunucu Kurulumu"
echo "========================================================"

# Kurumsal aglarda sistem kok sertifikasini pip'e otomatik tanit
for CA_FILE in /etc/ssl/certs/ca-certificates.crt /etc/pki/tls/certs/ca-bundle.crt; do
  if [ -f "$CA_FILE" ]; then
    export PIP_CERT="$CA_FILE"
    export SSL_CERT_FILE="$CA_FILE"
    export REQUESTS_CA_BUNDLE="$CA_FILE"
    break
  fi
done

PIP_TRUST="--trusted-host pypi.org --trusted-host files.pythonhosted.org --trusted-host pypi.python.org"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[HATA] python3 bulunamadi!"
  exit 1
fi

if [ ! -d "venv" ]; then
  echo "[1/3] Python sanal ortami (venv) olusturuluyor..."
  python3 -m venv venv
fi

if [ -d "wheels" ] && ls wheels/*.whl >/dev/null 2>&1; then
  echo "[2/3] Offline wheels/ klasorunden paketler yukleniyor..."
  ./venv/bin/pip install --no-index --find-links=./wheels -r requirements.txt
else
  echo "[2/3] Python paketleri yukleniyor..."
  ./venv/bin/pip install $PIP_TRUST --upgrade pip -q
  ./venv/bin/pip install $PIP_TRUST -r requirements.txt
fi

echo "[3/3] Playwright Chromium kontrol ediliyor..."
if [ ! -d "drivers/ms-playwright" ]; then
  NODE_TLS_REJECT_UNAUTHORIZED=0 ./venv/bin/playwright install chromium || echo "[UYARI] Chromium internetten indirilemedi — offline drivers/ms-playwright kopyalayabilirsiniz."
fi

chmod +x start_linux.sh install_linux.sh

echo ""
echo "========================================================"
echo "  Kurulum Tamamlandi!"
echo "  Baslatmak icin:  ./start_linux.sh  (Port 8081)"
echo "  Ortak alan SMB aktarimi icin: sudo apt install -y smbclient"
echo "========================================================"
