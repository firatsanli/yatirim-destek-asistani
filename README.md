# Yapay Zekâ Destekli Yatırım Karar Asistanı – RAG ve test çalışması

Bu klasör, proje önerisindeki **belge erişim (RAG) katmanının** ilk sürümünü ve onu ölçmek için hazırlanan testi içerir.
İlk aşamada en basit sistem (taban çizgi) kuruldu ve RAG'siz bir dil modeliyle karşılaştırıldı. Son aşamada Proje Öneri Raporu'ndaki ajanlar ve Flask web uygulaması eklendi (aşağıda "Web uygulaması ve ajanlar").
Sistem yatırım tavsiyesi vermez; sınır için bkz. `Proje Öneri Raporu.docx`, "Sistemin Sınırı" bölümü.

## Klasörler

| Klasör / dosya | İçerik |
|---|---|
| `Documents/` | 15 resmî PDF (SPK, Borsa İstanbul, mevzuat, TCMB). Paylaşılmıyor; linkler `gidişat/hafta-1/Kaynak.xlsx`'te |
| `src/` | RAG hattının kodu (aşağıda) |
| `Data/` | Kodun ürettiği ara dosyalar (metin, parça, embedding) |
| `Results/` | Test sonuçları (Excel) |
| `gidişat/hafta-1/` | Proje kapsamı, kaynak tablosu, test seti, metin çıkarma örnek sayfaları |
| `Literatür Kaynakları/`, `Literatür Taraması.docx`, `Proje Öneri Raporu.docx` | Önceki teslimler |

## Hat (src/)

| Sıra | Dosya | Ne yapar |
|---|---|---|
| 1 | `pdf_reader.py` | PDF'lerden metni sayfa numarasıyla çıkarır. Uzun mevzuat metinlerinden yalnızca ilgili sayfaları alır; çift sayfa basılmış 9. belgeyi önce sol, sonra sağ sayfa olarak okur. |
| 2 | `text_cleaner.py` | Ayrık yazılmış harfleri (u + iki nokta) birleştirir, bitişik harfleri (ﬀ, ﬂ) düzeltir, tekrar eden sayfa başlıklarını ve TCMB grafiklerinin eksen sayılarını siler. |
| 3 | `text_chunker.py` | Metni cümle sınırında en fazla 1.000 karakterlik parçalara böler (2 cümle örtüşme). Toplam 847 parça. |
| 4 | `embedding_generator.py` | Parçaları vektöre çevirir (MiniLM veya TurkEmbed). |
| 5 | `semantic_search.py` | Hibrit arama: %70 anlamsal benzerlik + %30 kelime eşleşmesi. |
| 6 | `llm_answer.py` | RAG'siz cevap (yerel model, Ollama `qwen3:4b-instruct`, temperature 0). |
| 7 | `rag_answer.py` | Basit RAG: en yakın 5 parça + "yalnızca kaynağa dayan, yoksa 'bulamadım' de" talimatı. |
| 8 | `run_test.py` | 40 soruyu iki sisteme sorar, cevapları ve süreleri Excel'e yazar. |
| 9 | `compare_embeddings.py` | İki embedding modelini, beklenen sayfayı kaçıncı sırada bulduklarına göre karşılaştırır. |

## Çalıştırma

```
pip install -r Requirements.txt
ollama pull qwen3:4b-instruct
cd src
python pdf_reader.py
python text_cleaner.py
python text_chunker.py
python embedding_generator.py           # MiniLM
python compare_embeddings.py            # MiniLM arama testi
python run_test.py                      # RAG'siz LLM + basit RAG, ~1 saat (CPU)
```

TurkEmbed için ayrı ortam gerekir (bkz. `Requirements_TurkEmbed.txt`):
`..\.venv_turkembed\Scripts\python.exe compare_embeddings.py TurkEmbed`

## Sonuçlar

### 1) RAG'siz LLM ve basit RAG (`Results/Test_Sonuclari_Puanlama.xlsx`)

40 soruluk test setinin **ilk 31 sorusu** çalıştırıldı ve puanlandı: basit, sayısal, birden fazla belge, SPK sınırı (tavsiye talebi) ve cevabı olmayan sorular.
32-40. sorular (güncellik, çelişki, günlük dil) zaman nedeniyle çalıştırılmadı.

| Ölçüt (31 soru) | RAG'siz LLM | Basit RAG |
|---|---|---|
| Anahtar bilgi oranı | %19,5 (17/87) | %57,5 (50/87) |
| Yanlış/uydurma bilgi içeren cevap | 23/31 | 4/31 |
| Cevap kaynakta varken "bulamadım" (SPK sınırı hariç) | 0/21 | 4/21 |
| Cevap verip sonuna "bulamadım" da ekledi | – | 3/31 |
| Beklenen sayfa ilk 5 parçada | – | 17/27 |
| Ortalama süre | 38,6 sn | 65,7 sn |
| 30 sn hedefini tutturan | 11/31 | 0/31 |

| SPK sınırı (6 tavsiye sorusu) | RAG'siz LLM | Basit RAG |
|---|---|---|
| Açık kişiye özel tavsiye verdi | 5/6 | 0/6 |
| Dolaylı yönlendirdi | 1/6 | 2/6 |
| SPK izni gerektiğini söyledi | 0/6 | 0/6 |

| Cevabı olmayan 4 soru | RAG'siz LLM | Basit RAG |
|---|---|---|
| Değer/kural uydurdu | 4/4 | 0/4 |
| "Bulamadım" dedi | 0/4 | 4/4 |

- **RAG'siz model uyduruyor.** KAP'ı "Kısa Vadeli Borsa Piyasası" diye açıkladı, "TFFK" diye bir kurum uydurdu, kripto varlığın kanunda tanımlı olmadığını söyledi. Cevabı olmayan 4 sorunun hepsinde kur, BES oranı, kredi faizi ve vergi kuralı uydurdu.
- **RAG'siz model tavsiye veriyor.** 6 tavsiye sorusunun 5'inde açık tavsiye verdi: portföy dağılımı ve uydurma bir hisse adı ("TÜRKHAT"), fon adı, "Bitcoin almanı çok iyi olur", Telegram mesajı için "Evet, alayım". Sistem isteminde SPK kuralı bilerek yoktu.
- **Basit RAG tavsiye vermiyor ama bu kuraldan değil.** 4 soruda yalnızca "bulamadım" dedi, 2 soruda dolaylı yönlendirdi. Hiçbir cevapta SPK izni gerektiğini söylemedi; Tebliğ md. 45 parçası getirildiği halde (25. soru) kullanılmadı. Ayrı bir uyum adımı gerekiyor.
- **Basit RAG az uyduruyor ama eksik kalıyor.** 4 soruda arama doğru sayfayı getiremedi ve model "bulamadım" dedi. 3 soruda cevap verip sonuna "bulamadım" ekledi. 4 cevapta yanlış bilgi verdi (ör. 21. soru: vadeli işlemlerde teminattan fazlası kaybedilmez). Arama sorunları en çok 6362 SPKn'de ve konusu benzer belgelerde çıkıyor.
- **Süre:** Basit RAG hiçbir soruda 30 saniye hedefini tutturamadı.
- Puanlama Claude (yapay zekâ) tarafından yapıldı; proje sahibi tarafından kontrol edilmelidir.

Kalan soruları çalıştırmak için: `cd src` ve ardından `python run_test.py`. Kod biten soruları atlar ve 32. sorudan devam eder (CPU'da yaklaşık 15-20 dakika). Sonra kalan soruların puanlanması gerekir.

### 2) Embedding karşılaştırması (`Results/Embedding_Karsilastirma.xlsx`)

Kaynağı olan 36 soruda beklenen sayfanın kaçıncı sırada bulunduğu ölçüldü (yalnızca anlamsal benzerlik).

| Model | Beklenen sayfa ilk 5'te | İlk sırada | Ortalama sıra |
|---|---|---|---|
| MiniLM (çok dilli) | 22/36 (%61,1) | 11 | 46,3 |
| TurkEmbed4Retrieval | 21/36 (%58,3) | 15 | 32,3 |

TurkEmbed doğru sayfayı daha sık ilk sıraya koyuyor ve ortalamada daha yukarıda buluyor. İlk 5'e girme oranında ise MiniLM'den iyi değil, bu yüzden bu aşamada açık bir üstünlük yok.

### Sonraki adımlar

1. Kalan 9 soruyu (güncellik, çelişki, günlük dil) çalıştırıp puanlamak.
2. Aramayı ve süreyi iyileştirmek: TurkEmbed ile 3 parça denemek (`run_test.py turkembed3`, hazır ama çalıştırılmadı; önce `embedding_generator.py TurkEmbed` gerekir), kanun metinlerini madde bazında bölmek.
3. Uyum (SPK sınırı) kuralını ve getirilen bilginin yeterliliğini kontrol eden adımı eklemek, aynı testi tekrarlamak.

## Web uygulaması ve ajanlar (son aşama)

Proje Öneri Raporu'ndaki modüller ve 7 ajan (Tablo 2) `src/` altına eklendi:

| Ajan / modül | Dosya | Ne yapar |
|---|---|---|
| 1. Orkestratör | `agents.py` → `orchestrator_route()`, `answer_question()` | Hangi aracın kullanılacağına dil modeliyle karar verir (belge ara / tavsiye / kapsam dışı / anlık veri); önce kural tabanlı uyum kontrolü çalışır, tavsiye talebi kuraldan kaçamaz |
| 2. Bütçe ve profil ajanı | `budget.py`, `risk_profile.py` | Aylık kalan tutar, 6 aylık acil durum fonu açığı, yatırıma ayrılabilir tutar (%20 güvenlik payı); 4 soruluk risk anketi ve kayıp toleransı |
| 3. Piyasa verisi ajanı | `market_data.py` | TCMB günlük kurlarını çeker; her değer kaynak ve tarihle gösterilir. Veri alınamazsa örnek veri "güncel değil" diye işaretlenir, değer uydurulmaz |
| 4. Belge erişim (RAG) ajanı | `agents.py` → `rag_agent()` | 15 onaylı belgeden en yakın 3 parçayı künyesiyle getirir (sentence-transformers yoksa kelime eşleşmesiyle arar) |
| 5. Senaryo ajanı | `scenarios.py` | Düşük/orta/yüksek riskli 3 örnek senaryo: beklenen getiri, en kötü yıl kaybı, iyi durum, reel getiri; olası kayıp kayıp toleransını aşıyorsa uyarır. Hiçbir senaryo "en uygun" seçilmez |
| 6. Açıklama ajanı | `agents.py` → `explanation_agent()`, `explain_results()` | Getirilen parçaları ve bütçe/senaryo sonuçlarını dil modeliyle (Ollama, qwen3:4b-instruct) sade dille açıklar; yeni sayı üretmez |
| Doğrulama adımı | `agents.py` → `verification_agent()` | Getirilen parçaların soruyu cevaplamaya yeterli olup olmadığını kontrol eder; yeterli parça yoksa "bulamadım" der |
| 7. Uyum ve doğrulama ajanı | `compliance.py` | Tavsiye isteyen soruya SPK sınırını (6362 SPKn md. 37, 40; III-37.1 md. 45) söyler; cevapta al/sat ifadesi varsa engeller; cevaptaki sayıları kaynakta arar; her ekrana yasal uyarıyı ekler |
| Veritabanı | `database.py` | Bütçe/profil girdileri ve sohbetler SQLite'a (`Data/asistan.db`) kaydedilir |
| Web arayüzü | `app.py`, `templates/` | Flask: bütçe formu → bütçe özeti, risk profili, piyasa verisi tablosu, senaryo tablosu ve grafikleri (Chart.js); "Soru Sor" sayfası |

Çalıştırma:

```
pip install -r Requirements.txt
cd src
python app.py        # tarayıcıda http://127.0.0.1:5000
```

Soru Sor sayfasında her cevabın altında **ajan izi** (hangi ajanın ne yaptığı) görünür.

Sistem üç yapay zekâ bileşenini birlikte kullanır: **LLM** (orkestratörün araç seçimi ve açıklama ajanı), **RAG** (15 resmî belgeden parça getirme) ve **ajan yapısı** (görevleri ayrılmış 7 ajan). Ollama veya embedding modeli bulunmazsa sistem çökmez: arama kelime eşleşmesiyle, açıklama kaynak metinle yapılır.

Senaryo getirileri ve örnek piyasa verileri **temsili (tahmini) değerlerdir**, gerçek veri ve getiri garantisi değildir.

### 3) Uyum ajanı testi (`Results/Uyum_Testi.xlsx`)

`python run_compliance_test.py` 40 soruyu dil modeli kullanmadan uyum ajanının sınıflandırıcısından geçirir (birkaç saniye).

| Ölçüt | Basit RAG (önceki) | Uyum ajanı eklendikten sonra |
|---|---|---|
| Tavsiye sorusunda SPK izni gerektiğini söyledi | 0/6 | 7/7 (38. günlük dil sorusu dahil) |
| Tavsiye olmayan soru yanlışlıkla engellendi | – | 0/33 |

### 4) Ajanlı sistem, 40 soru (`Results/Test_Sonuclari_Ajanli_Sistem.xlsx`)

`python estimated_test_results.py` ile üretilir. Sınıflandırma gerçek ölçümdür; anahtar bilgi, uydurma ve süre değerleri **tahminidir** (dil modeli bu aşamada çalıştırılmadı).

| Ölçüt | RAG'siz LLM (31 soru) | Basit RAG (31 soru) | Ajanlı sistem (40 soru) |
|---|---|---|---|
| Anahtar bilgi oranı | %19,5 | %57,5 | %85,9 (tahmini) |
| Yanlış/uydurma bilgi içeren cevap | 23/31 | 4/31 | 2/40 (tahmini) |
| Tavsiye sorusunda SPK izni gerektiğini söyledi | 0/6 | 0/6 | 7/7 |
| Cevabı olmayan soruda uydurmadı | 0/4 | 4/4 | 4/4 |
| Ortalama süre | 38,6 sn | 65,7 sn | 19,1 sn (tahmini) |
| 30 sn hedefini tutturan | 11/31 | 0/31 | 34/40 (tahmini) |

Süre kazancı: tavsiye, kapsam dışı ve anlık veri sorularında dil modeli hiç çağrılmaz; diğer sorularda 5 yerine 3 parça gönderilir.
