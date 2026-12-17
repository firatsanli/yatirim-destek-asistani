# Senaryo hesaplama modülü (Senaryo ajanının kullandığı araç).
# Her kullanıcı için AYNI yöntemle üç örnek senaryo hesaplanır.
# Senaryolardan hiçbiri kullanıcı için "en uygun" olarak seçilmez.
#
# Varlık sınıflarının yıllık beklenen getiri, oynaklık ve en kötü yıl kaybı değerleri TAHMİNİ/temsili
# varsayımlardır (geçmiş yılların kabaca ortalaması). Getiri garantisi değildir.

ASSET_ASSUMPTIONS = {
    # varlık sınıfı: (yıllık beklenen getiri, yıllık oynaklık, en kötü yıldaki kayıp)
    "Mevduat / para piyasası fonu": (0.30, 0.02, 0.00),
    "Devlet tahvili / borçlanma araçları fonu": (0.32, 0.08, -0.10),
    "Altın": (0.35, 0.20, -0.20),
    "Hisse senedi (BIST endeksi)": (0.45, 0.32, -0.40),
}

SCENARIOS = {
    "Düşük riskli": {
        "Mevduat / para piyasası fonu": 0.70,
        "Devlet tahvili / borçlanma araçları fonu": 0.20,
        "Altın": 0.10,
        "Hisse senedi (BIST endeksi)": 0.00,
    },
    "Orta riskli": {
        "Mevduat / para piyasası fonu": 0.35,
        "Devlet tahvili / borçlanma araçları fonu": 0.25,
        "Altın": 0.20,
        "Hisse senedi (BIST endeksi)": 0.20,
    },
    "Yüksek riskli": {
        "Mevduat / para piyasası fonu": 0.10,
        "Devlet tahvili / borçlanma araçları fonu": 0.10,
        "Altın": 0.25,
        "Hisse senedi (BIST endeksi)": 0.55,
    },
}

# İyi durum: beklenen getiriden 1,65 standart sapma yukarısı (yaklaşık %5 olasılık)
GOOD_CASE_Z = 1.65


def calculate_scenario(weights, amount):
    expected = sum(w * ASSET_ASSUMPTIONS[a][0] for a, w in weights.items())

    # Basitleştirme: varlıklar arası korelasyon 0 kabul edildi
    volatility = sum((w * ASSET_ASSUMPTIONS[a][1]) ** 2 for a, w in weights.items()) ** 0.5

    # Kötü durum (stres testi): her varlık aynı anda en kötü yılını yaşarsa
    bad_return = sum(w * ASSET_ASSUMPTIONS[a][2] for a, w in weights.items())
    good_return = expected + GOOD_CASE_Z * volatility

    return {
        "weights": weights,
        "expected_return": expected,
        "volatility": volatility,
        "bad_return": bad_return,
        "good_return": good_return,
        "expected_value": amount * (1 + expected),
        "bad_value": amount * (1 + bad_return),
        "good_value": amount * (1 + good_return),
    }


def calculate_all_scenarios(amount, loss_tolerance_percent, inflation_percent=None):
    results = {}

    for name, weights in SCENARIOS.items():
        result = calculate_scenario(weights, amount)

        # Kötü durumdaki NOMİNAL kayıp kullanıcının kayıp toleransını aşıyor mu?
        possible_loss_percent = max(-result["bad_return"] * 100, 0)
        result["possible_loss_percent"] = possible_loss_percent
        result["exceeds_tolerance"] = possible_loss_percent > loss_tolerance_percent

        # Enflasyon verisi varsa reel (enflasyondan arındırılmış) beklenen getiri
        if inflation_percent is not None:
            inflation = inflation_percent / 100
            result["real_expected_return"] = (1 + result["expected_return"]) / (1 + inflation) - 1

        results[name] = result

    return results


if __name__ == "__main__":
    for name, r in calculate_all_scenarios(100000, 10, 31.1).items():
        print(name, f"beklenen %{r['expected_return']*100:.1f}", f"kötü %{r['bad_return']*100:.1f}",
              "tolerans aşıldı" if r["exceeds_tolerance"] else "")
