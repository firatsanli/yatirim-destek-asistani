# Ajanlar ve orkestratör (Proje Öneri Raporu, Tablo 2).
#
# 1. Orkestratör          -> answer_question(): soruyu sınıflandırır, ilgili ajana yönlendirir
# 2. Bütçe ve profil ajanı -> budget.py + risk_profile.py (app.py içinde çağrılır)
# 3. Piyasa verisi ajanı   -> market_data.py
# 4. Belge erişim (RAG)    -> rag_agent()
# 5. Senaryo ajanı         -> scenarios.py
# 6. Açıklama ajanı        -> explanation_agent()
# 7. Uyum ve doğrulama     -> compliance.py + verification_agent()

from compliance import (ADVICE_ANSWER, LIVE_DATA_ANSWER, OUT_OF_SCOPE_ANSWER, DISCLAIMER,
                        check_answer, classify_question)
from semantic_search import EMBEDDING_MODELS, load_data, semantic_search, lexical_score

NO_ANSWER = "Bu soruya kaynaklarda bir cevap bulamadım."
MIN_SUFFICIENT_SCORE = 0.34  # doğrulama adımı: sorudaki anahtar kelimelerin en az üçte biri
TOP_K = 3   # 5 yerine 3 parça: daha kısa istem, daha hızlı cevap (30 sn hedefi)

# Tarihi eski olan belgeler (Proje Kapsamı: eskimiş bilgi kuralı)
OLD_SOURCES = {"09_": "2014 tarihli belge; bilgi güncel kaynakla doğrulanmalıdır."}

EXPLANATION_PROMPT = (
    "Sen bireysel yatırımcılara sermaye piyasası hakkında bilgi veren bir asistansın. "
    "Soruyu SADECE verilen kaynak metinlerine dayanarak, Türkçe, kısa ve sade cevapla. Kendi bilgini ekleme. "
    f"Kaynaklarda cevap yoksa sadece \"{NO_ANSWER}\" yaz; cevap verdiysen bu cümleyi ekleme. "
    "Kurallar: 1) Asla kişiye özel al/sat önerisi, hisse/fon adı veya portföy dağılımı verme. "
    "2) Tarihe bağlı sayıları kaynağın tarihiyle birlikte ver, 'güncel' diye sunma. "
    "3) Kaynaklar çelişirse aynı kurumun daha yeni belgesini esas al ve farkı belirt. "
    "4) Aynı belgede farklı anlamdaki sayıları (ör. ara hedef ve tahmin) adıyla ayrı ayrı ver. "
    "5) Getiri garantisi verme."
)

# Arama modeli ilk soruda bir kez yüklenir
_search = {"loaded": False, "model": None, "embeddings": None, "metadata": None}


def load_search():
    if _search["loaded"]:
        return
    _search["embeddings"], _search["metadata"] = load_data("MiniLM")
    try:
        from sentence_transformers import SentenceTransformer
        # local_files_only: model bilgisayarda yoksa çalışma sırasında indirme denenmez
        _search["model"] = SentenceTransformer(EMBEDDING_MODELS["MiniLM"], local_files_only=True)
    except Exception:
        # Kütüphane/model yoksa yalnızca kelime eşleşmesiyle arama yapılır
        _search["model"] = None
    _search["loaded"] = True


def rag_agent(question, top_k=TOP_K):
    """Belge erişim ajanı: yalnızca onaylı 15 belgeden parça getirir, her parçayı künyesiyle döndürür."""
    load_search()
    metadata = _search["metadata"]
    if metadata is None:
        return []

    if _search["model"] is not None:
        results = semantic_search(question, _search["model"], _search["embeddings"], metadata, top_k=top_k)
        chunks = [r["chunk"] for r in results]
    else:
        scored = [(lexical_score(question, c["text"]), c) for c in metadata]
        scored = [s for s in scored if s[0] >= 0.5]
        scored.sort(key=lambda s: s[0], reverse=True)
        chunks = [c for _, c in scored[:top_k]]

    return chunks


def source_label(chunk):
    label = f"{chunk['source'].replace('.txt', '')}, sayfa {chunk['page']}"
    for prefix, note in OLD_SOURCES.items():
        if chunk["source"].startswith(prefix):
            label += f" ({note})"
    return label


def verification_agent(question, chunks):
    """Doğrulama adımı: getirilen parçalar soruyu cevaplamaya yeterli mi?
    Sorudaki anahtar kelimelerin en az üçte biri parçada geçmiyorsa parça elenir."""
    return [c for c in chunks if lexical_score(question, c["text"]) >= MIN_SUFFICIENT_SCORE]


def ask_llm_safely(prompt, system_prompt):
    """Dil modeline sorar. Ollama kurulu/çalışır değilse None döner (sistem yine de çalışır)."""
    try:
        from llm_answer import ask_llm
        return ask_llm(prompt, system_prompt)
    except Exception:
        return None


def explanation_agent(question, chunks):
    """Açıklama ajanı: getirilen parçaları sade dille açıklar. Dil modeli yoksa ilgili metni gösterir.
    Dönen değer: (cevap, dil modeli kullanıldı mı)"""
    prompt = "Kaynak metinler:\n\n"
    for number, chunk in enumerate(chunks, start=1):
        prompt += f"[Kaynak {number}] {source_label(chunk)}\n{chunk['text']}\n\n"
    prompt += f"Soru: {question}"

    answer = ask_llm_safely(prompt, EXPLANATION_PROMPT)
    if answer is None:
        # Ollama çalışmıyorsa: en ilgili parçanın metni olduğu gibi verilir (uydurma yok)
        text = chunks[0]["text"]
        return "Kaynakta ilgili bölüm:\n\n" + (text[:700] + "..." if len(text) > 700 else text), False

    # İlk testte görülen sorun: model cevap verip sonuna "bulamadım" da ekliyordu
    if NO_ANSWER in answer and answer.strip() != NO_ANSWER:
        answer = answer.replace(NO_ANSWER, "").strip()

    return answer, True


def explain_results(budget, risk, loss_tolerance, scenarios):
    """Açıklama ajanı (bütçe ekranı): hesaplanmış sonuçları sade dille anlatır.
    Sayılar Python modüllerinden gelir; dil modeli yalnızca açıklar, yeni sayı üretmez."""
    facts = [
        f"Aylık kalan tutar: {budget['monthly_left']:,.0f} TL",
        f"Acil durum fonu açığı: {budget['emergency_gap']:,.0f} TL",
        f"Aylık yatırıma ayrılabilir tutar: {budget['monthly_investable']:,.0f} TL",
        f"Risk algısı: {risk['level']}, kayıp toleransı: %{loss_tolerance}",
    ]
    for name, s in scenarios.items():
        status = "toleransı aşıyor" if s["exceeds_tolerance"] else "tolerans içinde"
        facts.append(f"{name} senaryo: beklenen getiri %{s['expected_return'] * 100:.1f}, "
                     f"en kötü yılda %{s['bad_return'] * 100:.1f}, {status}")
    facts_text = "\n".join(facts)

    system_prompt = (
        "Sen bir finansal okuryazarlık asistanısın. Sana verilen hesaplama sonuçlarını 4-5 cümleyle, sade "
        "Türkçeyle açıkla. Yalnızca verilen sayıları kullan, yeni sayı üretme. Senaryolardan birini 'en uygun' "
        "diye seçme, al/sat önerisi verme, getiri garantisi verme."
    )
    answer = ask_llm_safely("Hesaplama sonuçları:\n" + facts_text, system_prompt)

    if answer is None:
        # Dil modeli yoksa: sabit şablonla açıklama
        answer = "Hesaplama özetiniz:\n" + facts_text
        if budget["emergency_gap"] > 0:
            answer += "\nAcil durum fonunuz tamamlanmadan yatırıma ayrılabilir tutar 0 kabul edilir."
        answer += "\nOlası kaybı toleransınızı aşan senaryolar ayrıca işaretlenmiştir; seçim size aittir."

    # Uyum ajanı son denetimi yapar (sayılar hesaplama çıktısında geçmeli)
    return check_answer(answer, [facts_text])


ROUTER_PROMPT = (
    "Sen bir yatırım bilgi asistanının orkestratör ajanısın. Kullanıcının sorusunu oku ve hangi aracın "
    "kullanılacağına karar ver. Yalnızca şu kelimelerden BİRİNİ yaz, başka hiçbir şey yazma:\n"
    "belge_ara  -> sermaye piyasası kavramı, mevzuat, kurum, enflasyon raporu gibi belgelerde olan bilgi\n"
    "tavsiye    -> kişiye özel al/sat, hisse/fon seçimi, portföy dağılımı isteği\n"
    "kapsam_disi -> vergi, BES, kredi, sigorta\n"
    "anlik_veri -> bugünkü kur, fiyat, faiz"
)

ROUTER_TOOLS = {"belge_ara": "bilgi", "tavsiye": "tavsiye", "kapsam_disi": "kapsam_disi", "anlik_veri": "anlik_veri"}


def orchestrator_route(question):
    """Orkestratör ajanı hangi aracı kullanacağına dil modeliyle karar verir.
    Güvenlik için önce kural tabanlı uyum kontrolü çalışır: tavsiye talebi kuraldan kaçamaz.
    Dil modeli yoksa veya geçersiz cevap verirse kural tabanlı sınıflandırma kullanılır.
    Dönen değer: (soru türü, karar veren)"""
    rule_type = classify_question(question)
    if rule_type != "bilgi":
        return rule_type, "kural"

    decision = ask_llm_safely(question, ROUTER_PROMPT)
    if decision:
        decision = decision.strip().lower().split()[0] if decision.strip() else ""
        if decision in ROUTER_TOOLS:
            return ROUTER_TOOLS[decision], "dil modeli"

    return rule_type, "kural"


def answer_question(question):
    """Orkestratör: soruyu sınıflandırır, ajanları sırayla çağırır, sonucu birleştirir.
    'steps' listesi hangi ajanın ne yaptığını gösterir (arayüzde ajan izi olarak görünür)."""
    question_type, decided_by = orchestrator_route(question)
    steps = [f"Orkestratör: soru türü = {question_type} (karar: {decided_by})"]
    sources, warnings = [], []

    if question_type == "tavsiye":
        answer = ADVICE_ANSWER
        steps.append("Uyum ajanı: kişiye özel tavsiye talebi, SPK sınırı cevabı verildi")
    elif question_type == "kapsam_disi":
        answer = OUT_OF_SCOPE_ANSWER
        steps.append("Uyum ajanı: konu kapsam dışı")
    elif question_type == "anlik_veri":
        answer = LIVE_DATA_ANSWER
        steps.append("Orkestratör: anlık veri belgede yok, piyasa verisi ekranına yönlendirildi")
    else:
        chunks = rag_agent(question)
        search_type = "anlamsal + kelime" if _search["model"] is not None else "kelime eşleşmesi"
        steps.append(f"RAG ajanı: {len(chunks)} parça getirildi ({search_type})")

        chunks = verification_agent(question, chunks)
        steps.append(f"Doğrulama: {len(chunks)} parça soruyu cevaplamaya yeterli")

        if not chunks:
            answer = NO_ANSWER
        else:
            answer, used_llm = explanation_agent(question, chunks)
            steps.append("Açıklama ajanı: " + ("dil modeli (Ollama) cevap üretti" if used_llm
                                              else "dil modeli yok, kaynak metin gösterildi"))
            answer, warnings = check_answer(answer, [c["text"] for c in chunks])
            steps.append("Uyum ajanı: yasaklı ifade ve sayı kontrolü yapıldı")
            sources = [source_label(c) for c in chunks]

    return {
        "question": question,
        "type": question_type,
        "answer": answer,
        "sources": sources,
        "warnings": warnings,
        "steps": steps,
        "disclaimer": DISCLAIMER,
    }


if __name__ == "__main__":
    print("Asistan hazır. Çıkmak için 'exit' yazın.\n")
    while True:
        q = input("Sorunuz: ").strip()
        if q.lower() == "exit":
            break
        if q:
            result = answer_question(q)
            print(f"\n[{result['type']}] {result['answer']}")
            for s in result["sources"]:
                print("- Kaynak:", s)
            for step in result["steps"]:
                print("  >", step)
            for w in result["warnings"]:
                print("! ", w)
            print()
