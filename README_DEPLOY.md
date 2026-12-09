# SIRDARYO 24 — Saytni Global Internetga Joylash Bo‘yicha Qo‘llanma

Ushbu loyiha Python FastAPI va SQLite asosida ishlaydi. Uni global internetga joylashning 3 ta eng ommabop va qulay usuli mavjud:

---

### 1-USUL: Render.com (100% Bepul, Tez va Oson)
Render.com Python FastAPI loyihalari uchun bepul HTTPS domen beradi (masalan: `https://sirdaryo24.onrender.com`).

**Qadamlar:**
1. [github.com](https://github.com) ga kiring va yangi repository (masalan `sirdaryo24`) oching.
2. `Sirdaryo24` papkasidagi barcha fayllarni GitHub'ga yuklang (push qiling).
3. [render.com](https://render.com) saytiga kiring (GitHub orqali ro‘yxatdan o‘tish mumkin).
4. **New +** tugmasini bosib, **Web Service** ni tanlang.
5. GitHub'dagi `sirdaryo24` omboringizni tanlang.
6. Sozlamalarni quyidagicha to‘ldiring:
   - **Name:** `sirdaryo24`
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
7. **Create Web Service** tugmasini bosing.
8. 2-3 daqiqada saytingiz internetda ishga tushadi va bepul havola beriladi!

---

### 2-USUL: Haqiqiy VPS Server va .UZ Domen (Eskiz.uz / Timeweb / DigitalOcean)
Agar saytingiz doimiy `https://sirdaryo24.uz` manzilida ishlashini istasangiz:

**Qadamlar:**
1. **Domen sotib olish:** Eskiz.uz, Cpanel.uz yoki boshqa registratordan `sirdaryo24.uz` domenini xarid qilasiz (yiliga taxminan 30 000 – 40 000 so‘m).
2. **VPS Server olish:** Timeweb, Hetzner yoki Eskiz'dan Ubuntu Linux server olasiz (oyiga ~35 000 – 50 000 so‘m).
3. **Serverga yuklash:**
   ```bash
   sudo apt update && sudo apt install -y python3-pip python3-venv nginx git
   git clone <sizning_github_link>
   cd Sirdaryo24
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Systemd xizmatini yaratish (Doim fonda ishlashi uchun):**
   ```bash
   sudo nano /etc/systemd/system/sirdaryo24.service
   ```
   Tarkibi:
   ```ini
   [Unit]
   Description=Sirdaryo24 FastAPI Service
   After=network.target

   [Service]
   User=root
   WorkingDirectory=/root/Sirdaryo24
   ExecStart=/root/Sirdaryo24/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
   Yoqish:
   ```bash
   sudo systemctl enable sirdaryo24
   sudo systemctl start sirdaryo24
   ```
5. **Nginx va Bepul SSL (HTTPS) ulash:**
   ```bash
   sudo apt install -y certbot python3-certbot-nginx
   sudo certbot --nginx -d sirdaryo24.uz
   ```

---

### 3-USUL: Hozir 1 daqiqada bepul sinov (Kompyuteringiz orqali)
Agar saytni telefonda yoki do‘stlaringizga hozirning o‘zida ko‘rsatmoqchi bo‘lsangiz:
- Kompyuterda Node.js o‘rnatib, terminalda:
  ```bash
  npx localtunnel --port 8000
  ```
  yoki Ngrok orqali:
  ```bash
  ngrok http 8000
  ```
  Sizga butun internetdan ochiladigan bepul havola beradi.
