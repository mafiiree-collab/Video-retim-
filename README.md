# Claude Köprüsü (Gravity Manager)

Claude, telefondaki dosyalara GitHub üzerinden ulaşır:

1. Claude, `kopru` dalına `komutlar/ID.json` dosyası yazar (ID: `20261209-153000-listele` gibi, sıralanabilir).
2. Gravity Manager (Ayarlar → Claude Köprüsü) bu klasörü 20 saniyede bir ya da "Şimdi eşitle" ile kontrol eder.
3. Komutu telefonda uygular, sonucu `sonuclar/ID.json` olarak yazar.
4. `sil` içeren komutlar telefonda **onaylanmadan** çalışmaz.

Yollar dahili depolamaya göredir (`Download/x.zip` = `/storage/emulated/0/Download/x.zip`).
Bir dosyada tek komut (nesne) ya da komut listesi (dizi) olabilir.

| islem | alanlar | ne yapar |
|---|---|---|
| `listele` | `yol` (vars. Download), `derin`, `gizli` | dosya listesi: ad, tür, boyut, tarih |
| `ara` | `yol`, `desen` (`*.pdf` ya da parça) | ada göre arama |
| `bilgi` | `yol` | boyut, tarih, dosya sayısı |
| `adlandir` | `yol`, `yeni_ad` | ad değiştirir |
| `tasi` | `yol`, `hedef` (klasör ya da tam yol) | taşır |
| `kopyala` | `yol`, `hedef` | kopyalar |
| `klasor` | `yol` | klasör açar |
| `sil` | `yol` | **onaydan sonra** siler |
| `zip_ac` | `yol`, `hedef`?, `sifre`? | zip / 7z / tar / tar.gz açar |
| `zipla` | `yol` ya da `yollar`, `hedef`?, `uzerine_yaz`? | zip yapar |
| `gonder` | `yol`, `ad`? | telefondaki dosyayı depoda `dosyalar/` içine yükler (en çok 25 MB) |
| `indir` | `kaynak` (depo yolu), `hedef` (vars. `Download/`) | depodaki dosyayı telefona yazar |

Örnek:

```json
[
  {"islem": "listele", "yol": "Download"},
  {"islem": "zip_ac", "yol": "Download/proje.zip"},
  {"islem": "adlandir", "yol": "Download/IMG_001.jpg", "yeni_ad": "fatura.jpg"}
]
```

Sonuç: `{"id", "zaman", "cihaz", "sonuclar": [{"islem", "durum": "tamam|hata|reddedildi", "mesaj"?, ...}]}`
