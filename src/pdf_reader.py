from pathlib import Path
import fitz

PROJECT_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = PROJECT_DIR / "Documents"
OUTPUT_DIR = PROJECT_DIR / "Data" / "Processed"

# Uzun mevzuat metinlerinden sadece projeyle ilgili sayfalar alınır (PDF sayfa numarası).
# Gerekçe: gidişat/hafta-1/Kaynak.xlsx, "Kullandığım sayfalar" sütunu.
PAGES_TO_USE = {
    # Tanımlar (kripto varlık dahil), kripto varlık hizmet sağlayıcılar, yatırım hizmetleri,
    # Yatırımcı Tazmin Merkezi ve izinsiz faaliyet / piyasa dolandırıcılığı suçları
    "11_Mevzuat_6362_Sermaye_Piyasasi_Kanunu.pdf":
        list(range(1, 6)) + list(range(23, 31)) + [60, 61] + list(range(78, 82)),
    # Tanımlar, hizmet türleri, izin zorunluluğu, yerindelik testi ve yatırım danışmanlığı
    "12_Mevzuat_III-37.1_Yatirim_Hizmetleri_Tebligi.pdf": list(range(1, 5)) + list(range(18, 23)),
    # Giriş, yatırım danışmanlığı ve genel yatırım tavsiyesi bölümleri
    "13_SPK_Yatirim_Hizmetleri_ve_Kuruluslari_Rehberi.pdf": list(range(1, 15)),
}

PAGES_TO_SKIP = {}

# Bu belgede bir PDF sayfasında kitabın iki sayfası yan yana duruyor (çift sayfa baskı).
# Önce soldaki sayfa, sonra sağdaki sayfa okunur.
TWO_PAGE_FILES = [
    "09_BIST_Cevaplarla_Borsa_ve_Sermaye_Piyasasi.pdf",
]


def read_two_pages(page):
    middle = page.rect.width / 2

    # Tek sayfalık kapak gibi sayfalarda ikiye bölmeye gerek yok
    if page.rect.width < page.rect.height * 1.5:
        return page.get_text()

    blocks = [block for block in page.get_text("blocks") if block[6] == 0]

    # block[0]: bloğun sol kenarı, block[1]: üst kenarı
    # Önce sol sayfadakiler, sonra sağ sayfadakiler; her sayfada yukarıdan aşağı
    blocks.sort(key=lambda block: (block[0] >= middle, block[1]))

    return "\n".join(block[4] for block in blocks)


def extract_pdf_text(pdf_path):
    text = ""
    document = fitz.open(pdf_path)

    pages_to_use = PAGES_TO_USE.get(pdf_path.name)
    pages_to_skip = PAGES_TO_SKIP.get(pdf_path.name, [])

    for page_number, page in enumerate(document, start=1):
        if pages_to_use is not None and page_number not in pages_to_use:
            continue
        if page_number in pages_to_skip:
            continue

        if pdf_path.name in TWO_PAGE_FILES:
            page_text = read_two_pages(page)
        else:
            page_text = page.get_text()

        text += f"\n--- PAGE {page_number} ---\n"
        text += page_text

        if len(page_text.strip()) < 20:
            print(f"Uyarı: {page_number}. sayfada metin bulunamadı, sayfa resim olabilir.")

    document.close()
    return text


def process_pdfs():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_files = sorted(PDF_DIR.glob("*.pdf"))

    if not pdf_files:
        print("PDF bulunamadı.")
        return

    print(f"{len(pdf_files)} adet PDF bulundu.\n")

    for pdf_path in pdf_files:
        print(f"Okunuyor: {pdf_path.name}")

        try:
            text = extract_pdf_text(pdf_path)
            output_path = OUTPUT_DIR / f"{pdf_path.stem}.txt"

            with open(output_path, "w", encoding="utf-8") as file:
                file.write(text)

            print(f"Kaydedildi: {output_path.name}, {len(text)} karakter\n")

        except Exception as error:
            print(f"Hata: {pdf_path.name}: {error}\n")


if __name__ == "__main__":
    process_pdfs()
