## Prerequisites

- Python 3.9+
- PostgreSQL 12plus

## Setup

### 1. Clone Repository

```bash
git clone <repository-url>
cd flask-project 
```

### 2. Buat Virtual Environment 

```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# atau
venv\Scripts\activate     # Window
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Setup Database PostgreSQL

```bash
# Login ke PostgreSQL
psql -U postgres

# Buat database baru
CREATE DATABASE turbines;

# Keluar
\q
```

### 5. Konfigurasi Environment Variables

Copy file `.env.example` ke `.env`:

```bash
cp .env.example .env
```

Edit file `.env` dengan kredensial PostgreSQL Anda:

```env
PORT=5000
HOST=0.0.0.0
DEBUG=True
DB_HOST=localhost
DB_PORT=5432
DB_NAME=turbines
DB_USER=postgres
DB_PASSWORD=your_password
```

### 6. Konfigurasi Notifikasi Interview

Notifikasi email dikirim melalui SMTP. Isi `SMTP_HOST`, `SMTP_PORT`,
`SMTP_USERNAME`, `SMTP_PASSWORD`, dan `SMTP_FROM_EMAIL` pada `.env`.
Untuk Gmail, aktifkan 2-Step Verification lalu buat App Password dari halaman
Google Account. Gunakan konfigurasi berikut dan ganti alamat serta App Password
dengan milik akun pengirim:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=alamat-pengirim@gmail.com
SMTP_PASSWORD=app-password-google
SMTP_FROM_EMAIL=alamat-pengirim@gmail.com
SMTP_USE_TLS=true
SMTP_USE_SSL=false
```

Jangan gunakan password login Google biasa sebagai `SMTP_PASSWORD`.

Notifikasi WhatsApp menggunakan WhatsApp Business Cloud API. Isi
`WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, dan `WHATSAPP_API_VERSION`.
Buat dan setujui template berbahasa Indonesia sesuai nilai
`WHATSAPP_TEMPLATE_NAME` dan `WHATSAPP_TEMPLATE_LANGUAGE`. Template harus punya
dua placeholder body: nama peserta (`{{1}}`) dan detail pembaruan (`{{2}}`).
Nomor tanpa kode negara memakai `WHATSAPP_DEFAULT_COUNTRY_CODE` (default `62`).
Untuk uji coba, ikuti panduan resmi [WhatsApp Cloud API Get Started](https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started.md/);
mode test Meta hanya dapat mengirim ke nomor penerima yang sudah didaftarkan
sebagai test recipient. Gunakan versi Graph API yang tersedia di aplikasi Meta
Anda, bukan teks placeholder.

Peserta harus menyetujui notifikasi WhatsApp saat mendaftar atau mengaktifkannya
dari dashboard. Tanpa persetujuan tersebut, WhatsApp tidak dikirimi pesan.
Perubahan jadwal interview, status pipeline, dan hasil seleksi akan mengirim
pembaruan melalui kanal yang sudah dikonfigurasi. Hasil pengiriman ditampilkan
kepada admin; konfigurasi provider yang belum lengkap atau kegagalan kirim tidak
membatalkan perubahan data. Perubahan yang dilakukan sebelum provider aktif tidak
masuk antrean; ubah jadwal atau status lagi setelah konfigurasi untuk mengirim
pembaruan tersebut.

Jalankan migrasi database pada langkah Migration setelah menyimpan konfigurasi.

### 7. Jalankan Aplikasi

```bash
python3 app.py / python app.py
```

```bash
flask shell
```

### 8. Migration

```bash
flask db upgrade
```

or

```bash
flask db migrate -m ""
```

### 9. Membuat akun Admin

Akun Admin dibuat secara manual dari terminal backend, bukan melalui signup publik
atau menu HR. Jalankan command berikut untuk setiap akun. Email dan password
diminta secara interaktif; password tidak ditampilkan atau disimpan dalam command:

```bash
flask --app app:create_app create-admin maritimpreneur
flask --app app:create_app create-admin sammysatya
```

Jalankan command dengan environment database backend yang benar. Command ini hanya
membuat akun baru dan tidak mengubah akun yang username atau email-nya sudah ada.
