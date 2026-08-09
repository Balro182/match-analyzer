from __future__ import annotations

import pandas as pd
import streamlit as st

from secondary_source import ROW_LABELS, SECONDARY_SOURCE_WEIGHTS, analyze_secondary_source_text, rows_for_display

st.set_page_config(page_title="Drugie źródło", page_icon="🧭", layout="wide")
st.title("🧭 Drugie źródło — analiza alternatywna")
st.info(
    "Ten moduł jest całkowicie niezależny od głównego analizatora. "
    "Wprowadzone tutaj dane nie zmieniają predykcji, rankingu ani zapisów z pierwszego źródła."
)

st.subheader("Dane wejściowe")
st.caption(
    "Wklej cztery wiersze w układzie: 1, X, 2, +2.5, -2.5, B1, B2. "
    "Nagłówek może być obecny albo pominięty. Pole B dla całego meczu nie jest używane."
)

example = """1\tx\t2\t+2.5\t-2.5\tB1\tB2
Wszystkie mecze\t40\t29\t32\t60\t41\t79\t75
Ostatnie 10 meczów\t40\t35\t25\t55\t45\t85\t80
Wszystkie mecze (dom vs wyjazd)\t46\t29\t25\t64\t36\t83\t75
Ostatnie 10 meczów (dom vs wyjazd)\t45\t30\t25\t65\t35\t80\t85"""

raw = st.text_area(
    "Wklej tabelę drugiego źródła",
    height=220,
    placeholder=example,
    key="secondary_source_input",
)

analyze_clicked = st.button(
    "🔎 Analizuj drugie źródło",
    type="primary",
    use_container_width=True,
    disabled=not raw.strip(),
)

with st.expander("Wagi używane przez drugie źródło"):
    weights = pd.DataFrame(
        [
            {"Zakres": ROW_LABELS[key], "Waga %": int(weight * 100)}
            for key, weight in SECONDARY_SOURCE_WEIGHTS.items()
        ]
    )
    st.dataframe(weights, use_container_width=True, hide_index=True)
    st.caption("Wagi są obecnie zamrożone: 10% / 15% / 30% / 45%.")

if analyze_clicked:
    try:
        analysis = analyze_secondary_source_text(raw)
    except ValueError as exc:
        st.session_state.pop("secondary_source_analysis", None)
        st.session_state.pop("secondary_source_analyzed_input", None)
        st.error(str(exc))
    else:
        st.session_state["secondary_source_analysis"] = analysis
        st.session_state["secondary_source_analyzed_input"] = raw

analysis = st.session_state.get("secondary_source_analysis")
analyzed_input = st.session_state.get("secondary_source_analyzed_input")

if raw.strip() and analysis is not None and analyzed_input == raw:
    st.divider()
    st.subheader("Wynik niezależnej analizy")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Kierunek 1/X/2", analysis.outcome)
    c2.metric("Total", analysis.total)
    c3.metric("BTTS", analysis.btts)
    c4.metric("Profil", analysis.profile)

    st.dataframe(
        pd.DataFrame(rows_for_display(analysis)),
        use_container_width=True,
        hide_index=True,
    )

    b1, b2 = st.columns(2)
    b1.metric("B1 — klasa", analysis.goal_bands["B1"])
    b2.metric("B2 — klasa", analysis.goal_bands["B2"])
    st.caption("Skala B1/B2: ≤60 → 0; 61–76 → 1; 77–83 → 2; 84–94 → 3; 95–100 → 4+.")
    st.caption("BTTS: TAK, gdy ważone B1 > 60 i B2 > 60; w przeciwnym razie NIE.")
    st.caption("Total: Over 2.5 od 55%; Under 2.5 od 55%; jeżeli żaden sygnał nie osiąga 55%, wynik to NEUTRAL.")

    st.subheader("Eksperymentalny ranking dokładnego wyniku")
    candidate_frame = pd.DataFrame(
        [
            {"Pozycja": index, "Wynik": score, "Typ główny": "TAK" if index == 1 else ""}
            for index, score in enumerate(analysis.candidates, 1)
        ]
    )
    st.dataframe(candidate_frame, use_container_width=True, hide_index=True)
    st.success(f"Typ główny drugiego źródła: {analysis.candidates[0]}")
    st.warning(
        "Ranking exact score jest eksperymentalny i liczony wyłącznie w tym module. "
        "Nie jest przekazywany do silnika pierwszego źródła."
    )
elif raw.strip() and analysis is not None and analyzed_input != raw:
    st.info("Dane zostały zmienione. Kliknij „Analizuj drugie źródło”, aby przeliczyć wynik.")
elif raw.strip():
    st.caption("Kliknij „Analizuj drugie źródło”, aby policzyć niezależną analizę.")
else:
    st.caption("Wklej cztery wiersze danych, a następnie kliknij „Analizuj drugie źródło”.")
