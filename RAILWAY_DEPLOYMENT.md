# 🚀 Railway Deployment Guide - Kahve Falı AI Backend

## 📋 Hazırlık (Tamamlandı ✅)

Backend dosyaları Railway deployment için hazırlandı:
- ✅ `requirements.txt` - Production dependencies
- ✅ `railway.json` - Railway configuration
- ✅ `runtime.txt` - Python 3.11
- ✅ `Procfile` - Start command
- ✅ `.env.example` - Environment variables template

---

## 🔧 ADIM 1: Railway Hesabı Oluşturun

1. **Railway'e Gidin:** https://railway.app/
2. **Sign Up:** GitHub hesabınızla giriş yapın
3. **New Project** → "Empty Project" seçin

---

## 🗄️ ADIM 2: MongoDB Ekleyin

**Seçenek A: Railway MongoDB Plugin (Önerilen - Kolay)**
1. Railway Dashboard → "New" → "Database" → "MongoDB"
2. Otomatik olarak `MONGO_URL` env variable oluşur
3. Hiçbir şey yapmanıza gerek yok ✅

**Seçenek B: MongoDB Atlas (Ücretsiz, Dış Servis)**
1. https://cloud.mongodb.com/ → Create free account
2. Create Cluster (Free M0)
3. Database Access → Add User (username/password kaydet)
4. Network Access → Allow access from anywhere (0.0.0.0/0)
5. Connect → "Connect your application" → Connection string kopyala
6. Connection string'i not edin

---

## 📦 ADIM 3: Backend'i Railway'e Deploy Edin

### 3.1 GitHub Repository Oluşturun

```bash
# Backend klasörünü Git repo yapın
cd /app/backend

# Git init (eğer yoksa)
git init

# Dosyaları ekle
git add .
git commit -m "Initial commit - Kahve Fali AI Backend"

# GitHub'a push edin (kendi repo'nuza)
git remote add origin https://github.com/KULLANICI_ADINIZ/kahve-fali-backend.git
git branch -M main
git push -u origin main
```

### 3.2 Railway'de Deploy

1. **Railway Dashboard** → "New Project"
2. **"Deploy from GitHub repo"** seçin
3. Repository'nizi seçin
4. **Railway otomatik deploy eder** 🚀

---

## ⚙️ ADIM 4: Environment Variables Ekleyin

Railway Dashboard → Project → "Variables" sekmesi:

```bash
# ZORUNLU
GEMINI_API_KEY=AIzaSyDyMefzqfSsy-Btphimb3Bw8yeLQDVsTjU
DB_NAME=kahve_fali_db

# MongoDB (Otomatik oluşur Railway MongoDB kullanırsanız)
# Manuel ekleyin MongoDB Atlas kullanıyorsanız:
MONGO_URL=mongodb+srv://username:password@cluster.mongodb.net/
```

**Not:** Railway MongoDB plugin kullanıyorsanız `MONGO_URL` otomatik oluşur.

---

## 🌐 ADIM 5: Production URL'yi Alın

1. Deploy bittikten sonra **"Settings"** → **"Generate Domain"**
2. Railway size URL verir:
   ```
   https://kahve-fali-ai-production.up.railway.app
   ```
3. Bu URL'yi kopyalayın! 📋

---

## 🎯 ADIM 6: Frontend'i Production URL ile Güncelleyin

### 6.1 Frontend .env Güncelle

```bash
cd /app/frontend

# .env dosyasını düzenle
EXPO_PUBLIC_BACKEND_URL=https://kahve-fali-ai-production.up.railway.app
```

### 6.2 Version Code Artır

`/app/frontend/app.json`:
```json
"versionCode": 4
```

---

## 📱 ADIM 7: Production APK Build

```bash
cd /app/frontend

# Cache temizle ve build al
eas build --platform android --profile production --clear-cache

# Build bitince APK indir ve test et
```

---

## ✅ Test & Doğrulama

### Backend Test

```bash
# Health check
curl https://YOUR-RAILWAY-URL.railway.app/api/

# Response:
# {"message":"Kahve Falı AI - Backend API","version":"1.0.0","status":"healthy"}
```

### Mobile App Test

1. Yeni APK'yı telefona yükle
2. Fotoğraf yükle
3. Fal bak
4. ✅ Emergent uyusa bile çalışacak!

---

## 💰 Maliyet

**Railway:**
- $5/ay ücretsiz kredi
- Starter plan: $5/ay (daha fazla kaynak)
- Hobby: $20/ay (production için ideal)

**MongoDB Atlas:**
- M0 Cluster: Ücretsiz (512MB)
- M10: $9/ay (production için)

---

## 🎉 Sonuç

Deploy sonrası:
- ✅ Backend 7/24 çalışır
- ✅ Emergent'e bağımlılık YOK
- ✅ Production-ready
- ✅ Auto-scaling
- ✅ HTTPS otomatik

---

## 🆘 Sorun Giderme

**Deploy başarısız olursa:**
- Railway logs kontrol edin
- Environment variables doğru mu?
- MongoDB bağlantısı çalışıyor mu?

**App bağlanamıyorsa:**
- EXPO_PUBLIC_BACKEND_URL doğru mu?
- Railway service running mi?
- /api prefix var mı URL'de?

---

**Başarılı deploy sonrası bu dosyayı kendi repo'nuzda tutun!**
