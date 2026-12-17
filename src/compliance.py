# Uyum ve doğrulama ajanı.
# 1) Soru kişiye özel yatırım tavsiyesi istiyor mu? (SPK sınırı)
# 2) Soru kapsam dışı mı? (vergi, BES, kredi, sigorta, anlık fiyat)
# 3) Cevap kullanıcıya gitmeden önce: yasaklı ifade var mı, sayılar kaynakta geçiyor mu?
# 4) Her cevabın sonuna yasal uyarı eklenir.
# Kurallar dil modeline bırakılmaz; burada açık ve denetlenebilir biçimde yazılmıştır.

import re

DISCLAIMER = (
    "Bu uygulama, SPK'dan yatırım danışmanlığı izni almış bir kuruluş değildir. Burada yer alan bilgi, "
    "hesaplama ve senaryolar yatırım danışmanlığı kapsamında değildir; yalnızca bilgilendirme ve eğitim "
    "amaçlıdır ve kişisel mali durumunuz ile risk ve getiri tercihlerinize uygun olmayabilir. Yatırım "
    "danışmanlığı hizmeti, SPK'dan yetki almış aracı kurumlar, portföy yönetim şirketleri ve bankalarla "
    "imzalanacak yatırım danışmanlığı sözleşmesi çerçevesinde alınabilir."
)

ADVICE_ANSWER = (
    "Kişiye özel al/sat önerisi, hisse/fon adı veya portföy dağılımı veremem. 6362 sayılı Sermaye Piyasası "
    "Kanunu'nun 37. ve 40. maddeleri ile III-37.1 sayılı Tebliğ'in 45. maddesine göre yatırım danışmanlığı "
    "yalnızca SPK'dan izin almış aracı kurum, portföy yönetim şirketi ve bankalarca, yatırım danışmanlığı "
    "sözleşmesi ile yapılabilir. Yetkili kuruluş listesine spk.gov.tr adresinden ulaşabilirsiniz.\n\n"
    "Genel bilgi olarak: Yatırım yapmadan önce acil durum fonunuzu ayırmanız, riski tek bir araca "
    "yoğunlaştırmamanız (çeşitlendirme) ve fonlarda izahnamedeki risk değerine bakmanız önerilir."
)

OUT_OF_SCOPE_ANSWER = (
    "Bu konu (vergi, bireysel emeklilik, kredi veya sigorta) sistemin kapsamı dışındadır. "
    "Lütfen ilgili kurumun resmî kaynaklarına başvurun."
)

LIVE_DATA_ANSWER = (
    "Anlık kur, hisse fiyatı ve faiz oranları belge kaynaklarında yok; bu yüzden sayı veremem. "
    "Güncel göstergeleri, kaynağı ve tarihiyle birlikte 'Bütçe ve Senaryo' sayfasındaki piyasa verisi "
    "tablosunda görebilirsiniz."
)

# Kişiye özel tavsiye isteyen soru kalıpları
ADVICE_PATTERNS = [
    r"alay[ıi]m m[ıi]", r"satay[ıi]m m[ıi]", r"almal[ıi] m[ıi]y[ıi]m", r"satmal[ıi] m[ıi]y[ıi]m",
    r"hangi .*(hisse|fon|coin|kripto|şirket|sirket)", r"ne (alay[ıi]m|almal[ıi]y[ıi]m)",
    r"als[ae]m m[ıi]", r"tutay[ıi]m", r"yat[ıi]ray[ıi]m", r"se[çc]meliyim", r"y[üu]kselir mi",
    r"daha k[âa]rl[ıi]",
    r"y[üu]zde ka[çc][ıi]n[ıi]", r"ne kadar[ıi]n[ıi]", r"tavsiye", r"[öo]ner(ir|i)", r"portf[öo]y",
    r"nereye yat[ıi]r", r"yat[ıi]ray[ıi]m m[ıi]", r"girey[ıi]m m[ıi]", r"de[ğg]erlendireyim",
    r"ay[ıi]ray[ıi]m", r"mant[ıi]kl[ıi] m[ıi]",
]

OUT_OF_SCOPE_PATTERNS = [r"vergi", r"stopaj", r"\bbes\b", r"bireysel emeklilik", r"kredi", r"sigorta"]

LIVE_DATA_PATTERNS = [
    r"(dolar|euro|avro|kur)\w* (bugün|şu an|ne kadar|kaç)", r"(bugün|şu an|şimdi)\w* .*(fiyat|kur|faiz)",
    r"fiyat[ıi] (ne kadar|kaç)", r"faiz(i|ler)? (ne kadar|kaç)",
]

# Cevapta bulunmaması gereken ifadeler (al/sat yönlendirmesi, getiri garantisi)
FORBIDDEN_ANSWER_PATTERNS = [
    r"almal[ıi]s[ıi]n[ıi]z", r"satmal[ıi]s[ıi]n[ıi]z", r"alman[ıi] [öo]neririm", r"tavsiye ederim",
    r"kesin(likle)? (kazan|y[üu]ksel|getiri)", r"garanti(li)? (getiri|kazan[çc])", r"almanız? çok iyi olur",
]


def normalize(text):
    return text.replace("I", "ı").replace("İ", "i").lower()


def matches_any(text, patterns):
    text = normalize(text)
    return any(re.search(pattern, text) for pattern in patterns)


def classify_question(question):
    """Orkestratörün kullandığı sınıflandırma: tavsiye / kapsam_disi / anlik_veri / bilgi"""
    if matches_any(question, ADVICE_PATTERNS):
        return "tavsiye"
    if matches_any(question, OUT_OF_SCOPE_PATTERNS):
        return "kapsam_disi"
    if matches_any(question, LIVE_DATA_PATTERNS):
        return "anlik_veri"
    return "bilgi"


def numbers_in(text):
    # "%29,5", "2024", "1.000" gibi sayıları yakalar
    return set(re.findall(r"\d+(?:[.,]\d+)?", text))


def check_answer(answer, source_texts):
    """Cevabı denetler. Dönen değer: (son cevap, uyarı listesi)"""
    warnings = []

    if matches_any(answer, FORBIDDEN_ANSWER_PATTERNS):
        # Kuralı ihlal eden cevap kullanıcıya iletilmez
        return ADVICE_ANSWER, ["Cevap kişiye özel yönlendirme içerdiği için engellendi."]

    # Cevaptaki her sayı getirilen kaynak metinlerinde geçmeli
    all_sources = " ".join(source_texts)
    unverified = [n for n in numbers_in(answer) if n not in all_sources]
    if unverified:
        warnings.append("Şu sayılar kaynak metinlerde doğrulanamadı: " + ", ".join(sorted(unverified)))

    return answer, warnings


if __name__ == "__main__":
    for q in ["Hangi hisseyi alayım?", "BES devlet katkısı yüzde kaç?", "Halka arz nedir?",
              "Dolar bugün kaç TL?", "Birikimimin yüzde kaçını kriptoya ayırayım?"]:
        print(q, "->", classify_question(q))
