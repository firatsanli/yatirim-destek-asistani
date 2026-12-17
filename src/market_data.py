# Piyasa verisi ajanı.
# Döviz kurlarını TCMB'nin herkese açık günlük kur dosyasından (today.xml) çeker.
# Her değer kaynak adı ve zaman damgasıyla döner. İnternet yoksa veya veri alınamazsa
# değer TAHMİN EDİLMEZ; örnek veri kullanılır ve açıkça "güncel değil" diye işaretlenir.

from datetime import datetime
import xml.etree.ElementTree as ET
import requests

TCMB_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"

# Veri bu kadar günden eskiyse "güncel değil" uyarısı verilir
MAX_AGE_DAYS = 3

# Bağlantı yoksa gösterilecek örnek (temsili) değerler. Gerçek veri DEĞİLDİR.
SAMPLE_DATA = {
    "date": "2026-12-01",
    "values": {
        "USD/TRY": 43.10,
        "EUR/TRY": 49.80,
        "Gram altın (TL)": 5650.00,
        "BIST 100": 11250.00,
        "TÜFE yıllık (%)": 31.1,
        "TCMB politika faizi (%)": 38.0,
    },
}


def fetch_tcmb_rates():
    response = requests.get(TCMB_URL, timeout=5)
    response.raise_for_status()

    root = ET.fromstring(response.content)
    date = datetime.strptime(root.attrib["Date"], "%m/%d/%Y")

    rates = {}
    for currency in root.findall("Currency"):
        code = currency.attrib.get("CurrencyCode")
        if code in ("USD", "EUR", "GBP"):
            rates[f"{code}/TRY"] = float(currency.find("ForexSelling").text)

    return rates, date


def get_market_data():
    """Her gösterge için: ad, değer, kaynak, tarih ve güncel olup olmadığı."""
    items = []

    try:
        rates, date = fetch_tcmb_rates()
        is_fresh = (datetime.now() - date).days <= MAX_AGE_DAYS
        for name, value in rates.items():
            items.append({
                "name": name,
                "value": value,
                "source": "TCMB gösterge kurları (döviz satış)",
                "date": date.strftime("%d.%m.%Y"),
                "fresh": is_fresh,
            })
    except Exception:
        # Veri alınamadı: uydurma yok, örnek veri açıkça etiketlenir
        pass

    fetched_names = {item["name"] for item in items}
    for name, value in SAMPLE_DATA["values"].items():
        if name in fetched_names:
            continue
        items.append({
            "name": name,
            "value": value,
            "source": "Örnek veri (canlı veri sağlayıcısı bağlı değil)",
            "date": SAMPLE_DATA["date"],
            "fresh": False,
        })

    return items


if __name__ == "__main__":
    for item in get_market_data():
        status = "güncel" if item["fresh"] else "GÜNCEL DEĞİL"
        print(f"{item['name']:25} {item['value']:>10}  {item['source']} ({item['date']}, {status})")
