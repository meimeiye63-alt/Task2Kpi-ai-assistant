import streamlit as st
import pandas as pd
from google import genai

# page
st.set_page_config(
    page_title="E-Commerce KPI Dashboard",
    layout="wide")

# title
st.title("E-Commerce KPI Dashboard")
# read data
from pathlib import Path

df = pd.read_csv(Path(__file__).parent / "orders.csv")


# region filter
regions = ["All Regions"] + sorted(df["region"].unique().tolist())
# uni获取所有不同地区
# toli change region --> table
# sorted 按字母排列

selected_region = st.selectbox("Select Region", regions)
# sele 下拉


# data by selected region
if selected_region != "All Regions":
    df = df[df["region"] == selected_region].copy()


# Select yesterday order
yesterday = df[df["days_ago"] == 0]
# - 0 yesterday, 1 the day before yesterday

# calculate KPIs
total_revenue = yesterday["revenue"].sum()
number_of_orders = yesterday["order_id"].nunique()

average_order_value = (
    total_revenue / number_of_orders
    if number_of_orders > 0 else 0
)
# nunique() count different order

# display
st.subheader("Yesterday's Performance")

col1, col2, col3 = st.columns(3)
# 三个并排的数据

col1.metric("Total Revenue", f"€{total_revenue:,.2f}")
col2.metric("Number of Orders", number_of_orders)
col3.metric("Average Order Value", f"€{average_order_value:,.2f}")

# today date
df["date"] = (
    pd.Timestamp.now(tz="Europe/Berlin").normalize().tz_localize(None) #current time norma将时间归零
    - pd.to_timedelta(df["days_ago"] + 1, unit="D") # pd 将天数转化为时间差
)

# calculate daily revenue
daily_revenue = df.groupby("date")["revenue"].sum() # gro按日期对订单分组

# line chart
st.subheader("Daily Revenue - Last 30 Days")
st.line_chart(daily_revenue)

# calculate revenue by product category
category_revenue = yesterday.groupby("category")["revenue"].sum() # 每个类别的销售总额

# bar chart
st.subheader("Yesterday's Revenue by Product Category")
st.bar_chart(category_revenue)

# repare sales data for AI
ai_df = pd.read_csv(Path(__file__).parent / "orders.csv")

# convert relative days into dates
ai_today = pd.Timestamp.now(
    tz="Europe/Berlin"
).normalize().tz_localize(None)

ai_df["date"] = ai_today - pd.to_timedelta(
    ai_df["days_ago"] + 1, unit="D"
)

# a sales data by date, region and category
sales_summary = ai_df.groupby(
    ["date", "region", "category"]
)["revenue"].sum().round(2).reset_index()

# convert sales data into text
data_context = sales_summary.to_csv(index=False)
# AI instructions
system_prompt = f"""
You are an AI business assistant for an e-commerce store.

Today's date is {ai_today.date()}.
All revenue values are in euros (EUR).

Use the sales data provided below to answer questions.

You can analyze:
- Revenue over the last 30 days
- Revenue over the last 7 days
- Revenue during the previous calendar week
- Revenue by product category
- Revenue by region
- Combinations of time periods, categories and regions

Rules:
- Only use the provided sales data.
- Never invent revenue figures.
- Clearly state the selected time period.
- Round monetary values to two decimal places.
- Present breakdowns using Markdown tables.
- If the requested data is unavailable, explain this.
- Last week means the previous Monday to Sunday.
- Exclude today from rolling historical periods.

Sales data:
{data_context}
"""


# AI Assistant
client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

st.divider()
st.subheader("AI Business Assistant")
st.write("Ask questions about your sales data.")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask me about your sales..."):

    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate AI response
    with st.spinner("Thinking..."):
        try:
            result = client.models.generate_content(
    model="gemini-4-hydrogen",
    contents=prompt,
    config={
        "system_instruction": system_prompt
    }
)
            response = result.text or "No response received."

        except Exception as e:
            error_code = getattr(e, "code", "Unknown")
            error_status = getattr(e, "status", "Unknown")
            response = (
                f"API Error: {error_code} - {error_status}"
                f" ({type(e).__name__})"
            )

    with st.chat_message("assistant"):
        st.markdown(response)

    st.session_state.messages.append(
        {"role": "assistant", "content": response}
    )

    st.session_state.messages.append(
        {"role": "assistant", "content": response}
    )
# append 将新消息添加到历史
