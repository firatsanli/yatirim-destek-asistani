from pathlib import Path
import json
import sys
import numpy as np
from sentence_transformers import SentenceTransformer

from semantic_search import EMBEDDING_MODELS, embedding_folder

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "Data" / "Chunks"


def load_chunks():
    chunks = []
    for json_path in sorted(INPUT_DIR.glob("*.json")):
        with open(json_path, "r", encoding="utf-8") as file:
            chunks.extend(json.load(file))
    return chunks


def create_embeddings(embedding="MiniLM"):
    output_dir = embedding_folder(embedding)
    output_dir.mkdir(parents=True, exist_ok=True)
    chunks = load_chunks()

    if not chunks:
        print("Parça bulunamadı. Önce text_chunker.py çalıştırılmalı.")
        return

    print(f"Toplam parça: {len(chunks)}")
    print(f"Model yükleniyor: {EMBEDDING_MODELS[embedding]}")
    # trust_remote_code: TurkEmbed kendi model kodunu Hugging Face'ten indirir
    model = SentenceTransformer(EMBEDDING_MODELS[embedding], trust_remote_code=True)

    texts = [chunk["text"] for chunk in chunks]
    embeddings = model.encode(texts, show_progress_bar=True, normalize_embeddings=True)

    np.save(output_dir / "embeddings.npy", embeddings)
    with open(output_dir / "metadata.json", "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=2)

    print(f"Embedding sayısı: {len(embeddings)}, boyut: {embeddings.shape[1]}")
    print(f"Kaydedildi: {output_dir}")


if __name__ == "__main__":
    # python embedding_generator.py            -> MiniLM
    # python embedding_generator.py TurkEmbed  -> TurkEmbed (.venv_turkembed ortamında)
    create_embeddings(sys.argv[1] if len(sys.argv) > 1 else "MiniLM")
