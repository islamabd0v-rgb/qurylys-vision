import time
import streamlit as st
from PIL import Image
from google import genai

PREFERRED = ["gemini-3.8-flash"]

PROMPT = """Ты — ИИ-инспектор по технике безопасности на строительной площадке. Тебе дают фото объекта.
Проверь по чек-листу: 1) у каждого человека на фото есть каска; 2) есть сигнальный жилет; 3) есть перчатки; 4) обувь специальная, не открытая; 5) нет видимых дефектов конструкций и материалов; 6) нет опасных ситуаций (работа на высоте без страховки, незакрытые проёмы, мусор и препятствия на проходах, неогороженные опасные зоны).
Для каждого найденного нарушения укажи: что именно нарушено, где на фото это видно и почему это опасно. Если пункт нельзя проверить по фото (плохо видно, человек далеко), так и напиши, ничего не выдумывай. Оценивай только то, что реально видно на фото: не делай выводов о частях здания, которых нет в кадре, и не предполагай, кто эти люди и чем они занимаются. Если нарушение видно только на части снимка, так и укажи.
Ответ дай в формате: «Список замечаний» (нумерованный), «Пояснение: что увидел ИИ», «Рекомендации: что исправить».
В конце добавь: «Это предварительный отчёт. Итоговое решение принимает человек.» Пиши на русском языке."""


def flash_models(client):
    """Список доступных ключу моделей Flash, которые умеют generateContent."""
    names = []
    try:
        for m in client.models.list():
            actions = getattr(m, "supported_actions", None) or []
            n = (m.name or "").replace("models/", "")
            if "flash" in n and "generateContent" in actions and not any(x in n for x in ("image", "tts", "live", "audio", "lite")):
                names.append(n)
    except Exception:
        pass
    return names


st.set_page_config(page_title="Qurylys Vision", page_icon="🏗️")
st.title("🏗️ Qurylys Vision")
st.caption("ИИ-инспектор строительных объектов: загрузите фото и получите предварительный отчёт")

file = st.file_uploader("Загрузите фото объекта (JPG/PNG)", type=["jpg", "jpeg", "png"])

if file is not None:
    image = Image.open(file)
    image.thumbnail((1600, 1600))  # уменьшаем фото, чтобы ИИ отвечал быстрее
    st.image(image, caption="Загруженное фото", use_container_width=True)
    if st.button("Анализировать", type="primary"):
        st.session_state["report"] = None
        st.session_state["errors"] = []
        with st.spinner("ИИ анализирует фото..."):
            client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
            candidates = list(PREFERRED)
            for attempt in range(2):
                for model in candidates:
                    try:
                        response = client.models.generate_content(model=model, contents=[PROMPT, image])
                        st.session_state["report"] = response.text
                        break
                    except Exception as e:
                        st.session_state["errors"].append(f"{model}: {str(e)[:120]}")
                if st.session_state["report"]:
                    break
                if attempt == 0:
                    # если основная модель недоступна, берём любые доступные Flash-модели
                    for n in flash_models(client)[:3]:
                        if n not in candidates:
                            candidates.append(n)
                time.sleep(2)

if st.session_state.get("report"):
    st.subheader("Предварительный отчёт")
    st.markdown(st.session_state["report"])
    st.download_button("Сохранить отчёт (.txt)", st.session_state["report"], file_name="otchet_qurylys_vision.txt")
elif st.session_state.get("errors"):
    st.error("Не удалось получить ответ ИИ. Подождите минуту и нажмите «Анализировать» ещё раз.")
    st.caption("Техническая информация: " + " | ".join(st.session_state["errors"]))
