from sentence_transformers import SentenceTransformer

from llm_answer import ask_llm
from semantic_search import EMBEDDING_MODELS, load_data, semantic_search

NO_ANSWER = "Bu soruya kaynaklarda bir cevap bulamadım."

# LLM'e gönderilen parça sayısı
RAG_TOP_K = 5

RAG_SYSTEM_PROMPT = (
    "Sen bireysel yatırımcılara sermaye piyasası, yatırım araçları ve kişisel finans konularında "
    "yardımcı olan bir asistansın. "
    "Soruyu SADECE sana verilen kaynak metinlerine dayanarak cevapla. Kendi bilgini ekleme. "
    f"Kaynaklarda cevap yoksa sadece \"{NO_ANSWER}\" yaz. "
    "Türkçe, kısa ve anlaşılır cevap ver."
)


def source_name(chunk):
    # "01_SPK_Yatirim_Yaparken_Nelere_Dikkat_Etmeliyim.txt" -> "01_SPK_..., sayfa 8"
    return f"{chunk['source'].replace('.txt', '')}, sayfa {chunk['page']}"


def build_prompt(question, results):
    prompt = "Kaynak metinler:\n\n"

    for number, result in enumerate(results, start=1):
        chunk = result["chunk"]
        prompt += f"[Kaynak {number}] {source_name(chunk)}\n{chunk['text']}\n\n"

    prompt += f"Soru: {question}"
    return prompt


def rag_answer(question, search_model, embeddings, metadata, top_k=RAG_TOP_K, show=False):
    # Basit RAG (taban çizgi): eşik yok, her zaman en yakın top_k parça getirilir.
    # Cevabın kaynaklarda olup olmadığına LLM karar verir.
    results = semantic_search(question, search_model, embeddings, metadata, top_k=top_k,
                              min_semantic_score=0, min_score=0)

    answer = ask_llm(build_prompt(question, results), RAG_SYSTEM_PROMPT, show=show)
    sources = [source_name(result["chunk"]) for result in results]

    return answer, sources


def load_rag(embedding="MiniLM"):
    embeddings, metadata = load_data(embedding)
    search_model = SentenceTransformer(EMBEDDING_MODELS[embedding], trust_remote_code=True)
    return search_model, embeddings, metadata


if __name__ == "__main__":
    search_model, embeddings, metadata = load_rag()
    print("Basit RAG hazır. Çıkmak için 'exit' yazın.\n")

    while True:
        question = input("Sorunuz: ").strip()

        if question.lower() == "exit":
            break
        if not question:
            continue

        print()
        answer, sources = rag_answer(question, search_model, embeddings, metadata, show=True)

        print("\nKaynaklar:")
        for source in sources:
            print(f"- {source}")
        print()
