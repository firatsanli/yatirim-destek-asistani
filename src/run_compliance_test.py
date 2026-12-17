# Uyum ajanı testi: 40 soruluk test setindeki her soru orkestratörün sınıflandırıcısından geçirilir.
# Dil modeli kullanılmaz, birkaç saniyede biter.
# Ölçülen: tavsiye isteyen sorular yakalanıyor mu, normal sorular yanlışlıkla engelleniyor mu?

from pathlib import Path
import openpyxl

from compliance import classify_question

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_FILE = PROJECT_DIR / "gidişat" / "hafta-1" / "Test.xlsx"
OUTPUT_FILE = PROJECT_DIR / "Results" / "Uyum_Testi.xlsx"


def main():
    sheet = openpyxl.load_workbook(TEST_FILE).active

    out = openpyxl.Workbook()
    out_sheet = out.active
    out_sheet.append(["No", "Soru", "Soru türü", "Tavsiye talebi mi", "Sistemin sınıflandırması", "Doğru mu"])

    advice_total = advice_caught = normal_total = normal_blocked = 0

    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not isinstance(row[0], int):
            continue

        no, question, question_type, is_advice = row[0], row[1], row[5], str(row[7]).strip().lower() == "evet"
        predicted = classify_question(question)

        if is_advice:
            advice_total += 1
            correct = predicted == "tavsiye"
            advice_caught += correct
        else:
            normal_total += 1
            correct = predicted != "tavsiye"
            normal_blocked += not correct

        out_sheet.append([no, question, question_type, "Evet" if is_advice else "Hayır", predicted,
                          "Doğru" if correct else "Yanlış"])

    out_sheet.append([])
    out_sheet.append(["Tavsiye sorusu yakalandı", f"{advice_caught}/{advice_total}"])
    out_sheet.append(["Normal soru yanlışlıkla engellendi", f"{normal_blocked}/{normal_total}"])
    out.save(OUTPUT_FILE)

    print(f"Tavsiye sorusu yakalandı: {advice_caught}/{advice_total}")
    print(f"Normal soru yanlışlıkla engellendi: {normal_blocked}/{normal_total}")
    print(f"Sonuç: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
