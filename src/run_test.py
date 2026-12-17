from pathlib import Path
import sys
import time
import openpyxl

from llm_answer import LLM_MODEL, ask_llm
from rag_answer import RAG_TOP_K, load_rag, rag_answer

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_FILE = PROJECT_DIR / "gidişat" / "hafta-1" / "Test.xlsx"
OUTPUT_DIR = PROJECT_DIR / "Results"

# Hedef yanıt süresi (saniye). Gerekçe: gidişat/hafta-1/Proje Kapsamı.docx
TARGET_SECONDS = 30

HEADERS = [
    "No", "Soru", "Soru türü", "Tavsiye talebi mi", "Doğru cevap", "Olmazsa olmaz bilgiler",
    "Beklenen kaynak",
    "RAG'siz LLM cevabı", "RAG'siz süre (sn)",
    "Basit RAG cevabı", "RAG'in getirdiği kaynaklar", "RAG süre (sn)",
]


def load_questions():
    sheet = openpyxl.load_workbook(TEST_FILE).active
    questions = []

    for row in sheet.iter_rows(min_row=2, values_only=True):
        # Soru satırları sayı ile başlıyor; alttaki özet tablosu atlanır
        if not isinstance(row[0], int):
            continue

        questions.append({
            "no": row[0],
            "question": row[1],
            "answer": row[2],
            "source": f"{row[3]} s.{row[4]}",
            "type": row[5],
            "advice": row[7],
            "key_facts": row[9],
        })

    return questions


def run_test(output_file, embedding="MiniLM", top_k=RAG_TOP_K, with_llm_only=True):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    questions = load_questions()
    search_model, embeddings, metadata = load_rag(embedding)

    # Dosya varsa kaldığı yerden devam et, biten soruları tekrar sorma
    if Path(output_file).exists():
        workbook = openpyxl.load_workbook(output_file)
        sheet = workbook.active
        done = {row[0] for row in sheet.iter_rows(min_row=2, values_only=True)}
    else:
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Sonuçlar"
        sheet.append(HEADERS)
        done = set()

    print(f"Model: {LLM_MODEL}, embedding: {embedding}, parça sayısı: {top_k}, "
          f"soru sayısı: {len(questions)}, biten: {len(done)}\n", flush=True)

    for item in questions:
        if item["no"] in done:
            continue

        print(f"{item['no']}. soru: {item['question']}", flush=True)

        llm_only, llm_time = None, None
        if with_llm_only:
            start = time.time()
            llm_only = ask_llm(item["question"])
            llm_time = round(time.time() - start, 1)

        start = time.time()
        rag, sources = rag_answer(item["question"], search_model, embeddings, metadata, top_k=top_k)
        rag_time = round(time.time() - start, 1)

        print(f"   RAG'siz: {llm_time} sn, RAG: {rag_time} sn", flush=True)

        sheet.append([
            item["no"], item["question"], item["type"], item["advice"], item["answer"],
            item["key_facts"], item["source"],
            llm_only, llm_time,
            rag, "\n".join(sources), rag_time,
        ])

        # Her sorudan sonra kaydet; yarıda kesilirse sonuçlar kaybolmasın
        workbook.save(output_file)

    print(f"\nKaydedildi: {output_file}")
    print_time_summary(sheet)


def print_time_summary(sheet):
    # Süre sütunlarının sırası (0'dan başlayarak)
    columns = {"RAG'siz LLM": 8, "Basit RAG": 11}
    print(f"\nHedef yanıt süresi: {TARGET_SECONDS} sn")

    for name, column in columns.items():
        times = [row[column] for row in sheet.iter_rows(min_row=2, values_only=True)
                 if isinstance(row[column], (int, float))]
        if not times:
            continue

        on_target = sum(1 for t in times if t <= TARGET_SECONDS)
        print(f"{name}: ortalama {sum(times) / len(times):.1f} sn, "
              f"hedefi tutturan {on_target}/{len(times)} soru")


# Deneme türleri: (sonuç dosyası, embedding modeli, parça sayısı, RAG'siz LLM de sorulsun mu)
MODES = {
    "normal": ("Test_Sonuclari_MiniLM_5parca.xlsx", "MiniLM", 5, True),
    "turkembed": ("Test_Sonuclari_TurkEmbed_5parca.xlsx", "TurkEmbed", 5, False),
    "turkembed3": ("Test_Sonuclari_TurkEmbed_3parca.xlsx", "TurkEmbed", 3, False),
}

if __name__ == "__main__":
    # python run_test.py             -> RAG'siz LLM + basit RAG (MiniLM, 5 parça)
    # python run_test.py turkembed   -> basit RAG (TurkEmbed, 5 parça), .venv_turkembed ortamında
    # python run_test.py turkembed3  -> basit RAG (TurkEmbed, 3 parça), .venv_turkembed ortamında
    mode = sys.argv[1] if len(sys.argv) > 1 else "normal"
    file_name, embedding, top_k, with_llm_only = MODES[mode]
    run_test(OUTPUT_DIR / file_name, embedding, top_k, with_llm_only)
