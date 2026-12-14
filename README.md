# Une Belle Histoire — Altyazılı ve Görsel Geçişli Klip Üreticisi

Michel Fugain & Le Big Bazar - *Une Belle Histoire* şarkısı için Python ve Git iş akışıyla geliştirilmiş klip üretim aracı.

## Özellikler
- `data/sarki_plani.json` üzerinden sahne zamanlaması, görsel yolu ve altyazı satırlarını yönetme
- `Pillow` ve `MoviePy` kullanarak sahne görselleri üzerine altyazı yerleştirme ve yumuşak geçiş (`crossfade`) uygulama
- Modüler Git dal (`branch`) ve sürüm etiketi (`tag`: `v0.1.0`, `v0.2.0`, `v1.0.0`) geçmişi

## Kullanım
1. `assets/sarki.mp3` dosyasını (ve varsa sahne görsellerini) `assets/` klasörüne ekle.
2. Gerekli paketleri kur: `py -m pip install moviepy Pillow`
3. Klibi üret: `py src/klip_uretici.py`