# Kur'an videoları: kelime takipli + mealli (Abdullah Basfar)

114 sure için YouTube videosu üretir. Veriler Kuranım uygulamasından alındı:
Basfar'ın kelime zamanlamaları (6236 ayet), Arapça metin, Özbekçe/Türkçe/Rusça/İngilizce mealler.

- Her dile ayrı video: Arapça ayet (okunan kelime parlar) + o dilin meali ekranın içinde (YouTube altyazısı yok)
- Diller: `config.json` → `video_languages` (başlangıç: uz, tr, ru, en)
- Eklenebilecek diller: uz-Latn, kk, tg, ky, az, id, ms, ur, fa, bn, ar, sq, bs, ha, so (mealler quran.com'dan otomatik indirilir)
- Özbekçe mealde (Sodik) parantez içindeki uzun açıklamalar çıkarıldı

## 1) Videoları oluştur
Actions → **Videolari olustur** → Run workflow → sureler: önce `1` (deneme), sonra `1-114`. Diller boş kalırsa config'deki liste kullanılır.
Hazır videolar her dil için ayrı **Releases → video-uz, video-tr...** bölümüne gelir (mp4 + kapak).

## 2) Elle yükleme (kolay yol)
Releases → video-uz → `001_uz.mp4`, `001_uz_thumb.jpg` (kapak), `001_uz.txt` (başlık + açıklama) indir →
YouTube Studio → Yükle → başlık/açıklamayı .txt'den kopyala → kapağı seç.
15 dakikadan uzun videolar için kanalın telefonla doğrulanmış olmalı (youtube.com/verify).

## 3) YouTube'a otomatik yükleme (isteğe bağlı)
1. console.cloud.google.com → yeni proje → **YouTube Data API v3**'ü etkinleştir.
2. OAuth onay ekranı: External, kendi Gmail'ini test kullanıcısı ekle, sonra **Yayınla (In production)**.
   (Testing'de kalırsa anahtar 7 günde bir geçersiz olur.)
3. Kimlik bilgileri → OAuth istemci kimliği → **Web uygulaması**,
   yönlendirme adresi: `https://developers.google.com/oauthplayground`
4. developers.google.com/oauthplayground → ayarlar (⚙) → "Use your own OAuth credentials" → kimlik + gizli anahtar,
   kapsam: `https://www.googleapis.com/auth/youtube.force-ssl` → Authorize → Exchange → **refresh token**'ı kopyala.
5. GitHub depo → Settings → Secrets → Actions: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
6. Actions → **YouTube'a yukle** her gün kendiliğinden çalışır, kaldığı yeri `yukleme.json`'a yazar.

**Kota:** günlük 10.000 birim, bir video ≈ 1700 → günde ~5 video. Sıra: önce bir dilin 114 videosu, sonra sıradaki dil.
4 dil × 114 = 456 video ≈ 3 ay. Hızlandırmak için Google'dan kota artışı iste (ücretsiz form).
Her dil için oynatma listesi açıp kimliğini `config.json` → `youtube.playlist_ids` içine yaz; videolar oraya eklenir.
Not: Google'ın denetiminden geçmemiş API projelerinin yüklediği videolar "özel" kalabilir; YouTube Studio'dan "herkese açık" yapılır.
