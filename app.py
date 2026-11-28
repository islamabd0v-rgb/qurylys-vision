import time
import streamlit as st
from PIL import Image
from google import genai

# Название модели: если выдаст ошибку «model not found», возьмите актуальное имя в Google AI Studio
# Если первая модель перегружена, приложение пробует следующую
MODELS = ["gemini-3.8-flash", "gemini-flash-latest", "gemini-flash-lite-latest"]

PROMPT = """Ты — ИИ-инспектор по технике безопасности на строительной площадке. Тебе дают фото объекта.
Проверь по чек-листу: 1) у каждого человека на фото есть каска; 2) есть сигнальный жилет; 3) есть перчатки; 4) обувь специальная, не открытая; 5) нет видимых дефектов конструкций и материалов; 6) нет опасных ситуаций (работа на высоте без страховки, незакрытые проёмы, мусор и препятствия на проходах, неогороженные опасные зоны).
Для каждого найденного нарушения укажи: что именно нарушено, где на фото это видно и почему это опасно. Если пункт нельзя проверить по фото (плохо видно, человек далеко), так и напиши, ничего не выдумывай.
Ответ дай в формате: «Список замечаний» (нумерованный), «Пояснение: что увидел ИИ», «Рекомендации: что исправить».
В конце добавь: «Это предварительный отчёт. Итоговое решение принимает человек.» Пиши на русском языке."""

st.set_page_config(page_title="Qurylys Vision", page_icon="🏗️")
st.title("🏗️ Qurylys Vision")
st.caption("ИИ-инспектор строительных объектов: загрузите фото и получите предварительный отчёт")

file = st.file_uploader("Загрузите фото объекта (JPG/PNG)", type=["jpg", "jpeg", "png"])

if file is not None:
    image = Image.open(file)
    st.image(image, caption="Загруженное фото", use_container_width=True)
    if st.button("Анализировать", type="primary"):
        with st.spinner("ИИ анализирует фото..."):
            try:
                client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
                report, last_error = None, None
                for attempt in range(4):
                    for model in MODELS:
                        try:
                            response = client.models.generate_content(model=model, contents=[PROMPT, image])
                            report = response.text
                            break
                        except Exception as e:
                            last_error = e
                    if report:
                        break
                    time.sleep(3 * (attempt + 1))
                if report is None:
                    raise last_error
                st.session_state["report"] = report
            except Exception as e:
                st.session_state["report"] = None
                st.error("Сервис ИИ сейчас перегружен. Подождите минуту и нажмите «Анализировать» ещё раз.")
                st.caption(f"Техническая информация: {e}")

if st.session_state.get("report"):
    st.subheader("Предварительный отчёт")
    st.markdown(st.session_state["report"])
    st.download_button("Сохранить отчёт (.txt)", st.session_state["report"], file_name="otchet_qurylys_vision.txt")
