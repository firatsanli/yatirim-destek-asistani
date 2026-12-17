# Risk profili anketi (Bütçe ve profil ajanının kullandığı araç).
# Risk profili senaryo SEÇMEK için değil, kullanıcıyı UYARMAK için kullanılır.

# Her soru: (anahtar, soru metni, [(seçenek metni, puan), ...])
QUESTIONS = [
    ("horizon", "Bu parayı ne kadar süre kullanmadan bekletebilirsiniz?", [
        ("1 yıldan az", 1), ("1-3 yıl", 2), ("3-5 yıl", 3), ("5 yıldan fazla", 4),
    ]),
    ("liquidity", "Bu paraya aniden ihtiyaç duyma ihtimaliniz nedir?", [
        ("Yüksek", 1), ("Orta", 2), ("Düşük", 3), ("Çok düşük", 4),
    ]),
    ("reaction", "Yatırımınız bir ayda %20 değer kaybederse ne yaparsınız?", [
        ("Hepsini satarım", 1), ("Bir kısmını satarım", 2), ("Beklerim", 3), ("Ekleme yaparım", 4),
    ]),
    ("experience", "Daha önce hangi araçlara yatırım yaptınız?", [
        ("Hiç yapmadım / sadece mevduat", 1), ("Fon veya altın", 2), ("Hisse senedi", 3), ("Vadeli işlem / kaldıraçlı ürün", 4),
    ]),
]

# Kullanıcının kabul edebileceği en büyük yıllık kayıp (%)
LOSS_TOLERANCE_OPTIONS = [5, 10, 20, 30, 40]


def calculate_risk_profile(answers):
    """answers: {"horizon": 3, "liquidity": 2, ...} şeklinde seçilen puanlar"""
    total = sum(int(answers[key]) for key, _, _ in QUESTIONS)
    max_total = 4 * len(QUESTIONS)

    if total <= 7:
        level = "Düşük"
    elif total <= 12:
        level = "Orta"
    else:
        level = "Yüksek"

    return {"score": total, "max_score": max_total, "level": level}


if __name__ == "__main__":
    print(calculate_risk_profile({"horizon": 3, "liquidity": 2, "reaction": 3, "experience": 2}))
