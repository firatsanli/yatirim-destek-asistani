# Flask web uygulaması: Yapay Zekâ Destekli Yatırım Karar Asistanı
# Çalıştırma:  cd src  ->  python app.py  ->  tarayıcıda http://127.0.0.1:5000

from flask import Flask, render_template, request

from agents import answer_question, explain_results
from budget import calculate_budget
from compliance import DISCLAIMER
from database import save_chat, save_profile
from market_data import get_market_data
from risk_profile import LOSS_TOLERANCE_OPTIONS, QUESTIONS, calculate_risk_profile
from scenarios import ASSET_ASSUMPTIONS, calculate_all_scenarios

app = Flask(__name__)


def number(name):
    # Formdan gelen sayıyı oku; boş veya hatalıysa 0 kabul et
    try:
        return max(float(request.form.get(name, 0) or 0), 0)
    except ValueError:
        return 0


@app.route("/")
def home():
    return render_template("index.html", questions=QUESTIONS,
                           tolerances=LOSS_TOLERANCE_OPTIONS, disclaimer=DISCLAIMER)


@app.route("/sonuc", methods=["POST"])
def result():
    # 1) Bütçe ve profil ajanı
    budget = calculate_budget(number("income"), number("expenses"), number("debt_payment"), number("savings"))
    risk = calculate_risk_profile({key: request.form.get(key, 1) for key, _, _ in QUESTIONS})
    loss_tolerance = int(request.form.get("loss_tolerance", 10))

    # 2) Piyasa verisi ajanı
    market = get_market_data()
    inflation = next((m["value"] for m in market if m["name"].startswith("TÜFE")), None)

    # 3) Senaryo ajanı: bir yıllık yatırılabilir tutar = kullanılabilir birikim + 12 x aylık tutar
    amount = budget["usable_savings"] + budget["monthly_investable"] * 12
    scenarios = calculate_all_scenarios(amount, loss_tolerance, inflation) if amount > 0 else {}

    # 4) Açıklama ajanı + uyum ajanı: sonuçları sade dille anlatır
    explanation, explanation_warnings = explain_results(budget, risk, loss_tolerance, scenarios)

    save_profile(budget, risk, loss_tolerance)

    return render_template("result.html", budget=budget, risk=risk, loss_tolerance=loss_tolerance,
                           market=market, amount=amount, scenarios=scenarios,
                           assets=list(ASSET_ASSUMPTIONS.keys()), explanation=explanation,
                           explanation_warnings=explanation_warnings, disclaimer=DISCLAIMER)


@app.route("/sohbet", methods=["GET", "POST"])
def chat():
    answer = None
    if request.method == "POST":
        question = request.form.get("question", "").strip()
        if question:
            answer = answer_question(question)
            save_chat(answer)
    return render_template("chat.html", answer=answer, disclaimer=DISCLAIMER)


if __name__ == "__main__":
    app.run(debug=True)
