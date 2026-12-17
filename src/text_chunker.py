from pathlib import Path
import json
import re

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "Data" / "Cleaned"
OUTPUT_DIR = PROJECT_DIR / "Data" / "Chunks"

# Bir parçanın en fazla karakter sayısı. Parçalar cümle sınırında bölünür.
CHUNK_SIZE = 1000
# Bir parçanın son iki cümlesi bir sonraki parçanın başına da eklenir,
# böylece iki parçanın sınırına düşen bilgi kaybolmaz.
OVERLAP_SENTENCES = 2
# Bundan kısa parçalar (sayfa numarası, tek başlık gibi) atılır
MIN_CHUNK_LENGTH = 100


def split_into_sentences(text):
    text = re.sub(r"\s+", " ", text)
    # Nokta/ünlem/soru işaretinden sonra veya madde işaretinden önce böl.
    # "MADDE 37 –" gibi kanun maddeleri de yeni bir cümle sayılır.
    parts = re.split(r"(?<=[.!?])\s+|(?=[•])|(?=MADDE \d+(?:/[A-Z])? –)", text)
    return [part.strip() for part in parts if part.strip()]


def split_text(text):
    sentences = split_into_sentences(text)
    chunks = []
    current = []

    for sentence in sentences:
        if len(" ".join(current + [sentence])) <= CHUNK_SIZE:
            current.append(sentence)
            continue

        chunk = " ".join(current)
        if len(chunk) >= MIN_CHUNK_LENGTH:
            chunks.append(chunk)

        current = current[-OVERLAP_SENTENCES:] + [sentence]

    last_chunk = " ".join(current)
    if len(last_chunk) >= MIN_CHUNK_LENGTH:
        chunks.append(last_chunk)

    return chunks


def extract_pages(text):
    parts = re.split(r"--- PAGE (\d+) ---", text)
    pages = []

    for i in range(1, len(parts), 2):
        page_text = parts[i + 1].strip()
        if page_text:
            pages.append({"page": int(parts[i]), "text": page_text})

    return pages


def process_text_files():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    text_files = sorted(INPUT_DIR.glob("*.txt"))

    if not text_files:
        print("Metin dosyası bulunamadı.")
        return

    total = 0
    for text_path in text_files:
        with open(text_path, "r", encoding="utf-8") as file:
            text = file.read()

        chunks = []
        for page in extract_pages(text):
            for chunk_text in split_text(page["text"]):
                chunks.append({
                    "id": len(chunks) + 1,
                    "source": text_path.name,
                    "page": page["page"],
                    "text": chunk_text,
                })

        with open(OUTPUT_DIR / f"{text_path.stem}.json", "w", encoding="utf-8") as file:
            json.dump(chunks, file, ensure_ascii=False, indent=2)

        total += len(chunks)
        print(f"{text_path.name}: {len(chunks)} parça")

    print(f"\nToplam parça: {total}")


if __name__ == "__main__":
    process_text_files()
