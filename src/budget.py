# Bütçe hesaplama modülü (Bütçe ve profil ajanının kullandığı araç).
# Tüm hesaplar burada, sabit kurallarla yapılır; dil modeli aritmetik yapmaz.

# Acil durum fonu: aylık zorunlu giderin kaç katı olmalı
EMERGENCY_FUND_MONTHS = 6

# Kalan tutarın tamamı yatırıma ayrılmaz; bir kısmı beklenmedik harcamalar için tutulur
SAFETY_SHARE = 0.20


def calculate_budget(income, expenses, debt_payment, savings):
    """
    income       : aylık net gelir (TL)
    expenses     : aylık düzenli giderler (TL)
    debt_payment : aylık borç/kredi ödemesi (TL)
    savings      : şu an elde bulunan birikim (TL)
    """
    monthly_left = income - expenses - debt_payment

    # Acil durum fonu ihtiyacı = (gider + borç) x 6 ay
    emergency_need = (expenses + debt_payment) * EMERGENCY_FUND_MONTHS
    emergency_gap = max(emergency_need - savings, 0)

    # Birikimin acil durum fonunu aşan kısmı yatırım için kullanılabilir
    usable_savings = max(savings - emergency_need, 0)

    warnings = []

    if monthly_left <= 0:
        monthly_investable = 0
        warnings.append("Aylık giderleriniz gelirinize eşit veya fazla. Önce bütçe dengesini sağlamanız gerekir.")
    elif emergency_gap > 0:
        # Acil durum fonu tamamlanmadan aylık kalan tutar önce bu fona gider
        monthly_investable = 0
        months = emergency_gap / monthly_left
        warnings.append(
            f"Acil durum fonunuzda {emergency_gap:,.0f} TL açık var. "
            f"Aylık kalan tutarla yaklaşık {months:.1f} ayda tamamlanır; bu sürede yatırıma ayrılabilir tutar 0 kabul edildi."
        )
    else:
        monthly_investable = monthly_left * (1 - SAFETY_SHARE)

    if debt_payment > income * 0.40:
        warnings.append("Borç ödemeniz gelirinizin %40'ından fazla. Yüksek borç yükü riskli yatırımları uygunsuz kılabilir.")

    return {
        "income": income,
        "expenses": expenses,
        "debt_payment": debt_payment,
        "savings": savings,
        "monthly_left": monthly_left,
        "emergency_need": emergency_need,
        "emergency_gap": emergency_gap,
        "usable_savings": usable_savings,
        "monthly_investable": round(monthly_investable, 2),
        "warnings": warnings,
    }


if __name__ == "__main__":
    print(calculate_budget(income=45000, expenses=25000, debt_payment=5000, savings=100000))
