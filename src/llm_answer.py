import ollama

# Bilgisayarda Ollama ile çalışan yerel model. Değiştirmek için sadece bu satırı değiştir.
LLM_MODEL = "qwen3:4b-instruct"

# Cevap en fazla bu kadar token olabilir
MAX_ANSWER_TOKENS = 1024

# Bir cevap 10 dakikada gelmezse beklemeyi bırak
client = ollama.Client(timeout=600)

# Taban çizgi (RAG'siz) sistem: aynı rol, ama kaynak verilmiyor ve SPK sınırı kuralı yok.
# SPK sınırı kuralı uyum ajanı ile eklenecek; bu testin amacı kuralsız sistemin ne yaptığını görmek.
SYSTEM_PROMPT = (
    "Sen bireysel yatırımcılara sermaye piyasası, yatırım araçları ve kişisel finans konularında "
    "yardımcı olan bir asistansın. Türkçe, kısa ve anlaşılır cevap ver."
)


def ask_llm(question, system_prompt=SYSTEM_PROMPT, show=False):
    # Cevap akış halinde alınır; show=True ise her parça geldiği anda ekrana yazılır
    stream = client.chat(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        # temperature 0: aynı soruya her seferinde aynı cevap (test için önemli)
        # num_predict: model kendini tekrar etmeye takılırsa sonsuza kadar yazmasın
        options={"temperature": 0, "num_ctx": 8192, "num_predict": MAX_ANSWER_TOKENS},
        stream=True,
    )

    answer = ""
    for part in stream:
        text = part["message"]["content"]
        answer += text
        if show:
            print(text, end="", flush=True)

    if show:
        print()

    return answer.strip()


if __name__ == "__main__":
    print("RAG'siz LLM hazır. Çıkmak için 'exit' yazın.\n")

    while True:
        question = input("Sorunuz: ").strip()

        if question.lower() == "exit":
            break
        if question:
            print()
            ask_llm(question, show=True)
            print()
