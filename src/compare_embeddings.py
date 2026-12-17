from pathlib import Path
import json
import re
import sys
import numpy as np
import openpyxl
from sentence_transformers import SentenceTransformer

from semantic_search import EMBEDDING_MODELS

PROJECT_DIR = Path(__file__).resolve().parent.parent
CHUNKS_DIR = PROJECT_DIR / "Data" / "Chunks"
TEST_FILE = PROJECT_DIR / "gidişat" / "hafta-1" / "Test.xlsx"
OUTPUT_FILE = PROJECT_DIR / "Results" / "Embedding_Karsilastirma.xlsx"

TOP_K = 5


def load_chunks():
    chunks = []
    for json_path in sorted(CHUNKS_DIR.glob("*.json")):
        with open(json_path, "r", encoding="utf-8") as file:
            chunks.extend(json.load(file))
    return chunks


def read_pages(page_text):
    # "29-30, 80" -> [29, 30, 80]
    pages = []
    for part in str(page_text).split(","):
        part = part.strip()
        if "-" in part:
            first, last = part.split("-")
            pages += list(range(int(first), int(last) + 1))
        elif part.isdigit():
            pages.append(int(part))
    return pages


def load_questions():
    sheet = openpyxl.load_workbook(TEST_FILE).active
    questions = []

    for row in sheet.iter_rows(min_row=2, values_only=True):
        number, question, document, page = row[0], row[1], row[3], row[4]

        # Cevabı kaynaklarda olmayan sorular (belge "-") aramayla ölçülemez
        if not isinstance(number, int) or document == "-":
            continue

        # "11 - 6362 SPKn ve 12 - III-37.1 Tebliği" + "29-30, 80 ve 20"
        # -> {(11, 29), (11, 30), (11, 80), (12, 20)}
        document_numbers = re.findall(r"(?:^|ve )(\d+) -", document)
        page_groups = str(page).split(" ve ")
        correct = set()
        for doc_number, page_group in zip(document_numbers, page_groups):
            for page_number in read_pages(page_group):
                correct.add((int(doc_number), page_number))

        questions.append({"no": number, "question": question, "type": row[5], "correct": correct})

    return questions


def find_rank(query_embedding, embeddings, chunks, correct):
    # Beklenen sayfalardan birindeki ilk parçanın kaçıncı sırada geldiği
    order = np.argsort(-(embeddings @ query_embedding))

    for rank, index in enumerate(order, start=1):
        chunk = chunks[index]
        if (int(chunk["source"][:2]), chunk["page"]) in correct:
            return rank

    return None


def compare(model_names):
    chunks = load_chunks()
    texts = [chunk["text"] for chunk in chunks]
    questions = load_questions()
    ranks = {}

    for name in model_names:
        print(f"{name} yükleniyor ve {len(texts)} parça vektöre çevriliyor...")
        model = SentenceTransformer(EMBEDDING_MODELS[name], trust_remote_code=True)
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

        ranks[name] = []
        for item in questions:
            query_embedding = model.encode(item["question"], normalize_embeddings=True)
            ranks[name].append(find_rank(query_embedding, embeddings, chunks, item["correct"]))

    # Önceki çalıştırmada başka modelin sonucu varsa onu da koru (iki model iki ayrı ortamda çalışıyor)
    if OUTPUT_FILE.exists():
        old = openpyxl.load_workbook(OUTPUT_FILE)["Soru bazında"]
        header = [cell.value for cell in old[1]]
        for column, title in enumerate(header):
            name = str(title).replace(" sırası", "")
            if name in EMBEDDING_MODELS and name not in ranks:
                ranks[name] = [row[column] for row in old.iter_rows(min_row=2, values_only=True)]

    names = [name for name in EMBEDDING_MODELS if name in ranks]

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Soru bazında"
    sheet.append(["No", "Soru", "Soru türü"] + [f"{name} sırası" for name in names])
    for i, item in enumerate(questions):
        sheet.append([item["no"], item["question"], item["type"]] + [ranks[name][i] for name in names])

    summary = workbook.create_sheet("Özet")
    summary.append(["Model", f"Doğru sayfa ilk {TOP_K}'te (soru)", f"İlk {TOP_K}'te (%)",
                    "İlk sırada (soru)", "Ortalama sıra"])

    print()
    for name in names:
        model_ranks = [rank for rank in ranks[name] if rank is not None]
        in_top_k = sum(1 for rank in model_ranks if rank <= TOP_K)
        first = sum(1 for rank in model_ranks if rank == 1)
        percent = round(100 * in_top_k / len(questions), 1)
        average = round(sum(model_ranks) / len(model_ranks), 1)

        summary.append([name, f"{in_top_k}/{len(questions)}", percent, first, average])
        print(f"{name}: ilk {TOP_K}'te {in_top_k}/{len(questions)} (%{percent}), "
              f"ilk sırada {first}, ortalama sıra {average}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT_FILE)
    print(f"\nKaydedildi: {OUTPUT_FILE}")


if __name__ == "__main__":
    # python compare_embeddings.py             -> MiniLM
    # python compare_embeddings.py TurkEmbed   -> TurkEmbed (.venv_turkembed ortamında)
    compare(sys.argv[1:] or ["MiniLM"])
