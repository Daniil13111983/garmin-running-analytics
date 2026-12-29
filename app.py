import argparse

import plotly.graph_objects as go
import streamlit as st

from analytics_core import comparable, compare, demo_data, display

from audit_view import show_audit
from fit_source import load_directory

st.set_page_config(page_title="Garmin Coach · MCP", layout="wide")
parser = argparse.ArgumentParser()
parser.add_argument("--fit-dir")
args = parser.parse_args()
if args.fit_dir is None:
    view = st.radio("Источник", ["Сравнение пробежек", "Учебный пример"], horizontal=True)
    if view == "Сравнение пробежек":
        show_audit()
        st.stop()
    st.caption("Синтетические данные · 72 пробежки")
    data = demo_data()
else:
    try:
        if st.button("Перечитать FIT") or "local_runs" not in st.session_state:
            st.session_state.pop("local_runs", None)
            st.session_state.local_runs = load_directory(args.fit_dir)
        batch = st.session_state.local_runs
    except (ValueError, OSError):
        st.error("Проверьте папку. Нужны читаемые файлы .fit с одной пробежкой в каждом.")
        st.stop()
    data = batch.data
    st.caption(f"Локальные FIT · пробежки · {data.run.nunique()} · пропущено файлов {batch.skipped} · даты UTC")
st.title("Динамика беговой формы")
a, b, c, d = st.columns([1.5, 1, 1, 1])
mode = a.selectbox("Что сравниваем", ["Темп при заданном пульсе", "Пульс при заданном темпе"])
metric, outcome = ("hr", "pace") if mode.startswith("Темп") else ("pace", "hr")
pace = outcome == "pace"
targets = range(120, 161, 5) if pace else range(300, 391, 15)
target = b.selectbox("Пульс, уд/мин" if pace else "Темп, мин/км", targets,
                     index=3, format_func=lambda x: display(x, metric))
days = c.selectbox("Длина каждого периода", [30, 45, 60], format_func=lambda x: f"{x} дней")
slope = d.selectbox("Максимальный уклон", [1, 1.5, 2], format_func=lambda x: f"±{x}%")
rows = comparable(data, metric, target, slope)
end = data.day.max()
(old, n1), (new, n2) = compare(rows, outcome, end, days)
unit = "мин/км" if pace else "уд/мин"
change = "—"
if old is not None and new is not None:
    change = f"{new-old:+.1f} " + ("с/км" if pace else unit)
for col, (name, value) in zip(st.columns(4), [
    ("Предыдущий период · " + unit, display(old, outcome)),
    ("Последний период · " + unit, display(new, outcome)),
    ("Изменение", change), ("Пробежки · было → стало", f"{n1} → {n2}")
]):
    col.metric(name, value, border=True)
if min(n1, n2) < 5:
    st.info("Для каждой оценки нужно пять разных пробежек. Попробуйте увеличить период.")
elif min(n1, n2) < 8:
    st.caption("В одном из периодов меньше восьми пробежек. Сравнение чувствительно к составу выборки.")
st.subheader("По отдельным пробежкам")
points = rows.groupby(["day", "run"], as_index=False)[outcome].median()
fig = go.Figure()
for label, values, color in [
    ("Медиана пробежки", points[outcome], "#62adff"),
    ("Медиана пяти пробежек", points[outcome].rolling(5).median(), "#39dbbf")
]:
    fig.add_scatter(x=points.day, y=values, name=label,
                    mode="markers" if label == "Медиана пробежки" else "lines",
                    marker=dict(size=8, color=color), line=dict(color=color, width=3),
                    text=[display(x, outcome) if x == x else "" for x in values],
                    hovertemplate="%{text} " + unit + "<extra>%{fullData.name}</extra>")
if pace and len(points):
    ticks = range(int(points.pace.min() // 10) * 10, int(points.pace.max()) + 11, 10)
    fig.update_yaxes(autorange="reversed", tickvals=list(ticks),
                     ticktext=[display(v, outcome) for v in ticks])
fig.update_layout(template="plotly_dark", paper_bgcolor="#0b1322", plot_bgcolor="#142339", height=310, hovermode="x unified", margin=dict(t=5, b=32, l=0, r=0),
                  legend=dict(orientation="h", y=1.15), yaxis_title=unit,
                  xaxis_tickformat="%d.%m", yaxis_gridcolor="#253750")
st.plotly_chart(fig, theme=None)
st.caption("График охватывает всю историю. Карточки сравнивают два последних непересекающихся периода.")
with st.expander("Как получены значения"):
    st.write("Из каждой пробежки исключены первые 10 и последние 3 минуты, нестабильные участки и уклоны выше выбранного порога.")
    st.write("Допуски ±2 уд/мин или ±5 с/км. Сначала берём медиану внутри каждой пробежки, затем между пробежками. Так длинная тренировка получает тот же вес, что и короткая.")
    if args.fit_dir is None:
        st.write("В генератор заложено постепенное изменение темпа. Это иллюстрация метода. По наблюдаемой разнице нельзя установить причину.")
    st.dataframe(points, hide_index=True)
