
import streamlit as st
import pandas as pd
import altair as alt

st.title("Flow Time Dashboard")

uploaded_file = st.file_uploader("Upload Flow Time CSV", type="csv")
if uploaded_file:
    df = pd.read_csv(uploaded_file, parse_dates=["CreatedDate", "ClosedDate"])
    st.write("Sample Data", df.head())

    st.subheader("Flow Time Distribution (Days)")
    chart = alt.Chart(df).mark_bar().encode(
        alt.X("FlowTimeDays:Q", bin=alt.Bin(maxbins=30), title="Flow Time (Days)"),
        y='count()',
    ).properties(width=700)
    st.altair_chart(chart, use_container_width=True)
