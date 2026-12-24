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

### 6. Jalankan Aplikasi

```bash
python3 app.py / python app.py
```

```bash
flask shell
```

### 7. Migration

```bash
flask db upgrade
```

or

```bash
flask db migrate -m ""
```

### 8. Membuat akun Admin

Akun Admin dibuat secara manual dari terminal backend, bukan melalui signup publik
atau menu HR. Jalankan command berikut untuk setiap akun. Email dan password
diminta secara interaktif; password tidak ditampilkan atau disimpan dalam command:

```bash
flask --app app:create_app create-admin maritimpreneur
flask --app app:create_app create-admin sammysatya
```

Jalankan command dengan environment database backend yang benar. Command ini hanya
membuat akun baru dan tidak mengubah akun yang username atau email-nya sudah ada.
