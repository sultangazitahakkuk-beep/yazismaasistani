# Resmi Yazışma Asistanı (Human-in-the-Loop Chrome Eklentisi)

Gelen resmi yazıları (**PDF, Word `.docx`, Excel `.xlsx`, TXT** veya tarayıcıda açık sekme/EBYS metni) analiz eden, *Resmi Yazışma Usul ve Esasları*'na uygun cevap taslağı hazırlayan, düzeltme notlarıyla revize eden ve insan onayından sonra **Word (`.docx`)** çıktısı üreten ücretsiz mimari.

## Mimari
- `backend/` → **Python + FastAPI** (Render **Web Service** ücretsiz planında çalışır, dosyaları diske kaydetmez, yalnızca RAM'de işler).
- `extension/` → **Chrome Manifest V3 Side Panel** eklentisi.
- **Yapay Zeka:** Google AI Studio (Gemini API ücretsiz katmanı).

---

## 1. Ücretsiz Gemini API Anahtarı Al
1. Google AI Studio'ya gir: `https://aistudio.google.com/`
2. **Get API key** → **Create API key** adımıyla ücretsiz anahtarını kopyala.
3. Bu anahtarı **GitHub'a kesinlikle yükleme**, yalnızca Render'a ekleyeceksin.

---

## 2. Projeyi GitHub'a Yükle
1. GitHub'da yeni bir depo (repo) oluştur.
2. Bu klasörün içindeki tüm dosyaları (`backend/`, `extension/`, `render.yaml`, `README.md`) repoya yükle.

---

## 3. Render'da Ücretsiz Web Service Kur
1. `https://render.com/` adresinde GitHub ile giriş yap.
2. **New +** → **Web Service** → GitHub deponu seç.
3. Ayarlar (otomatik tanınmazsa elle gir):
   - **Root Directory:** `backend`
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type:** `Free`
4. **Environment Variables** bölümüne ekle:
   - `GEMINI_API_KEY` = *(Google AI Studio'dan aldığın anahtar)*
   - `GEMINI_MODEL` = `gemini-2.5-flash`
   - `ALLOWED_ORIGINS` = `*`
5. **Create Web Service** butonuna bas. Yayın bitince Render'ın verdiği adresi kopyala (ör: `https://resmi-yazisma-asistani-api.onrender.com`).

---

## 4. Chrome Eklentisini Yükle
1. Chrome'da adres çubuğuna `chrome://extensions` yaz.
2. Sağ üstten **Geliştirici modu**nu aç.
3. **Paketlenmemiş öğe yükle** butonuna bas ve bu projedeki `extension` klasörünü seç.
4. Eklenti ikonuna tıklayarak Yan Paneli aç → sağ üst **⚙ Ayarlar** ikonuna bas → Render URL'ini ve kendi kurum bilgilerini kaydedip **Bağlantıyı Test Et**'e tıkla.

---

## Yerelde Test (İstersen)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # GEMINI_API_KEY değerini doldur
uvicorn main:app --reload --port 8000
```
Ayarlar bölümüne `http://localhost:8000` yazıp deneyebilirsin.
