import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# ---------------- Page Setup ----------------
st.set_page_config(page_title="Inventory Analytics & Reorder Optimizer", page_icon="📦", layout="wide")

# Custom CSS for sleek cards and badges
st.markdown(
    '''
    <style>
        .metric-card {
            border-radius: 16px;
            padding: 16px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
            background: white;
            border: 1px solid rgba(0,0,0,0.05);
        }
        .badge {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            border: 1px solid rgba(0,0,0,0.1);
            background: #f7f7f7;
        }
        .badge.A { background: #e6f4ea; }
        .badge.B { background: #fff7e6; }
        .badge.C { background: #fdecec; }
        .section-title { font-weight: 700; font-size: 1.4rem; margin-top: 6px; }
        .subtle { color: #666; }
    </style>
    ''',
    unsafe_allow_html=True
)

# ---------------- Sidebar ----------------
st.sidebar.header("⚙️ Controls")
st.sidebar.write("Keep it simple: upload your CSV or use sample data, then explore insights.")

data_source = st.sidebar.radio("Data Source", ["Use sample data", "Upload CSV"])

if data_source == "Upload CSV":
    uploaded = st.sidebar.file_uploader("Upload CSV with columns: item_id, item_name, category, current_stock, monthly_sales, unit_cost, lead_time_days, safety_stock", type=["csv"])
    if uploaded is not None:
        df = pd.read_csv(uploaded)
    else:
        st.stop()
else:
    df = pd.read_csv("sample_inventory.csv")

# Basic validation / normalization
required_cols = ["item_id","item_name","category","current_stock","monthly_sales","unit_cost","lead_time_days","safety_stock"]
for col in required_cols:
    if col not in df.columns:
        st.error(f"Missing required column: **{col}**")
        st.stop()

# Clean up types
numeric_cols = ["current_stock","monthly_sales","unit_cost","lead_time_days","safety_stock"]
for c in numeric_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

# Sidebar filters
categories = ["All"] + sorted(df["category"].astype(str).unique().tolist())
category_choice = st.sidebar.selectbox("Filter by Category", categories)
show_reco = st.sidebar.toggle("Show reorder recommendations", value=True)
st.sidebar.write("")
st.sidebar.write("💡 Tip: Hover on charts for details.")

# Filter
df_view = df.copy()
if category_choice != "All":
    df_view = df_view[df_view["category"] == category_choice]

# Derived metrics
df_view["monthly_revenue"] = df_view["monthly_sales"] * df_view["unit_cost"]
total_items = int(df_view["item_id"].nunique())
total_stock = int(df_view["current_stock"].sum())
total_monthly_sales = int(df_view["monthly_sales"].sum())
total_monthly_revenue = float(df_view["monthly_revenue"].sum())

# ABC analysis by cumulative revenue share
df_abc = df_view.sort_values("monthly_revenue", ascending=False).reset_index(drop=True)
cum_rev = df_abc["monthly_revenue"].cumsum()
total_rev = df_abc["monthly_revenue"].sum() or 1e-9
df_abc["cum_share"] = cum_rev / total_rev

def abc_class(s):
    if s <= 0.7: return "A"
    elif s <= 0.9: return "B"
    return "C"

df_abc["ABC"] = df_abc["cum_share"].apply(abc_class)

# Reorder logic
# demand during lead time = (monthly_sales/30) * lead_time_days
df_abc["demand_lead"] = (df_abc["monthly_sales"] / 30.0) * df_abc["lead_time_days"]
df_abc["reorder_point"] = df_abc["demand_lead"] + df_abc["safety_stock"]
df_abc["suggested_order"] = (df_abc["reorder_point"] - df_abc["current_stock"]).clip(lower=0).round().astype(int)
df_abc["needs_reorder"] = df_abc["current_stock"] < df_abc["reorder_point"]

# KPI Cards
st.markdown("### 📦 Inventory Analytics & Reorder Optimizer")
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    st.markdown('<div class="metric-card">🧾<div class="subtle">Total Items</div><div class="section-title">{}</div></div>'.format(total_items), unsafe_allow_html=True)
with kpi2:
    st.markdown('<div class="metric-card">📦<div class="subtle">Total Stock</div><div class="section-title">{}</div></div>'.format(total_stock), unsafe_allow_html=True)
with kpi3:
    st.markdown('<div class="metric-card">🛒<div class="subtle">Monthly Sales (units)</div><div class="section-title">{}</div></div>'.format(total_monthly_sales), unsafe_allow_html=True)
with kpi4:
    st.markdown('<div class="metric-card">💰<div class="subtle">Monthly Revenue</div><div class="section-title">${:,.2f}</div></div>'.format(total_monthly_revenue), unsafe_allow_html=True)

st.divider()

# Charts
left, right = st.columns(2)

with left:
    st.subheader("🔤 ABC Analysis (by revenue)")
    abc_counts = df_abc["ABC"].value_counts().reindex(["A","B","C"]).fillna(0).astype(int).reset_index()
    abc_counts.columns = ["ABC","count"]
    fig_abc = px.bar(abc_counts, x="ABC", y="count", text="count", height=380)
    fig_abc.update_traces(textposition="outside")
    fig_abc.update_layout(xaxis_title="", yaxis_title="Items", margin=dict(t=30,b=0,l=0,r=0))
    st.plotly_chart(fig_abc, use_container_width=True)

with right:
    st.subheader("🥧 Stock by Category")
    cat = df_view.groupby("category", as_index=False)["current_stock"].sum()
    fig_cat = px.pie(cat, names="category", values="current_stock", height=380, hole=0.35)
    fig_cat.update_layout(margin=dict(t=30,b=0,l=0,r=0))
    st.plotly_chart(fig_cat, use_container_width=True)

# Reorder table
st.subheader("🚦 Reorder Recommendations")
if show_reco:
    to_show = df_abc[["item_id","item_name","category","ABC","current_stock","monthly_sales","unit_cost","lead_time_days","safety_stock","reorder_point","suggested_order","needs_reorder"]].copy()
    to_show["badge"] = to_show["ABC"].apply(lambda x: f'<span class="badge {x}">{x}</span>')
    to_show = to_show.rename(columns={"badge":"ABC Badge"})

    st.dataframe(
        to_show.drop(columns=["ABC"]).assign(ABC=to_show["ABC Badge"]),
        use_container_width=True,
        column_config={
            "ABC": st.column_config.Column("ABC", help="ABC class (A=most important)")
        },
        hide_index=True
    )

    # Download
    csv_bytes = to_show.drop(columns=["ABC Badge"]).to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download recommendations CSV", data=csv_bytes, file_name="reorder_recommendations.csv", mime="text/csv")
else:
    st.info("Turn on 'Show reorder recommendations' in the sidebar to see suggested orders.")

with st.expander("📄 Data Preview"):
    st.dataframe(df_view, use_container_width=True)

with st.expander("ℹ️ How ABC Analysis Works"):
    st.write('''
    We rank items by **monthly revenue** (monthly_sales * unit_cost) and compute the cumulative share.
    - **A**: Top ~70% of revenue
    - **B**: Next ~20%
    - **C**: Remaining
    ''')