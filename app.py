from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


DATA_FILE = Path(__file__).with_name("data.csv")
INK = "#1c302c"
GREEN = "#347b62"
CORAL = "#d76e50"


st.set_page_config(page_title="Retail Sales | Python Dashboard", page_icon="📊", layout="wide")

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=DM+Serif+Display&display=swap');
        :root { --ink: #f0f3ef; --green: #77bd9b; --coral: #f0936d; --paper: #1c1c1c; --panel: #000000; --muted: #a7b2aa; --line: #303632; }
        .stApp { background: var(--paper); color: var(--ink); }
      [data-testid="stHeader"] { background: transparent; }
        [data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--line); }
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      h1, h2, h3 { color: var(--ink); }
        h1 { font-family: 'DM Serif Display', Georgia, serif; font-size: 2.45rem !important; font-weight: 400 !important; }
        [data-testid="stMetric"] { background: var(--panel); padding: 18px 20px; border: 1px solid var(--line); border-radius: 6px; }
        [data-testid="stMetricLabel"] { color: var(--muted); }
        [data-testid="stMetricValue"] { color: var(--ink); font-size: 21px !important; white-space: nowrap; }
        div[data-testid="stPlotlyChart"] { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 8px; }
        .eyebrow { color: var(--green); font-size: 0.75rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; }
        .subtitle { color: var(--muted); margin-top: -0.8rem; }
        .hero { background: #10251e; color: #f4f6ef; border-radius: 8px; padding: 28px 32px 26px; margin: 0 0 18px; border-bottom: 5px solid #c5d957; }
        .hero-kicker { color: #c5d957; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.13em; text-transform: uppercase; margin: 0 0 8px; }
        .hero-title { color: #f4f6ef; font: 400 2.45rem 'DM Serif Display', Georgia, serif; margin: 0; }
        .hero-copy { color: #c7d2ca; margin: 6px 0 0; }
        div.stButton > button { min-height: 44px; border-radius: 6px; font-weight: 700; transition: background-color 140ms ease, transform 140ms ease; }
        div.stButton > button[kind="secondary"] { background-color: #000 !important; border: 1px solid #39433d !important; color: #f0f3ef !important; }
        div.stButton > button[kind="secondary"] p { color: #f0f3ef !important; }
        div.stButton > button[kind="primary"] { background-color: #347b62 !important; border-color: #347b62 !important; color: #fff !important; }
        div.stButton > button[kind="primary"] p { color: #fff !important; }
        div.stButton > button:hover { transform: translateY(-1px); border-color: #347b62 !important; }
        .section-label { color: var(--muted); font-size: 0.8rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; }
      footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading transaction data...")
def load_data():
    data = pd.read_csv(DATA_FILE, encoding="latin1")
    data["InvoiceNo"] = data["InvoiceNo"].astype(str).str.strip()
    data["InvoiceDate"] = pd.to_datetime(data["InvoiceDate"], errors="coerce")
    data["Quantity"] = pd.to_numeric(data["Quantity"], errors="coerce")
    data["UnitPrice"] = pd.to_numeric(data["UnitPrice"], errors="coerce")
    data["Country"] = data["Country"].fillna("Unknown")
    data["Description"] = data["Description"].fillna("(No description)").str.strip()

    is_cancelled = data["InvoiceNo"].str.upper().str.startswith("C")
    is_sale = (~is_cancelled) & (data["Quantity"] > 0) & (data["UnitPrice"] > 0)
    is_return = (is_cancelled | (data["Quantity"] < 0)) & (data["UnitPrice"] > 0)
    data["Revenue"] = (data["Quantity"] * data["UnitPrice"]).where(is_sale, 0)
    data["ReturnValue"] = (data["Quantity"].abs() * data["UnitPrice"]).where(is_return, 0)
    data["IsSale"] = is_sale
    return data


def pounds(value):
    return "£{:,.0f}".format(value)


def compact_pounds(value):
    if abs(value) >= 1000000:
        return "£{:.2f}M".format(value / 1000000)
    if abs(value) >= 10000:
        return "£{:.1f}K".format(value / 1000)
    return pounds(value)


def choose_view(view):
    st.session_state.active_view = view


def choose_metric(metric):
    st.session_state.active_metric = metric


def ranked_data(frame, dimensions, metric):
    if metric == "Revenue":
        result = frame.groupby(dimensions, as_index=False)["Revenue"].sum()
        result = result.rename(columns={"Revenue": "Value"})
    elif metric == "Units":
        result = frame.groupby(dimensions, as_index=False)["Quantity"].sum()
        result = result.rename(columns={"Quantity": "Value"})
    else:
        result = frame.groupby(dimensions, as_index=False)["InvoiceNo"].nunique()
        result = result.rename(columns={"InvoiceNo": "Value"})
    return result


def metric_label(metric):
    return {"Revenue": "Revenue (£)", "Units": "Units sold", "Orders": "Orders"}[metric]


def ranked_chart(frame, label_column, metric, color, height=360):
    chart = px.bar(frame, x="Value", y=label_column, orientation="h")
    chart.update_traces(marker_color=color, hovertemplate="%{y}<br>%{x:,.0f}<extra></extra>")
    chart.update_layout(
        height=height,
        margin=dict(l=8, r=12, t=8, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#000000",
        showlegend=False,
        xaxis_title=metric_label(metric),
        yaxis_title=None,
        font=dict(family="DM Sans, sans-serif", color=INK),
    )
    chart.update_xaxes(showgrid=True, gridcolor="#edf0eb", tickprefix="£" if metric == "Revenue" else "")
    chart.update_yaxes(showgrid=False)
    return chart


if not DATA_FILE.exists():
    st.error("The bundled data.csv file is missing. Put the transaction CSV beside app.py and reload.")
    st.stop()

data = load_data()
sales = data[data["IsSale"] & data["InvoiceDate"].notna()].copy()
returns = data[(data["ReturnValue"] > 0) & data["InvoiceDate"].notna()].copy()

if sales.empty:
    st.error("No valid sales rows were found in data.csv.")
    st.stop()

first_day = sales["InvoiceDate"].min().date()
last_day = sales["InvoiceDate"].max().date()
countries = sorted(sales["Country"].dropna().unique().tolist())

st.sidebar.markdown("<p class='eyebrow'>Dashboard filters</p>", unsafe_allow_html=True)
date_selection = st.sidebar.date_input(
    "Invoice date",
    value=(first_day, last_day),
    min_value=first_day,
    max_value=last_day,
)
if isinstance(date_selection, (tuple, list)):
    if len(date_selection) == 2:
        start_date, end_date = date_selection
    elif len(date_selection) == 1:
        start_date = end_date = date_selection[0]
    else:
        start_date, end_date = first_day, last_day
else:
    start_date = end_date = date_selection

selected_countries = st.sidebar.multiselect("Country", countries, default=countries)
start_time = pd.Timestamp(start_date)
end_time = pd.Timestamp(end_date) + pd.Timedelta(days=1)

sales_mask = sales["InvoiceDate"].ge(start_time) & sales["InvoiceDate"].lt(end_time)
returns_mask = returns["InvoiceDate"].ge(start_time) & returns["InvoiceDate"].lt(end_time)
if selected_countries:
    sales_mask &= sales["Country"].isin(selected_countries)
    returns_mask &= returns["Country"].isin(selected_countries)
else:
    sales_mask &= False
    returns_mask &= False

filtered_sales = sales.loc[sales_mask].copy()
filtered_returns = returns.loc[returns_mask].copy()
total_revenue = filtered_sales["Revenue"].sum()
order_count = filtered_sales["InvoiceNo"].nunique()
customer_count = filtered_sales["CustomerID"].nunique()
average_order = total_revenue / order_count if order_count else 0
units_sold = filtered_sales["Quantity"].sum()
return_value = filtered_returns["ReturnValue"].sum()

st.markdown(
    "<section class='hero'><p class='hero-kicker'>Online retail · 2010–2011</p>"
    "<p class='hero-title'>Retail, at a glance.</p>"
    "<p class='hero-copy'>Follow revenue, orders, products, and markets across every filtered sale.</p></section>",
    unsafe_allow_html=True,
)

if "active_view" not in st.session_state:
    st.session_state.active_view = "Overview"
if "active_metric" not in st.session_state:
    st.session_state.active_metric = "Revenue"

view_names = ["Overview", "Products", "Markets", "Transactions"]
view_cols = st.columns(4)
for index, view in enumerate(view_names):
    with view_cols[index]:
        st.button(
            view,
            key="view_" + view,
            type="primary" if st.session_state.active_view == view else "secondary",
            width="stretch",
            on_click=choose_view,
            args=(view,),
        )

metric_cols = st.columns(5)
metric_cols[0].metric("Sales revenue", compact_pounds(total_revenue))
metric_cols[1].metric("Orders", "{:,.0f}".format(order_count))
metric_cols[2].metric("Average order", compact_pounds(average_order))
metric_cols[3].metric("Customers", "{:,.0f}".format(customer_count))
metric_cols[4].metric("Returns", compact_pounds(return_value))

st.markdown("<p class='section-label'>Analyze by</p>", unsafe_allow_html=True)
metric_cols = st.columns(3)
for index, metric in enumerate(["Revenue", "Units", "Orders"]):
    with metric_cols[index]:
        st.button(
            metric,
            key="metric_" + metric,
            type="primary" if st.session_state.active_metric == metric else "secondary",
            width="stretch",
            on_click=choose_metric,
            args=(metric,),
        )

active_view = st.session_state.active_view
active_metric = st.session_state.active_metric

if filtered_sales.empty:
    st.info("No sales match these filters. Adjust the date range or select one or more countries.")
else:
    if active_view == "Overview":
        st.markdown("### Monthly {}".format(metric_label(active_metric).lower()))
        monthly_sales = filtered_sales.assign(Month=filtered_sales["InvoiceDate"].dt.to_period("M").dt.to_timestamp())
        monthly = ranked_data(monthly_sales, ["Month"], active_metric)
        trend = px.area(monthly, x="Month", y="Value", markers=True)
        trend.update_traces(line_color=GREEN, fillcolor="rgba(52,123,98,0.16)", marker_color=CORAL)
        trend.update_layout(
            height=330,
            margin=dict(l=12, r=12, t=18, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#000000",
            showlegend=False,
            xaxis_title=None,
            yaxis_title=metric_label(active_metric),
            font=dict(family="DM Sans, sans-serif", color=INK),
            hovermode="x unified",
        )
        trend.update_xaxes(showgrid=False)
        trend.update_yaxes(gridcolor="#edf0eb", tickprefix="£" if active_metric == "Revenue" else "")
        st.plotly_chart(trend, width="stretch")

        left, right = st.columns(2)
        country_rank = ranked_data(filtered_sales, ["Country"], active_metric).nlargest(10, "Value").sort_values("Value")
        product_rank = ranked_data(filtered_sales, ["StockCode", "Description"], active_metric).nlargest(10, "Value").sort_values("Value")
        product_rank["Product"] = product_rank["Description"].str.slice(0, 39)
        with left:
            st.markdown("### Leading countries")
            st.plotly_chart(ranked_chart(country_rank, "Country", active_metric, GREEN), width="stretch")
        with right:
            st.markdown("### Best-selling products")
            st.plotly_chart(ranked_chart(product_rank, "Product", active_metric, CORAL), width="stretch")

    elif active_view == "Products":
        st.markdown("### Product performance")
        product_rank = ranked_data(filtered_sales, ["StockCode", "Description"], active_metric)
        product_rank["Product"] = product_rank["Description"].str.slice(0, 45)
        product_rank = product_rank.nlargest(20, "Value").sort_values("Value")
        st.plotly_chart(ranked_chart(product_rank, "Product", active_metric, CORAL, height=560), width="stretch")
        st.dataframe(
            product_rank.sort_values("Value", ascending=False).drop(columns=["Product"]),
            width="stretch",
            hide_index=True,
            column_config={"Value": st.column_config.NumberColumn(metric_label(active_metric), format="£%.2f" if active_metric == "Revenue" else "%d")},
        )

    elif active_view == "Markets":
        st.markdown("### Market performance")
        country_rank = ranked_data(filtered_sales, ["Country"], active_metric).nlargest(20, "Value").sort_values("Value")
        left, right = st.columns(2)
        with left:
            st.plotly_chart(ranked_chart(country_rank, "Country", active_metric, GREEN, height=560), width="stretch")
        with right:
            st.markdown("#### Returns by country")
            if filtered_returns.empty:
                st.info("No returns match the current filters.")
            else:
                return_rank = (
                    filtered_returns.groupby("Country", as_index=False)["ReturnValue"]
                    .sum()
                    .rename(columns={"ReturnValue": "Value"})
                    .nlargest(20, "Value")
                    .sort_values("Value")
                )
                return_chart = ranked_chart(return_rank, "Country", "Revenue", CORAL, height=560)
                return_chart.update_layout(xaxis_title="Returns (£)")
                st.plotly_chart(return_chart, width="stretch")

    else:
        st.markdown("### Transaction detail")
        st.caption("Sales exclude cancelled invoices, returns, and nonpositive prices. Returns are shown separately above.")
        search_text = st.text_input("Search invoice, product, or country", placeholder="For example: 536365 or France")
        transaction_rows = filtered_sales
        if search_text.strip():
            search_term = search_text.strip()
            matches = (
                transaction_rows["InvoiceNo"].str.contains(search_term, case=False, na=False)
                | transaction_rows["Description"].str.contains(search_term, case=False, na=False)
                | transaction_rows["Country"].str.contains(search_term, case=False, na=False)
            )
            transaction_rows = transaction_rows[matches]
        detail_cols = ["InvoiceNo", "InvoiceDate", "StockCode", "Description", "Quantity", "UnitPrice", "Revenue", "CustomerID", "Country"]
        st.dataframe(
            transaction_rows[detail_cols].sort_values("InvoiceDate", ascending=False).head(1000),
            width="stretch",
            hide_index=True,
            column_config={
                "InvoiceDate": st.column_config.DatetimeColumn("Invoice date", format="YYYY-MM-DD HH:mm"),
                "UnitPrice": st.column_config.NumberColumn("Unit price (£)", format="£%.2f"),
                "Revenue": st.column_config.NumberColumn("Revenue (£)", format="£%.2f"),
                "Quantity": st.column_config.NumberColumn("Units", format="%d"),
            },
        )
        st.download_button(
            "Download filtered sales CSV",
            transaction_rows[detail_cols].to_csv(index=False).encode("utf-8"),
            file_name="filtered_sales.csv",
            mime="text/csv",
        )
        st.caption("Showing up to 1,000 latest matching rows. Customer count excludes missing customer IDs.")