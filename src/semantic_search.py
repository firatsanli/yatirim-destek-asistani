from pathlib import Path
import json
import re
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent.parent

# Kullanılabilecek embedding modelleri.
# TurkEmbed ayrı bir sanal ortam ister (bkz. Requirements_TurkEmbed.txt).
EMBEDDING_MODELS = {
    "MiniLM": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "TurkEmbed": "newmindai/TurkEmbed4Retrieval",
}

# Hibrit puan: anlamsal benzerlik + sorudaki kelimelerin parçada geçme oranı
SEMANTIC_WEIGHT = 0.70
WORD_WEIGHT = 0.30
MIN_SEMANTIC_SCORE = 0.40
MIN_SCORE = 0.55
TOP_K = 5

# Soru kelimeleri ve her belgede geçen genel kelimeler kelime puanına katılmaz
STOP_WORDS = {
    "ne", "neler", "nedir", "nasıl", "neden", "niçin", "hangi", "hangisi", "hangileri",
    "mı", "mi", "mu", "mü", "mıdır", "midir", "var", "yok", "kaç", "kaçtır", "nerede",
    "nereden", "olur", "olmalı", "gerekir", "yapmalıyım", "yapabilir", "yapılır",
    "bir", "bu", "şu", "ve", "ile", "için", "de", "da", "ben", "benim", "bana",
    "yatırım", "yatırımcı", "para", "param", "paramı",
}


def embedding_folder(embedding="MiniLM"):
    return PROJECT_DIR / "Data" / f"Embeddings_{embedding}"


def load_data(embedding="MiniLM"):
    embeddings_file = embedding_folder(embedding) / "embeddings.npy"
    metadata_file = embedding_folder(embedding) / "metadata.json"

    if not embeddings_file.exists() or not metadata_file.exists():
        print("Embedding dosyaları bulunamadı. Önce embedding_generator.py çalıştırılmalı.")
        return None, None

    embeddings = np.load(embeddings_file)

    with open(metadata_file, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    if len(embeddings) != len(metadata):
        print("Embedding ve metadata sayıları eşleşmiyor.")
        return None, None

    return embeddings, metadata


def normalize_words(text):
    # Türkçede "I" küçülünce "ı", "İ" küçülünce "i" olur; Python'un lower() bunu bilmez
    text = text.replace("I", "ı").replace("İ", "i").lower()
    text = re.sub(r"\W+", " ", text)
    return text.split()


def words_match(query_word, chunk_word):
    # Türkçe ekler yüzünden "fonları" ile "fonu" gibi kelimeler de eşleşsin:
    # ilk 4 harf ve kısa kelimenin en az %75'i ortaksa aynı kelime sayılır
    if query_word == chunk_word:
        return True

    if len(query_word) < 4 or len(chunk_word) < 4:
        return False

    common = 0
    for a, b in zip(query_word, chunk_word):
        if a != b:
            break
        common += 1

    if common < 4:
        return False

    return common / min(len(query_word), len(chunk_word)) >= 0.75


def lexical_score(query, chunk_text):
    query_words = {word for word in normalize_words(query) if word not in STOP_WORDS}

    if not query_words:
        return 0.0

    chunk_words = set(normalize_words(chunk_text))
    matched = sum(1 for q in query_words if any(words_match(q, c) for c in chunk_words))

    return matched / len(query_words)


def semantic_search(query, model, embeddings, metadata, top_k=TOP_K,
                    min_semantic_score=MIN_SEMANTIC_SCORE, min_score=MIN_SCORE):
    query_embedding = model.encode(query, normalize_embeddings=True)
    semantic_scores = embeddings @ query_embedding

    results = []

    for i, chunk in enumerate(metadata):
        semantic_score = float(semantic_scores[i])

        if semantic_score < min_semantic_score:
            continue

        word_score = lexical_score(query, chunk["text"])
        score = semantic_score * SEMANTIC_WEIGHT + word_score * WORD_WEIGHT

        if score >= min_score:
            results.append({
                "score": score,
                "semantic_score": semantic_score,
                "word_score": word_score,
                "chunk": chunk,
            })

    results.sort(key=lambda result: result["score"], reverse=True)
    return results[:top_k]


def start_search(embedding="MiniLM"):
    embeddings, metadata = load_data(embedding)

    if embeddings is None:
        return

    from sentence_transformers import SentenceTransformer

    print("Model yükleniyor...")
    model = SentenceTransformer(EMBEDDING_MODELS[embedding], trust_remote_code=True)

    print("Arama hazır. Çıkmak için 'exit' yazın.\n")

    while True:
        query = input("Sorunuz: ").strip()

        if query.lower() == "exit":
            break
        if not query:
            continue

        results = semantic_search(query, model, embeddings, metadata)

        if not results:
            print("\nBu soruya kaynaklarda bir cevap bulamadım.\n")
            continue

        for number, result in enumerate(results, start=1):
            chunk = result["chunk"]
            print(f"\n--- SONUÇ {number} ---")
            print(f"Kaynak: {chunk['source']}, sayfa {chunk['page']}")
            print(f"Puan: {result['score']:.4f} (anlamsal: {result['semantic_score']:.4f}, "
                  f"kelime: {result['word_score']:.4f})")
            print(f"\n{chunk['text']}")

        print()


if __name__ == "__main__":
    start_search()
