#!/usr/bin/env python3
"""
AES-256-CBC Deşifre (Decrypt) Uygulaması
Hem grafik arayüz (Tkinter GUI) hem de komut satırı (CLI) modunu destekler.

Gereksinim:
    pip install cryptography
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import os
import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

try:
    from Crypto.Hash import SHA512 as _PYCRYPTO_SHA512
    from Crypto.Protocol import KDF as _PYCRYPTO_KDF
except ImportError:
    _PYCRYPTO_SHA512 = None
    _PYCRYPTO_KDF = None

try:
    import bcrypt as _BCRYPT
except ImportError:
    _BCRYPT = None


def decode_bytes(value: str, fmt: str) -> bytes:
    """Verilen metni seçilen formata (base64, hex, utf-8) göre byte dizisine çevirir."""
    cleaned = value.strip()
    if fmt == "base64":
        return base64.b64decode(cleaned)
    if fmt == "hex":
        cleaned = cleaned.replace(" ", "").replace("\n", "").replace("\r", "")
        if cleaned.lower().startswith("0x"):
            cleaned = cleaned[2:]
        return bytes.fromhex(cleaned)
    if fmt == "utf-8":
        return value.encode("utf-8")
    raise ValueError(f"Desteklenmeyen format: {fmt}")


def evp_bytes_to_key_md5(password: bytes, salt: bytes, key_len: int = 32, iv_len: int = 16) -> tuple[bytes, bytes]:
    """OpenSSL legacy EVP_BytesToKey (MD5) anahtar ve IV türetme."""
    derived = b""
    prev = b""
    while len(derived) < key_len + iv_len:
        prev = hashlib.md5(prev + password + salt).digest()
        derived += prev
    return derived[:key_len], derived[key_len : key_len + iv_len]


def derive_openssl_pbkdf2(
    password: bytes, salt: bytes, iterations: int = 10000, key_len: int = 32, iv_len: int = 16
) -> tuple[bytes, bytes]:
    """OpenSSL -pbkdf2 (SHA-256) anahtar ve IV türetme."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=key_len + iv_len,
        salt=salt,
        iterations=iterations,
    )
    derived = kdf.derive(password)
    return derived[:key_len], derived[key_len : key_len + iv_len]


def _bcrypt_pbkdf2(password: bytes, salt: bytes, key_length: int = 48, rounds: int = 16) -> bytes:
    """SecureCRT 03: formatı için OpenBSD bcrypt_pbkdf (boş parola destekli)."""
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

    if _BCRYPT is not None:
        if not password:
            raise ValueError(
                "Boş Config Passphrase ile SecureCRT 03: çözmek için 'pycryptodome' paketi gereklidir."
            )
        return _BCRYPT.kdf(password, salt, key_length, rounds, ignore_few_rounds=True)

    raise RuntimeError("SecureCRT 03: çözmek için 'pycryptodome' veya 'bcrypt' kütüphanesi gereklidir.")


def decrypt_securecrt_v2(raw_input: str, config_passphrase: str = "") -> bytes:
    """
    SecureCRT Password V2 ('02:...' ve '03:...') formatındaki veriyi deşifre eder.
    XML satırı doğrudan yapıştırılsa bile 02:/03: hex değerini otomatik ayıklar.
    """
    text = raw_input.strip()
    match = re.search(r"(0[23]:[0-9a-fA-F]+)", text)
    if not match:
        raise ValueError("SecureCRT V2 formatı bulunamadı ('02:...' veya '03:...' bekleniyor).")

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
            raise ValueError("SecureCRT 03: verisi çok kısa (en az 16 byte salt + 16 byte veri olmalı).")
        salt = data[:16]
        ciphertext = data[16:]
        key_iv = _bcrypt_pbkdf2(passphrase_bytes, salt, key_length=48, rounds=16)
        key, iv = key_iv[:32], key_iv[32:48]

    if len(ciphertext) == 0 or len(ciphertext) % 16 != 0:
        raise ValueError(f"Şifreli veri 16 byte'ın katı olmalıdır (mevcut: {len(ciphertext)} byte).")

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    decrypted = decryptor.update(ciphertext) + decryptor.finalize()

    if len(decrypted) < 36:
        raise ValueError("Deşifre edilen veri çok kısa; Config Passphrase hatalı olabilir.")

    plain_len = int.from_bytes(decrypted[:4], "little")
    if 4 + plain_len + 32 > len(decrypted):
        raise ValueError("Deşifre başarısız: Config Passphrase hatalı (uzunluk/doğrulama uyuşmuyor).")

    plaintext = decrypted[4 : 4 + plain_len]
    expected_digest = decrypted[4 + plain_len : 4 + plain_len + 32]
    if hashlib.sha256(plaintext).digest() != expected_digest:
        raise ValueError("Deşifre başarısız: SHA-256 bütünlük doğrulaması geçmedi (Config Passphrase hatalı).")

    return plaintext


def encrypt_sample_securecrt_v3(plaintext: str, config_passphrase: str = "") -> str:
    """Test amaçlı SecureCRT 03: formatında şifreleme."""
    salt = os.urandom(16)
    key_iv = _bcrypt_pbkdf2(config_passphrase.encode("utf-8"), salt, key_length=48, rounds=16)
    key, iv = key_iv[:32], key_iv[32:48]
    plain_bytes = plaintext.encode("utf-8")
    payload = len(plain_bytes).to_bytes(4, "little") + plain_bytes + hashlib.sha256(plain_bytes).digest()
    pad_len = (16 - (len(payload) % 16)) % 16
    if pad_len:
        payload += os.urandom(pad_len)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ct = encryptor.update(payload) + encryptor.finalize()
    return "03:" + (salt + ct).hex()


def decrypt_aes_256_cbc(
    ciphertext_str: str,
    key_str: str,
    *,
    cipher_format: str = "base64",
    key_format: str = "utf-8",
    iv_str: str = "",
    iv_format: str = "hex",
    iv_prepended: bool = False,
    hash_key_sha256: bool = False,
    openssl_mode: str = "none",  # none | pbkdf2 | md5 | securecrt
    pbkdf2_iterations: int = 10000,
    unpad_pkcs7: bool = True,
) -> bytes:
    """AES-256-CBC ile şifrelenmiş veriyi deşifre eder ve ham plaintext byte dizisini döndürür."""
    if not ciphertext_str.strip():
        raise ValueError("Şifreli metin boş olamaz.")

    if openssl_mode == "securecrt":
        return decrypt_securecrt_v2(ciphertext_str, key_str)

    if not key_str:
        raise ValueError("Anahtar / parola boş olamaz.")

    raw_cipher = decode_bytes(ciphertext_str, cipher_format)

    if openssl_mode in ("pbkdf2", "md5"):
        if not raw_cipher.startswith(b"Salted__") or len(raw_cipher) < 16:
            raise ValueError("OpenSSL formatı bekleniyor ('Salted__' başlığı bulunamadı).")
        salt = raw_cipher[8:16]
        ciphertext = raw_cipher[16:]
        password_bytes = key_str.encode("utf-8")
        if openssl_mode == "pbkdf2":
            key, iv = derive_openssl_pbkdf2(password_bytes, salt, iterations=pbkdf2_iterations)
        else:
            key, iv = evp_bytes_to_key_md5(password_bytes, salt)
    else:
        key = decode_bytes(key_str, key_format)
        if hash_key_sha256:
            key = hashlib.sha256(key).digest()
        if len(key) != 32:
            raise ValueError(
                f"AES-256 için anahtar tam 32 byte (256 bit) olmalıdır; mevcut uzunluk: {len(key)} byte. "
                "İsterseniz 'Anahtarı SHA-256 ile türet' seçeneğini işaretleyebilirsiniz."
            )

        if iv_prepended:
            if len(raw_cipher) < 32:
                raise ValueError("IV + şifreli metin en az 32 byte olmalıdır.")
            iv = raw_cipher[:16]
            ciphertext = raw_cipher[16:]
        else:
            if not iv_str.strip():
                raise ValueError("IV boş olamaz (veya 'IV şifreli metnin başında' seçeneğini kullanın).")
            iv = decode_bytes(iv_str, iv_format)
            ciphertext = raw_cipher

        if len(iv) != 16:
            raise ValueError(f"IV tam 16 byte (128 bit) olmalıdır; mevcut uzunluk: {len(iv)} byte.")

    if len(ciphertext) == 0 or len(ciphertext) % 16 != 0:
        raise ValueError(
            f"Şifreli veri uzunluğu 16 byte'ın katı olmalıdır (mevcut: {len(ciphertext)} byte)."
        )

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()

    if unpad_pkcs7:
        unpadder = padding.PKCS7(128).unpadder()
        try:
            return unpadder.update(padded_plaintext) + unpadder.finalize()
        except ValueError as exc:
            raise ValueError(
                "PKCS7 padding doğrulaması başarısız! Anahtar, IV veya format hatalı olabilir."
            ) from exc

    return padded_plaintext


def encrypt_sample_aes_256_cbc(plaintext: str, key: bytes, iv: bytes) -> str:
    """Test amaçlı AES-256-CBC şifreleme (Base64 çıktı)."""
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plaintext.encode("utf-8")) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ct = encryptor.update(padded) + encryptor.finalize()
    return base64.b64encode(ct).decode("ascii")


class AESDecryptorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("AES-256-CBC Deşifre Aracı")
        self.geometry("820x680")
        self.minsize(720, 600)

        self._build_ui()

    def _build_ui(self) -> None:
        main = ttk.Frame(self, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        # --- Şifreli Metin ---
        cipher_header = ttk.Frame(main)
        cipher_header.pack(fill=tk.X)
        ttk.Label(cipher_header, text="Şifreli Metin (Ciphertext):", font=("Segoe UI", 10, "bold")).pack(
            side=tk.LEFT
        )
        self.cipher_fmt_var = tk.StringVar(value="base64")
        ttk.Radiobutton(cipher_header, text="Base64", variable=self.cipher_fmt_var, value="base64").pack(
            side=tk.RIGHT, padx=4
        )
        ttk.Radiobutton(cipher_header, text="Hex", variable=self.cipher_fmt_var, value="hex").pack(
            side=tk.RIGHT, padx=4
        )
        ttk.Button(cipher_header, text="Dosyadan Yükle", command=self._load_file).pack(side=tk.RIGHT, padx=8)

        self.cipher_text = scrolledtext.ScrolledText(main, height=6, font=("Consolas", 10))
        self.cipher_text.pack(fill=tk.BOTH, expand=False, pady=(4, 10))

        # --- Anahtar & IV Ayarları ---
        settings = ttk.LabelFrame(main, text="Anahtar ve IV Ayarları", padding=10)
        settings.pack(fill=tk.X, pady=(0, 10))

        # Mod seçimi
        mode_row = ttk.Frame(settings)
        mode_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(mode_row, text="Mod:").pack(side=tk.LEFT)
        self.openssl_mode_var = tk.StringVar(value="none")
        for label, val in [
            ("Standart (Anahtar + IV)", "none"),
            ("OpenSSL Salted__ (PBKDF2)", "pbkdf2"),
            ("OpenSSL Salted__ (MD5 Legacy)", "md5"),
            ("SecureCRT V2 (02: / 03:)", "securecrt"),
        ]:
            ttk.Radiobutton(
                mode_row,
                text=label,
                variable=self.openssl_mode_var,
                value=val,
                command=self._toggle_mode_fields,
            ).pack(side=tk.LEFT, padx=6)

        # Anahtar satırı
        key_row = ttk.Frame(settings)
        key_row.pack(fill=tk.X, pady=4)
        ttk.Label(key_row, text="Anahtar / Parola:", width=16).pack(side=tk.LEFT)
        self.key_var = tk.StringVar()
        self.key_entry = ttk.Entry(key_row, textvariable=self.key_var, font=("Consolas", 10))
        self.key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.key_fmt_var = tk.StringVar(value="utf-8")
        self.key_fmt_combo = ttk.Combobox(
            key_row, textvariable=self.key_fmt_var, values=["utf-8", "hex", "base64"], width=8, state="readonly"
        )
        self.key_fmt_combo.pack(side=tk.LEFT)

        # IV satırı
        iv_row = ttk.Frame(settings)
        iv_row.pack(fill=tk.X, pady=4)
        ttk.Label(iv_row, text="IV (16 byte):", width=16).pack(side=tk.LEFT)
        self.iv_var = tk.StringVar()
        self.iv_entry = ttk.Entry(iv_row, textvariable=self.iv_var, font=("Consolas", 10))
        self.iv_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.iv_fmt_var = tk.StringVar(value="hex")
        self.iv_fmt_combo = ttk.Combobox(
            iv_row, textvariable=self.iv_fmt_var, values=["hex", "base64", "utf-8"], width=8, state="readonly"
        )
        self.iv_fmt_combo.pack(side=tk.LEFT)

        # Ek seçenekler
        opts_row = ttk.Frame(settings)
        opts_row.pack(fill=tk.X, pady=(6, 0))
        self.iv_prepended_var = tk.BooleanVar(value=False)
        self.iv_prepended_chk = ttk.Checkbutton(
            opts_row,
            text="IV şifreli metnin ilk 16 byte'ında",
            variable=self.iv_prepended_var,
            command=self._toggle_mode_fields,
        )
        self.iv_prepended_chk.pack(side=tk.LEFT, padx=(0, 12))

        self.sha256_key_var = tk.BooleanVar(value=False)
        self.sha256_key_chk = ttk.Checkbutton(
            opts_row,
            text="Anahtarı SHA-256 ile 32 byte'a türet",
            variable=self.sha256_key_var,
        )
        self.sha256_key_chk.pack(side=tk.LEFT, padx=(0, 12))

        self.pkcs7_var = tk.BooleanVar(value=True)
        self.pkcs7_chk = ttk.Checkbutton(opts_row, text="PKCS7 Unpad", variable=self.pkcs7_var)
        self.pkcs7_chk.pack(side=tk.LEFT)

        # --- Butonlar ---
        btn_row = ttk.Frame(main)
        btn_row.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(btn_row, text="Deşifre Et", command=self._on_decrypt).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(btn_row, text="Örnek Doldur", command=self._fill_sample).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(btn_row, text="Temizle", command=self._clear_all).pack(side=tk.LEFT)
        ttk.Button(btn_row, text="Sonucu Kopyala", command=self._copy_output).pack(side=tk.RIGHT)

        # --- Çıktı ---
        ttk.Label(main, text="Deşifre Edilmiş Metin (Plaintext):", font=("Segoe UI", 10, "bold")).pack(
            anchor=tk.W
        )
        self.output_text = scrolledtext.ScrolledText(main, height=10, font=("Consolas", 10))
        self.output_text.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        self.status_var = tk.StringVar(value="Hazır.")
        ttk.Label(main, textvariable=self.status_var, foreground="#555").pack(anchor=tk.W, pady=(6, 0))

    def _toggle_mode_fields(self) -> None:
        mode = self.openssl_mode_var.get()
        is_special = mode != "none"
        is_securecrt = mode == "securecrt"
        iv_disabled = is_special or self.iv_prepended_var.get()

        self.iv_entry.configure(state="disabled" if iv_disabled else "normal")
        self.iv_fmt_combo.configure(state="disabled" if iv_disabled else "readonly")
        self.iv_prepended_chk.configure(state="disabled" if is_special else "normal")
        self.key_fmt_combo.configure(state="disabled" if is_special else "readonly")
        self.sha256_key_chk.configure(state="disabled" if is_special else "normal")
        self.pkcs7_chk.configure(state="disabled" if is_securecrt else "normal")
        if is_securecrt:
            self.status_var.set(
                "SecureCRT V2 modu: '03:...' değerini (veya XML satırını) yapıştırın; Config Passphrase yoksa anahtarı boş bırakın."
            )

    def _load_file(self) -> None:
        path = filedialog.askopenfilename(title="Şifreli metin dosyası seç")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read().strip()
            self.cipher_text.delete("1.0", tk.END)
            self.cipher_text.insert("1.0", content)
            self.status_var.set(f"Yüklendi: {os.path.basename(path)}")
        except Exception as exc:
            messagebox.showerror("Dosya Hatası", str(exc))

    def _fill_sample(self) -> None:
        sample_key = os.urandom(32)
        sample_iv = os.urandom(16)
        sample_plain = "Merhaba! Bu metin AES-256-CBC ile şifrelendi ve başarıyla çözüldü."
        ct_b64 = encrypt_sample_aes_256_cbc(sample_plain, sample_key, sample_iv)

        self.openssl_mode_var.set("none")
        self.iv_prepended_var.set(False)
        self.sha256_key_var.set(False)
        self.pkcs7_var.set(True)
        self.cipher_fmt_var.set("base64")
        self.key_fmt_var.set("hex")
        self.iv_fmt_var.set("hex")
        self._toggle_mode_fields()

        self.cipher_text.delete("1.0", tk.END)
        self.cipher_text.insert("1.0", ct_b64)
        self.key_var.set(sample_key.hex())
        self.iv_var.set(sample_iv.hex())
        self.status_var.set("Rastgele örnek üretildi. 'Deşifre Et' butonuna basabilirsiniz.")

    def _clear_all(self) -> None:
        self.cipher_text.delete("1.0", tk.END)
        self.output_text.delete("1.0", tk.END)
        self.key_var.set("")
        self.iv_var.set("")
        self.status_var.set("Temizlendi.")

    def _copy_output(self) -> None:
        text = self.output_text.get("1.0", tk.END).rstrip("\n")
        if not text:
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_var.set("Çıktı panoya kopyalandı.")

    def _on_decrypt(self) -> None:
        try:
            plaintext_bytes = decrypt_aes_256_cbc(
                self.cipher_text.get("1.0", tk.END).strip(),
                self.key_var.get(),
                cipher_format=self.cipher_fmt_var.get(),
                key_format=self.key_fmt_var.get(),
                iv_str=self.iv_var.get(),
                iv_format=self.iv_fmt_var.get(),
                iv_prepended=self.iv_prepended_var.get(),
                hash_key_sha256=self.sha256_key_var.get(),
                openssl_mode=self.openssl_mode_var.get(),
                unpad_pkcs7=self.pkcs7_var.get(),
            )
            try:
                decoded = plaintext_bytes.decode("utf-8")
                note = f"Başarılı ({len(plaintext_bytes)} byte, UTF-8)."
            except UnicodeDecodeError:
                decoded = plaintext_bytes.hex()
                note = f"Başarılı ({len(plaintext_bytes)} byte — UTF-8 değil, Hex gösteriliyor)."

            self.output_text.delete("1.0", tk.END)
            self.output_text.insert("1.0", decoded)
            self.status_var.set(note)
        except Exception as exc:
            self.status_var.set("Hata oluştu.")
            messagebox.showerror("Deşifre Hatası", str(exc))


def run_self_test() -> None:
    """Tüm temel modları doğrular."""
    secret = "AES-256-CBC test mesajı: 1234567890!@#$"
    key = os.urandom(32)
    iv = os.urandom(16)

    # 1) Standart Base64 + Hex Key/IV
    ct_b64 = encrypt_sample_aes_256_cbc(secret, key, iv)
    res1 = decrypt_aes_256_cbc(
        ct_b64, key.hex(), cipher_format="base64", key_format="hex", iv_str=iv.hex(), iv_format="hex"
    )
    assert res1.decode("utf-8") == secret

    # 2) IV prepended + Hex ciphertext
    ct_raw = base64.b64decode(ct_b64)
    res2 = decrypt_aes_256_cbc(
        (iv + ct_raw).hex(), key.hex(), cipher_format="hex", key_format="hex", iv_prepended=True
    )
    assert res2.decode("utf-8") == secret

    # 3) SHA-256 key derivation
    passphrase = "gizli-parola"
    derived_key = hashlib.sha256(passphrase.encode("utf-8")).digest()
    ct_b64_sha = encrypt_sample_aes_256_cbc(secret, derived_key, iv)
    res3 = decrypt_aes_256_cbc(
        ct_b64_sha,
        passphrase,
        cipher_format="base64",
        key_format="utf-8",
        iv_str=base64.b64encode(iv).decode("ascii"),
        iv_format="base64",
        hash_key_sha256=True,
    )
    assert res3.decode("utf-8") == secret

    # 4) OpenSSL Salted__ PBKDF2
    salt = os.urandom(8)
    okey, oiv = derive_openssl_pbkdf2(passphrase.encode("utf-8"), salt, iterations=10000)
    oct_b64 = encrypt_sample_aes_256_cbc(secret, okey, oiv)
    salted_b64 = base64.b64encode(b"Salted__" + salt + base64.b64decode(oct_b64)).decode("ascii")
    res4 = decrypt_aes_256_cbc(salted_b64, passphrase, cipher_format="base64", openssl_mode="pbkdf2")
    assert res4.decode("utf-8") == secret

    # 5) SecureCRT 03: (Config Passphrase ile)
    scrt_ct = encrypt_sample_securecrt_v3(secret, passphrase)
    res5 = decrypt_aes_256_cbc(f'<string name="Password V2">{scrt_ct}</string>', passphrase, openssl_mode="securecrt")
    assert res5.decode("utf-8") == secret

    # 6) SecureCRT 03: (Boş Config Passphrase ile)
    scrt_empty = encrypt_sample_securecrt_v3(secret, "")
    res6 = decrypt_aes_256_cbc(scrt_empty, "", openssl_mode="securecrt")
    assert res6.decode("utf-8") == secret

    print("Tum testler basariyla gecti (6/6).")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AES-256-CBC Deşifre Uygulaması (CLI & GUI)")
    parser.add_argument("-c", "--cipher", help="Şifreli metin")
    parser.add_argument("-f", "--cipher-file", help="Şifreli metni içeren dosya yolu")
    parser.add_argument("--cipher-format", choices=["base64", "hex"], default="base64")
    parser.add_argument("-k", "--key", default="", help="Anahtar veya parola (SecureCRT'de boş bırakılabilir)")
    parser.add_argument("--key-format", choices=["utf-8", "hex", "base64"], default="utf-8")
    parser.add_argument("--iv", default="", help="16 byte IV")
    parser.add_argument("--iv-format", choices=["hex", "base64", "utf-8"], default="hex")
    parser.add_argument("--iv-prepended", action="store_true", help="İlk 16 byte IV olarak kullanılır")
    parser.add_argument("--sha256-key", action="store_true", help="Anahtarı SHA-256 ile 32 byte'a türetir")
    parser.add_argument(
        "--openssl",
        choices=["none", "pbkdf2", "md5", "securecrt"],
        default="none",
        help="Özel format modu (OpenSSL Salted__ veya SecureCRT V2)",
    )
    parser.add_argument(
        "--securecrt",
        action="store_true",
        help="SecureCRT Password V2 (02: / 03:) modu için kısayol",
    )
    parser.add_argument("--iterations", type=int, default=10000, help="PBKDF2 iterasyon sayısı")
    parser.add_argument("--no-unpad", action="store_true", help="PKCS7 unpad yapma")
    parser.add_argument("--self-test", action="store_true", help="Dahili doğrulama testlerini çalıştır")
    return parser


def main() -> int:
    if len(sys.argv) == 1:
        app = AESDecryptorApp()
        app.mainloop()
        return 0

    args = build_arg_parser().parse_args()
    if args.self_test:
        run_self_test()
        return 0

    cipher_str = args.cipher
    if args.cipher_file:
        with open(args.cipher_file, "r", encoding="utf-8") as f:
            cipher_str = f.read().strip()

    mode = "securecrt" if args.securecrt else args.openssl
    if not cipher_str or (mode != "securecrt" and not args.key):
        print("Hata: CLI modunda --cipher (veya --cipher-file) ve --key gereklidir.", file=sys.stderr)
        return 1

    try:
        plain = decrypt_aes_256_cbc(
            cipher_str,
            args.key,
            cipher_format=args.cipher_format,
            key_format=args.key_format,
            iv_str=args.iv,
            iv_format=args.iv_format,
            iv_prepended=args.iv_prepended,
            hash_key_sha256=args.sha256_key,
            openssl_mode=mode,
            pbkdf2_iterations=args.iterations,
            unpad_pkcs7=not args.no_unpad,
        )
        try:
            print(plain.decode("utf-8"))
        except UnicodeDecodeError:
            print(plain.hex())
        return 0
    except Exception as exc:
        print(f"Deşifre Hatası: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
