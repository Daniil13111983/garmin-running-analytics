"""Public audit report. Uses measured archive totals only."""
import plotly.graph_objects as go
import streamlit as st

from archive_audit import GRADE_COUNTS, audit_summary, run_summary


def show_audit():
    report = run_summary()
    old, new = report["previous"], report["current"]
    st.title("Я пробежал больше. Стало ли мне тяжелее?")
    st.caption("Данные Garmin и мои оценки после тренировок · Последние 7 пробежек и 7 предыдущих в сохранённой сводке")
    for col, (key, label, unit) in zip(st.columns(3), [
        ("distance_km", "Дистанция", " км"),
        ("trimp", "Нагрузка по пульсу · TRIMP", ""),
        ("mean_rpe", "Среднее усилие · RPE", " из 10"),
    ]):
        with col.container(border=True):
            st.metric(label, f"{new[key]:.2f}{unit}".replace(".", ","))
            st.caption(f"Ранее  ·  {old[key]:.2f}{unit}".replace(".", ","))
    st.subheader("Что изменилось за эти 7 пробежек")
    change = report["change_percent"]
    distance, load = (str(change[k]).replace(".", ",") for k in ("distance_km", "trimp"))
    st.info(
        f"Дистанция выросла на {distance}%, а суммарная нагрузка по пульсу "
        f"почти не изменилась ({load}%). "
        "По моим оценкам, в среднем бежать стало легче."
    )
    st.write("**Можно ли говорить о росте формы?** В двух группах могли отличаться темп и рельеф. "
             "Следующий шаг — сравнить пульс при одинаковом темпе на ровных участках.")
    st.caption("RPE — моя оценка усилия от 1 до 10. Чем ниже балл, тем легче далась пробежка.")
    with st.expander("Технический аудит FIT"):
        show_quality()


def show_quality():
    info = audit_summary()

    st.caption("Технический аудит реального архива  ·  Сохранённые итоги одного прогона")
    for col, (name, value) in zip(st.columns(4), [
        ("Прочитано FIT", f"{info['decoded_files']} из {info['running_files']}"),
        ("Записей датчиков", f"{info['record_messages']:,}".replace(",", " ")),
        ("Дистанция", f"{info['distance_km']:,.1f}".replace(",", " ").replace(".", ",") + " км"),
        ("Ошибок чтения", info["read_errors"]),
    ]):
        col.metric(name, value, border=True)
    st.subheader("Сколько данных остаётся после фильтрации?")
    st.write("Проверку стабильности прошли 6 485 минутных участков. Для 97 из них не удалось определить уклон.")
    figures, answer = st.columns([1.45, 1])
    with figures:
        labels = [f"до {str(g).replace('.', ',')}%" for g in GRADE_COUNTS]
        minutes = [v[0] for v in GRADE_COUNTS.values()]
        fig = go.Figure(go.Bar(
            x=minutes, y=labels, orientation="h",
            marker_color=["#48dcc4", "#61adff", "#61adff"],
            text=[f"{v:,} мин".replace(",", " ") for v in minutes],
            textposition="outside", hovertemplate="%{text}<extra></extra>",
        ))
        fig.update_layout(
            height=225, margin=dict(t=0, b=0, l=0, r=0),
            xaxis=dict(range=[0, 5450], visible=False),
            yaxis=dict(autorange="reversed", tickfont_size=15),
            bargap=0.48, font_size=16,
        )
        st.plotly_chart(fig)
    with answer:
        with st.container(border=True):
            st.markdown("**Что изменится, если допустить уклон до 2% вместо 1%?**")
            extra = audit_summary(2)["extra_minutes_vs_one_percent"]
            st.metric("Дополнительные участки", f"+{extra:,} мин".replace(",", " "))
            st.write("Число пробежек остаётся прежним — 133. Более мягкий фильтр добавляет участки из тех же тренировок.")
    st.caption("Каждый порог применяется к одной и той же выборке. Результаты нельзя суммировать.")
    with st.expander("Как проверить ответ через MCP"):
        st.code("python demo_client.py --audit", language="bash")
        st.write("Клиент вызывает get_fit_audit для трёх порогов. Из 4 237 вычтите 2 583 и сравните число пробежек в обоих ответах.")
        st.json(audit_summary(2))
