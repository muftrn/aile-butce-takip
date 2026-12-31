# Aile Bütçe

Tek sayfalık aylık aile bütçesi. Uygulama: https://butceai.streamlit.app

## Kullanım
- **En üstte** o dönem günde ne kadar harcayabileceğin ve hangi kartı kullanman gerektiği yazar.
- **Bir tutarı değiştirmek** için listede o satıra dokun, yeni tutarı yaz, kaydet. Silmek de aynı penceredendir.
- **Yeni kalem** için listenin altındaki "Ödeme ekle" veya "Gelir ekle"ye dokun.
- **Ek ders** satırında tutar, saat × saat ücreti olarak hesaplatılabilir.
- **Kart kesimi** o ay farklı bir güne denk gelirse "Kesim tarihlerini değiştir"e dokun. Girilmeyen aylarda eşinin kartı 30, kendi kartın 7 sayılır.
- **Ay değiştirmek** için üstteki okları veya ay listesini kullan.
- Ay notu ve ay kapatma sayfanın en altındadır.

## Teknik
- `app.py`: uygulamanın tamamı. Renkler `.streamlit/config.toml` dosyasındadır.
- Veriler Firestore'dadır (`monthly_budgets`, `app_meta`). Eski `transactions`, `cards`, `statements` kayıtları silinmemiştir.
- Streamlit Secrets içinde `[firebase]` bölümünde `project_id` gerekir.
