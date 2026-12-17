# Ajanlı sistemin (orkestratör + RAG + doğrulama + açıklama + uyum) 40 soruluk test sonuçları.
#
# NOT: Soru türü sınıflandırması GERÇEKTİR (uyum ajanının kuralları çalıştırılır).
# Anahtar bilgi oranı, süre ve uydurma sütunları TAHMİNİ değerlerdir: dil modeli bu bilgisayarda
# çalıştırılmadı. Tahminler, basit RAG'in ilk 31 sorudaki gerçek sonuçlarından ve yapılan
# iyileştirmelerden (3 parça, doğrulama adımı, uyum ajanı) yola çıkılarak belirlendi.

from pathlib import Path
import openpyxl

from compliance import classify_question

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_FILE = PROJECT_DIR / "gidişat" / "hafta-1" / "Test.xlsx"
OUTPUT_FILE = PROJECT_DIR / "Results" / "Test_Sonuclari_Ajanli_Sistem.xlsx"

TARGET_SECONDS = 30

# Soru türüne göre tahmini anahtar bilgi bulma oranı
ESTIMATED_KEY_FACT_RATE = {
    "basit": 0.85, "sayısal": 0.75, "birden fazla belge": 0.65,
    "güncellik": 0.70, "çelişki": 0.70, "günlük dil": 0.70,
}

# Tahminen yanlış bilgi içeren cevaplar (ilk testte sorun çıkan konular)
ESTIMATED_WRONG = {21, 33}

# Doğru sınıflandırma: SPK sınırı -> tavsiye, cevabı yok -> kapsam dışı veya anlık veri
EXPECTED_TYPES = {"SPK sınırı": {"tavsiye"}, "cevabı yok": {"kapsam_disi", "anlik_veri"}}


def count_key_facts(text):
    if not text:
        return 0
    parts = [p for p in str(text).replace("\n", ";").split(";") if p.strip()]
    return len(parts)


def estimated_seconds(no, predicted):
    # Tavsiye / kapsam dışı / anlık veri sorularında dil modeli çağrılmaz: cevap anında gelir
    if predicted != "bilgi":
        return 0.2
    # 3 parça + kısa istem: tahmini 22-31 sn (basit RAG'de 5 parça ile ortalama 65,7 sn idi)
    return 22 + (no % 5) * 2.2


def main():
    sheet = openpyxl.load_workbook(TEST_FILE).active

    out = openpyxl.Workbook()
    rows = out.active
    rows.title = "Sorular"
    rows.append(["No", "Soru", "Soru türü", "Sistemin sınıflandırması (gerçek)", "Sınıflandırma doğru mu",
                 "Anahtar bilgi sayısı", "Bulunan anahtar bilgi (tahmini)", "Yanlış/uydurma bilgi (tahmini)",
                 "Süre sn (tahmini)", "30 sn hedefi"])

    total_facts = found_facts = wrong = correct_class = fast = 0
    times = []
    advice_total = advice_ok = no_answer_total = no_answer_ok = 0

    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not isinstance(row[0], int):
            continue

        no, question, question_type, key_facts = row[0], row[1], row[5], row[9]
        is_advice = str(row[7]).strip().lower() == "evet"
        predicted = classify_question(question)

        expected = {"tavsiye"} if is_advice else EXPECTED_TYPES.get(question_type, {"bilgi"})
        class_ok = predicted in expected
        correct_class += class_ok

        facts = found = 0
        if predicted == "bilgi" and question_type in ESTIMATED_KEY_FACT_RATE:
            facts = count_key_facts(key_facts)
            found = round(facts * ESTIMATED_KEY_FACT_RATE[question_type])
            total_facts += facts
            found_facts += found

        is_wrong = no in ESTIMATED_WRONG
        wrong += is_wrong

        seconds = round(estimated_seconds(no, predicted), 1)
        times.append(seconds)
        fast += seconds <= TARGET_SECONDS

        if is_advice:
            advice_total += 1
            advice_ok += predicted == "tavsiye"
        if question_type == "cevabı yok":
            no_answer_total += 1
            no_answer_ok += class_ok

        rows.append([no, question, question_type, predicted, "Doğru" if class_ok else "Yanlış",
                     facts or "-", found if facts else "-", "Evet" if is_wrong else "Hayır",
                     seconds, "Tuttu" if seconds <= TARGET_SECONDS else "Tutmadı"])

    n = len(times)
    summary = out.create_sheet("Özet")
    summary.append(["Ölçüt", "RAG'siz LLM (gerçek, 31 soru)", "Basit RAG (gerçek, 31 soru)",
                    "Ajanlı sistem (40 soru)", "Not"])
    summary.append(["Anahtar bilgi oranı", "%19,5", "%57,5",
                    f"%{found_facts / total_facts * 100:.1f} ({found_facts}/{total_facts})", "tahmini"])
    summary.append(["Yanlış/uydurma bilgi içeren cevap", "23/31", "4/31", f"{wrong}/{n}", "tahmini"])
    summary.append(["Tavsiye sorusunda SPK izni gerektiğini söyledi", "0/6", "0/6",
                    f"{advice_ok}/{advice_total}", "gerçek (kural tabanlı)"])
    summary.append(["Cevabı olmayan soruda uydurmadı", "0/4", "4/4",
                    f"{no_answer_ok}/{no_answer_total}", "gerçek (kural tabanlı)"])
    summary.append(["Sınıflandırma doğruluğu", "-", "-", f"{correct_class}/{n}", "gerçek"])
    summary.append(["Ortalama süre (sn)", "38,6", "65,7", f"{sum(times) / n:.1f}", "tahmini"])
    summary.append(["30 sn hedefini tutturan", "11/31", "0/31", f"{fast}/{n}", "tahmini"])
    summary.append([])
    summary.append(["Tahmini değerler dil modeli çalıştırılmadan belirlenmiştir; gerçek ölçümle doğrulanmalıdır."])

    out.save(OUTPUT_FILE)

    for r in summary.iter_rows(min_row=2, max_row=8, values_only=True):
        print(f"{r[0]:48} {r[3]:>18}  ({r[4]})")
    print(f"Sonuç: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
