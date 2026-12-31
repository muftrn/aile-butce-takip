# Aile Bütçe

Tek sayfalık aylık aile bütçesi. Uygulama: https://butceai.streamlit.app

## Kullanım
- **En üstte** o dönem günde ne kadar harcayabileceğin ve hangi kartı kullanman gerektiği yazar.
- **Bir tutarı değiştirmek** için listede o satıra dokun, yeni tutarı yaz, kaydet. Silmek de aynı penceredendir.
- **Yeni kalem** için listenin altındaki "Ödeme ekle" veya "Gelir ekle"ye dokun.
- **Ek ders** satırına dokunup o ay yapılan saati yaz; zamlı ücretle çarpılır, vergisi düşülür. Ek ders, yapıldığı aydan sonraki ayın geliridir.
- **Maaş** 2027 ayları için kendiliğinden hesaplanır. Zam oranları sayfanın altındadır. Elle yazılan tutarlar "(elle)" diye görünür.
- **Kart kesimi** o ay farklı bir güne denk gelirse "Kesim tarihlerini değiştir"e dokun. Girilmeyen aylarda eşinin kartı 30, kendi kartın 7 sayılır.
- **Ay değiştirmek** için üstteki okları veya ay listesini kullan.
- Ay notu ve ay kapatma sayfanın en altındadır.

## Teknik
- `app.py`: uygulama. `maas.py`: 2027 net maaş ve ek ders hesabı (vergi dilimleri ve bordro değerleri burada). Renkler `.streamlit/config.toml` dosyasındadır.
- Veriler Firestore'dadır (`monthly_budgets`, `app_meta`). Eski `transactions`, `cards`, `statements` kayıtları silinmemiştir.
- Streamlit Secrets içinde `[firebase]` bölümünde `project_id` gerekir.
