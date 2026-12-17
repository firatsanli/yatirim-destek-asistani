from pathlib import Path
import re
import unicodedata

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "Data" / "Processed"
OUTPUT_DIR = PROJECT_DIR / "Data" / "Cleaned"

# Borsa İstanbul broşüründe "ff" ve "fl" tek karakter (bitişik harf) olarak çıkıyor:
# "şeffaflık" -> "şeﬀaﬂık"
LIGATURES = {
    "ﬀ": "ff",
    "ﬁ": "fi",
    "ﬂ": "fl",
}

# 8. belgenin kısaltmalar sayfasında "TEBLİĞ" kelimesindeki "Ğ", "Š" olarak çıkıyor
WRONG_CHARACTERS = {
    "08_": {"Š": "Ğ"},
}

# Her sayfanın başında tekrar eden ve anlam taşımayan satırlar (belgeye göre)
HEADER_LINES = {
    "12_": [r"Sınıflandırma\|Genel"],
    "13_": [
        r"Yatırım Hizmet ve Faaliyetleri ile Yatırım Kuruluşlarına İlişkin Rehber",
        r"\[Son güncelleme i-SPK\.37\.11 \(25\.11\.2026 tarih ve 88/2084 s\.k\.\) sayılı İlke Kararı\]",
        r"Sermaye Piyasası Kurulu",
    ],
    "14_": [r"Enflasyon Raporu 2026-IV \|Genel Değerlendirme\s*\d*"],
    "15_": [r"Kasım Ayı Fiyat Gelişmeleri \| 4 Aralık 2026\s*\d*"],
}

# TCMB raporlarında grafiklerin eksen değerleri ve etiketleri ayrı satırlar olarak çıkıyor
# ("0", "40", "-5", "12.24" gibi). Bu satırlar parçalara gürültü olarak giriyor, siliniyor.
CHART_FILES = ("14_", "15_")
CHART_LINE = re.compile(r"^[\s\-–+%,.\d/()]*$")


def remove_header_lines(text, file_name):
    for prefix, patterns in HEADER_LINES.items():
        if not file_name.startswith(prefix):
            continue
        for pattern in patterns:
            text = re.sub(rf"^\s*{pattern}\s*$", "", text, flags=re.MULTILINE)
    return text


def remove_chart_lines(text):
    lines = []
    for line in text.split("\n"):
        # Sayfa işaretleri ("--- PAGE 3 ---") korunur
        if line.startswith("--- PAGE"):
            lines.append(line)
        elif not CHART_LINE.match(line):
            lines.append(line)
    return "\n".join(lines)


def clean_text(text, file_name):
    # 9. belgede "ü" gibi harfler iki karakter olarak (u + iki nokta) çıkıyor;
    # NFC bunları tek karaktere çevirir. Yoksa "Türkiye" aramada bulunamaz.
    text = unicodedata.normalize("NFC", text)

    for wrong, correct in LIGATURES.items():
        text = text.replace(wrong, correct)

    for prefix, replacements in WRONG_CHARACTERS.items():
        if file_name.startswith(prefix):
            for wrong, correct in replacements.items():
                text = text.replace(wrong, correct)

    text = remove_header_lines(text, file_name)

    if file_name.startswith(CHART_FILES):
        text = remove_chart_lines(text)

    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    text = text.replace(" ", " ")

    # Satır sonunda tireyle bölünmüş kelimeleri birleştir: "yatı-\nrım" -> "yatırım"
    text = re.sub(r"(\w)- *\n\s*([a-zçğıöşü])", r"\1\2", text)
    return text.strip()


def process_text_files():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    text_files = sorted(INPUT_DIR.glob("*.txt"))

    if not text_files:
        print("Metin dosyası bulunamadı.")
        return

    print(f"{len(text_files)} adet metin dosyası bulundu.\n")

    for text_path in text_files:
        with open(text_path, "r", encoding="utf-8") as file:
            original_text = file.read()

        cleaned_text = clean_text(original_text, text_path.name)

        with open(OUTPUT_DIR / text_path.name, "w", encoding="utf-8") as file:
            file.write(cleaned_text)

        print(f"{text_path.name}: önce {len(original_text)}, sonra {len(cleaned_text)} karakter")


if __name__ == "__main__":
    process_text_files()
