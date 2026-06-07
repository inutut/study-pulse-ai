import os
import time
import pandas as pd
import requests
import streamlit as st

BACKEND_URL = os.getenv("UI_BACKEND_URL", "http://api:8000")

st.set_page_config(page_title="Study Pulse AI", layout="wide")
st.title("Study Pulse AI")
st.caption("Сервис для быстрой оценки учебного конспекта: предмет, сложность, время повторения и мини-вопросы.")

sample = """Критерий Пирсона используется для проверки согласия эмпирического распределения с теоретическим. Сначала формулируется гипотеза H0, затем вычисляются ожидаемые частоты np_i. Если ожидаемые частоты малы, интервалы объединяются. После этого находится статистика chi-square и сравнивается с критическим значением."""

tab_submit, tab_history = st.tabs(["Проверить конспект", "История"])

with tab_submit:
    title = st.text_input("Название материала", value="Критерий согласия Пирсона")
    text = st.text_area("Фрагмент конспекта", value=sample, height=220)

    if st.button("Оценить материал", type="primary"):
        try:
            response = requests.post(f"{BACKEND_URL}/api/v1/notes", json={"title": title, "text": text}, timeout=10)
            response.raise_for_status()
            assessment_id = response.json()["assessment_id"]
            placeholder = st.empty()
            progress = st.progress(0)
            for step in range(40):
                result = requests.get(f"{BACKEND_URL}/api/v1/notes/{assessment_id}", timeout=10).json()
                progress.progress(min(100, (step + 1) * 3))
                placeholder.info(f"Статус: {result['status']}")
                if result["status"] in {"done", "failed"}:
                    break
                time.sleep(1)
            progress.progress(100)

            if result["status"] == "done":
                left, right = st.columns(2)
                left.metric("Предмет", result.get("subject"))
                right.metric("Сложность", result.get("difficulty"))
                st.metric("Оценка времени повторения", f"{result.get('workload_minutes')} мин")
                st.write("Ключевые термины:", ", ".join(result.get("keywords") or []))
                st.subheader("Мини-вопросы для самопроверки")
                for item in result.get("quiz_items") or []:
                    st.markdown(f"**Вопрос:** {item['question']}  \n**Ожидаемый ответ:** {item['expected_answer']}")
                chart = pd.DataFrame({"metric": ["workload_minutes"], "value": [result.get("workload_minutes") or 0]})
                st.bar_chart(chart.set_index("metric"))
            else:
                st.error(result.get("error") or "Задача завершилась с ошибкой")
        except requests.exceptions.RequestException:
            st.error("Сервис временно недоступен. Попробуйте позже.")

with tab_history:
    try:
        history = requests.get(f"{BACKEND_URL}/api/v1/history", timeout=10).json()
        if not history:
            st.info("История пока пустая")
        else:
            df = pd.DataFrame(history)
            st.dataframe(df[["title", "status", "subject", "difficulty", "workload_minutes"]], use_container_width=True)
    except requests.exceptions.RequestException:
        st.warning("Не удалось получить историю")

