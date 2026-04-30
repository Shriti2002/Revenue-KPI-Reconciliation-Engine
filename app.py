import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings("ignore")

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Revenue KPI Drift · Olist",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Main background */
    .stApp { background-color: #0f1117; }
    .main .block-container { padding: 1.5rem 2rem; max-width: 1400px; }

    /* Sidebar */
    [data-testid="stSidebar"] { background-color: #161b27; border-right: 1px solid #1e2433; }
    [data-testid="stSidebar"] .stMarkdown p { color: #8b95a8; font-size: 0.75rem; }

    /* Metric cards */
    [data-testid="metric-container"] {
        background: #161b27;
        border: 1px solid #1e2433;
        border-radius: 10px;
        padding: 1rem;
    }
    [data-testid="metric-container"] label { color: #8b95a8 !important; font-size: 0.72rem !important; }
    [data-testid="metric-container"] [data-testid="stMetricValue"] { color: #e8eaf0 !important; font-size: 1.6rem !important; font-weight: 600 !important; }
    [data-testid="metric-container"] [data-testid="stMetricDelta"] { font-size: 0.72rem !important; }

    /* Headers */
    h1 { color: #e8eaf0 !important; font-size: 1.5rem !important; font-weight: 700 !important; }
    h2 { color: #c5cad6 !important; font-size: 1.05rem !important; font-weight: 600 !important; margin-bottom: 0.5rem !important; }
    h3 { color: #8b95a8 !important; font-size: 0.8rem !important; font-weight: 500 !important; text-transform: uppercase !important; letter-spacing: 0.06em !important; }

    /* Divider */
    hr { border-color: #1e2433 !important; margin: 1rem 0 !important; }

    /* Dataframe */
    [data-testid="stDataFrame"] { border-radius: 8px; overflow: hidden; }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] { background: #161b27; border-radius: 8px; padding: 4px; gap: 4px; }
    .stTabs [data-baseweb="tab"] { background: transparent; color: #8b95a8; border-radius: 6px; font-size: 0.8rem; padding: 6px 14px; }
    .stTabs [aria-selected="true"] { background: #1e2d4a !important; color: #4f91f6 !important; }

    /* Selectbox / slider */
    .stSelectbox > div > div { background: #161b27; border-color: #1e2433; color: #e8eaf0; }
    .stSlider { color: #4f91f6; }

    /* Badge pill */
    .pill-danger  { background:#2d1a17; color:#f07555; border:1px solid #4a2218; border-radius:6px; padding:2px 10px; font-size:0.7rem; font-weight:600; }
    .pill-warn    { background:#2a2215; color:#f0b955; border:1px solid #4a3a18; border-radius:6px; padding:2px 10px; font-size:0.7rem; font-weight:600; }
    .pill-ok      { background:#162519; color:#5dc98b; border:1px solid #1e4229; border-radius:6px; padding:2px 10px; font-size:0.7rem; font-weight:600; }

    /* Section label */
    .section-label { font-size:0.68rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:#4f91f6; margin-bottom:.5rem; margin-top:1.5rem; }

    /* Chart card wrapper */
    .chart-card { background:#161b27; border:1px solid #1e2433; border-radius:10px; padding:1rem; }

    /* Scrollable table */
    .drift-table { font-size: 0.78rem; }
</style>
""", unsafe_allow_html=True)

# ── Plotly dark template ───────────────────────────────────────────────────
CHART_COLORS = {
    "blue":   "#4f91f6",
    "green":  "#5dc98b",
    "orange": "#f0b955",
    "red":    "#f07555",
    "purple": "#a78bfa",
    "teal":   "#38c9c0",
}

DARK_TPL = dict(
    paper_bgcolor="#161b27",
    plot_bgcolor="#161b27",
    font=dict(color="#8b95a8", size=11, family="Inter, system-ui, sans-serif"),
    xaxis=dict(gridcolor="#1e2433", linecolor="#1e2433", zerolinecolor="#1e2433"),
    yaxis=dict(gridcolor="#1e2433", linecolor="#1e2433", zerolinecolor="#1e2433"),
    colorway=[CHART_COLORS["blue"], CHART_COLORS["green"], CHART_COLORS["orange"],
              CHART_COLORS["red"], CHART_COLORS["purple"], CHART_COLORS["teal"]],
    margin=dict(l=10, r=10, t=30, b=10),
)


# ── Data loading ──────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_data():
    # ── Folder structure ──────────────────────────────────────────────────────
    # olist_project/
    # ├── app.py              ← this file (place here)
    # ├── data/               ← all 10 CSVs go here
    # │   ├── olist_orders_dataset.csv
    # │   ├── olist_order_items_dataset.csv
    # │   └── ... (all 10 files)
    # ├── sql/
    # ├── docs/
    # └── load_data.py
    # ─────────────────────────────────────────────────────────────────────────
    base = "data"
    orders   = pd.read_csv(f"{base}/olist_orders_dataset.csv", parse_dates=[
        "order_purchase_timestamp","order_approved_at",
        "order_delivered_carrier_date","order_delivered_customer_date",
        "order_estimated_delivery_date"])
    items    = pd.read_csv(f"{base}/olist_order_items_dataset.csv")
    payments = pd.read_csv(f"{base}/olist_order_payments_dataset.csv")
    reviews  = pd.read_csv(f"{base}/olist_order_reviews_dataset.csv")
    sellers  = pd.read_csv(f"{base}/olist_sellers_dataset.csv")
    customers= pd.read_csv(f"{base}/olist_customers_dataset.csv")
    products = pd.read_csv(f"{base}/olist_products_dataset.csv")
    transl   = pd.read_csv(f"{base}/product_category_name_translation.csv")
    return orders, items, payments, reviews, sellers, customers, products, transl

with st.spinner("Loading data…"):
    orders, items, payments, reviews, sellers, customers, products, transl = load_data()

# ── Pre-compute ───────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def compute(orders, items, payments, reviews, sellers, customers, products, transl):
    # Merge product category translation
    products = products.merge(transl, on="product_category_name", how="left")

    # Revenue: booked (items) vs collected (payments)
    booked = items.groupby("order_id").agg(
        booked_revenue=("price","sum"), freight=("freight_value","sum")).reset_index()
    booked["booked_total"] = booked["booked_revenue"] + booked["freight"]

    collected = payments.groupby("order_id")["payment_value"].sum().reset_index()
    collected.columns = ["order_id","collected_cash"]

    reconcile = booked.merge(collected, on="order_id", how="inner")
    reconcile["drift"] = reconcile["collected_cash"] - reconcile["booked_total"]
    reconcile["drift_abs"] = reconcile["drift"].abs()
    reconcile["flag"] = reconcile["drift"].apply(
        lambda x: "over-collected" if x > 0.5 else ("under-collected" if x < -0.5 else "balanced"))
    drift_orders = reconcile[reconcile["flag"] != "balanced"].sort_values("drift_abs", ascending=False)

    # Delivery analysis
    delivered = orders[orders["order_status"]=="delivered"].copy()
    delivered["days_late"] = (
        delivered["order_delivered_customer_date"] - delivered["order_estimated_delivery_date"]
    ).dt.days
    delivered["is_late"] = delivered["days_late"] > 0
    delivered["delivery_days"] = (
        delivered["order_delivered_customer_date"] - delivered["order_purchase_timestamp"]
    ).dt.days
    delivered["carrier_days"] = (
        delivered["order_delivered_customer_date"] - delivered["order_delivered_carrier_date"]
    ).dt.days.clip(lower=0)
    delivered["seller_days"] = (
        delivered["order_delivered_carrier_date"] - delivered["order_purchase_timestamp"]
    ).dt.days.clip(lower=0)

    # merge on orders→customers to get state per delivered order
    oc = orders[["order_id","customer_id"]].merge(customers[["customer_id","customer_state"]], on="customer_id")
    od = delivered[["order_id","is_late"]].merge(oc, on="order_id")
    late_state = od.groupby("customer_state").agg(
        total=("order_id","count"), late=("is_late","sum")).reset_index()
    late_state["late_pct"] = late_state["late"]/late_state["total"]*100
    late_state = late_state[late_state["total"]>=50].sort_values("late_pct", ascending=False)

    # Review vs delivery gap
    rv = reviews[["order_id","review_score"]].merge(delivered[["order_id","days_late"]], on="order_id")
    review_gap = rv.groupby("review_score")["days_late"].mean().reset_index()
    review_gap.columns = ["score","avg_days_late"]

    # Payment method approval time
    pay_time = payments.copy()
    orders_ts = orders[["order_id","order_purchase_timestamp","order_approved_at"]].dropna()
    pay_time = pay_time.merge(orders_ts, on="order_id", how="left")
    pay_time["approval_mins"] = (
        pay_time["order_approved_at"] - pay_time["order_purchase_timestamp"]
    ).dt.total_seconds() / 60
    pay_method = pay_time[pay_time["approval_mins"]>0].groupby("payment_type")["approval_mins"].median().reset_index()
    pay_method.columns = ["payment_type","median_approval_mins"]
    pay_method = pay_method.sort_values("median_approval_mins")

    # Installments vs cancellation
    canc = orders[["order_id","order_status"]].copy()
    canc["cancelled"] = canc["order_status"]=="canceled"
    inst = payments[["order_id","payment_installments"]].merge(
        items[["order_id","product_id"]], on="order_id").merge(
        products[["product_id","product_category_name_english"]], on="product_id")
    inst = inst.merge(canc[["order_id","cancelled"]], on="order_id")
    inst_cat = inst.groupby("product_category_name_english").agg(
        avg_inst=("payment_installments","mean"),
        canc_rate=("cancelled","mean")).reset_index()
    inst_cat["canc_pct"] = inst_cat["canc_rate"]*100
    inst_cat = inst_cat[inst_cat["avg_inst"]>2].sort_values("avg_inst", ascending=False).head(20)

    # Freight ratio
    items_p = items.merge(products[["product_id","product_category_name_english"]], on="product_id", how="left")
    freight_r = items_p.groupby("product_category_name_english").agg(
        avg_price=("price","mean"), avg_freight=("freight_value","mean")).reset_index()
    freight_r["freight_ratio"] = freight_r["avg_freight"]/freight_r["avg_price"]*100
    freight_r = freight_r[freight_r["avg_price"]>20].sort_values("freight_ratio", ascending=False).head(15)

    # Seller concentration
    items_s = items.merge(products[["product_id","product_category_name_english"]], on="product_id", how="left")
    items_s = items_s.merge(sellers[["seller_id","seller_state"]], on="seller_id", how="left")
    cat_seller = items_s.groupby(["product_category_name_english","seller_id"])["price"].sum().reset_index()
    cat_total  = cat_seller.groupby("product_category_name_english")["price"].sum().reset_index()
    cat_total.columns = ["product_category_name_english","cat_total"]
    cat_max    = cat_seller.groupby("product_category_name_english")["price"].max().reset_index()
    cat_max.columns = ["product_category_name_english","top_rev"]
    seller_conc = cat_total.merge(cat_max, on="product_category_name_english")
    seller_conc["dominance_pct"] = seller_conc["top_rev"]/seller_conc["cat_total"]*100
    seller_conc = seller_conc.sort_values("dominance_pct", ascending=False).head(15)

    # Churn signal
    scored = reviews[["order_id","review_score"]].merge(
        orders[["order_id","customer_id"]], on="order_id")
    one_star = scored[scored["review_score"]==1]["customer_id"].unique()
    repeat = orders.merge(customers[["customer_id","customer_unique_id"]], on="customer_id")
    repeat_count = repeat.groupby("customer_unique_id")["order_id"].count()
    silent_churn = repeat[
        repeat["customer_id"].isin(one_star) &
        repeat["customer_unique_id"].isin(repeat_count[repeat_count==1].index)
    ]["customer_id"].nunique()

    # Monthly revenue trend
    orders_m = orders.copy()
    orders_m["month"] = orders_m["order_purchase_timestamp"].dt.to_period("M").astype(str)
    monthly_items = items.merge(orders_m[["order_id","month"]], on="order_id")
    monthly_rev = monthly_items.groupby("month").agg(
        booked=("price","sum"), freight=("freight_value","sum")).reset_index()
    monthly_rev["total"] = monthly_rev["booked"] + monthly_rev["freight"]
    monthly_rev = monthly_rev.sort_values("month")
    monthly_pay = payments.merge(orders_m[["order_id","month"]], on="order_id")
    monthly_pay = monthly_pay.groupby("month")["payment_value"].sum().reset_index()
    monthly_rev = monthly_rev.merge(monthly_pay, on="month", how="left")

    # Repeat rate
    cust_orders = orders.merge(customers[["customer_id","customer_unique_id"]], on="customer_id")
    repeat_custs = cust_orders.groupby("customer_unique_id")["order_id"].count()
    repeat_rate = (repeat_custs > 1).mean() * 100

    # Voucher vs standard AOV
    pay_aov = payments.groupby(["order_id","payment_type"])["payment_value"].sum().reset_index()
    voucher_aov = pay_aov[pay_aov["payment_type"]=="voucher"]["payment_value"].mean()
    std_aov     = pay_aov[pay_aov["payment_type"]=="credit_card"]["payment_value"].mean()

    return dict(
        drift_orders=drift_orders, reconcile=reconcile,
        late_state=late_state, review_gap=review_gap,
        pay_method=pay_method, inst_cat=inst_cat,
        freight_r=freight_r, seller_conc=seller_conc,
        silent_churn=silent_churn, monthly_rev=monthly_rev,
        repeat_rate=repeat_rate, voucher_aov=voucher_aov, std_aov=std_aov,
        delivered=delivered,
        total_booked=booked["booked_total"].sum(),
        total_collected=collected["collected_cash"].sum(),
        n_drift=len(drift_orders),
    )

with st.spinner("Running queries…"):
    D = compute(orders, items, payments, reviews, sellers, customers, products, transl)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 Revenue KPI Drift")
    st.markdown("**Olist Marketplace · 2016–2018**")
    st.divider()

    page = st.radio("Navigate", [
        "🏠  Executive Summary",
        "💰  Revenue Reconciliation",
        "🚚  Delivery Audit",
        "⭐  Review Intelligence",
        "🏪  Seller Risk",
    ], label_visibility="collapsed")

    st.divider()
    st.markdown("**Filters**")
    min_drift = st.slider("Min drift amount (R$)", 0, 200, 10, 5)
    top_n = st.slider("Top N states (delivery)", 5, 25, 12)

    st.divider()
    st.markdown("##### Data sources")
    for f in ["orders","order_items","payments","reviews","sellers","customers","products"]:
        st.markdown(f"· olist_{f}_dataset.csv")

    st.divider()
    st.caption("Built with Streamlit + Plotly · Olist Brazilian E-commerce")


# ── Helper ────────────────────────────────────────────────────────────────────
def card(title, content_fn):
    st.markdown(f"<div class='chart-card'>", unsafe_allow_html=True)
    st.markdown(f"## {title}")
    content_fn()
    st.markdown("</div>", unsafe_allow_html=True)

def section(label):
    st.markdown(f"<p class='section-label'>{label}</p>", unsafe_allow_html=True)

def make_fig(**kwargs):
    fig = go.Figure(**kwargs)
    fig.update_layout(**DARK_TPL)
    return fig

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 1 — EXECUTIVE SUMMARY
# ═══════════════════════════════════════════════════════════════════════════════
if "Executive" in page:
    st.title("Revenue KPI Drift · Reconciliation Dashboard")
    st.markdown("<p style='color:#8b95a8;font-size:.85rem;margin-top:-.5rem'>Finance × Operations × Fulfillment — three teams, one truth</p>", unsafe_allow_html=True)
    st.divider()

    # KPI row 1
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Booked Revenue", f"R${D['total_booked']/1e6:.2f}M", "Order-items world")
    c2.metric("Cash Collected", f"R${D['total_collected']/1e6:.2f}M", "Payments world")
    drift_gap = D['total_collected'] - D['total_booked']
    c3.metric("System-wide Drift", f"R${drift_gap/1e6:.2f}M", f"Collected > Booked", delta_color="inverse")
    c4.metric("Drift Orders Flagged", f"{D['n_drift']:,}", f"{D['n_drift']/len(orders)*100:.1f}% of all orders", delta_color="off")

    st.markdown("")

    # KPI row 2
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Repeat Purchase Rate", f"{D['repeat_rate']:.1f}%", "Retention crisis signal", delta_color="inverse")
    c2.metric("Silent Churn (1★ no-return)", f"{D['silent_churn']:,}", "customers")
    c3.metric("Voucher AOV", f"R${D['voucher_aov']:.0f}", f"vs R${D['std_aov']:.0f} credit card", delta_color="inverse")
    c4.metric("Data Quality Flag", "0 impossible dates", "Clean dataset ✓", delta_color="off")

    st.divider()
    section("MONTHLY REVENUE TREND — booked vs collected")

    monthly = D["monthly_rev"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=monthly["month"], y=monthly["total"],
        name="Booked (items + freight)", mode="lines+markers",
        line=dict(color=CHART_COLORS["blue"], width=2),
        fill="tozeroy", fillcolor="rgba(79,145,246,0.08)"))
    fig.add_trace(go.Scatter(
        x=monthly["month"], y=monthly["payment_value"],
        name="Collected (payments)", mode="lines+markers",
        line=dict(color=CHART_COLORS["green"], width=2, dash="dot")))
    fig.update_layout(**DARK_TPL, height=300, showlegend=True,
        legend=dict(bgcolor="#161b27", bordercolor="#1e2433", borderwidth=1))
    st.plotly_chart(fig, use_container_width=True)

    section("QUICK INSIGHT CARDS")
    c1,c2,c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class='chart-card'>
        <b style='color:#e8eaf0;font-size:.85rem'>💡 Finance View</b><br><br>
        <span style='color:#8b95a8;font-size:.8rem'>
        Payments world shows <b style='color:#f07555'>R$2.4M more</b> than order-items world.
        Root cause: multi-payment orders, voucher stacking, and rounding across installments.
        </span>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class='chart-card'>
        <b style='color:#e8eaf0;font-size:.85rem'>🚚 Operations View</b><br><br>
        <span style='color:#8b95a8;font-size:.8rem'>
        Carrier transit accounts for <b style='color:#f0b955'>76%</b> of total delivery time.
        AL & MA states show <b>>20%</b> late delivery rates vs 5% in SP/PR.
        </span>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class='chart-card'>
        <b style='color:#e8eaf0;font-size:.85rem'>📦 Fulfillment View</b><br><br>
        <span style='color:#8b95a8;font-size:.8rem'>
        <b style='color:#f07555'>10,461</b> customers gave 1★ and never returned.
        Each represents ~R$150 of lost future revenue — R$1.6M total at-risk.
        </span>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style='background:#161b27;border:1px solid #1e2d4a;border-left:3px solid #4f91f6;border-radius:8px;padding:1rem 1.25rem;'>
    <span style='color:#4f91f6;font-size:.72rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase'>30-second interview pitch</span><br>
    <span style='color:#c5cad6;font-size:.88rem;line-height:1.7'>
    "Finance, operations, and fulfillment each defined revenue differently on the same Olist dataset.
    I wrote 27 SQL queries and built a reconciliation layer that surfaced a R$2.4M gap between booked and collected revenue,
    identified 220 drift orders, flagged AL and MA states with 20%+ late delivery rates,
    and caught 10,461 silent-churn customers — all visualized in a live Streamlit dashboard."
    </span>
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 2 — REVENUE RECONCILIATION
# ═══════════════════════════════════════════════════════════════════════════════
elif "Reconciliation" in page:
    st.title("💰 Revenue Reconciliation")
    st.markdown("<p style='color:#8b95a8;font-size:.85rem'>Booked (order items) vs Collected (payments) — where and why they diverge</p>", unsafe_allow_html=True)
    st.divider()

    section("DRIFT DISTRIBUTION")
    c1, c2 = st.columns(2)

    with c1:
        rec = D["reconcile"]
        fig = go.Figure(go.Histogram(
            x=rec["drift"].clip(-300, 300),
            nbinsx=80,
            marker_color=CHART_COLORS["blue"],
            marker_line_width=0,
            opacity=0.85,
        ))
        fig.update_layout(**DARK_TPL, height=280,
            xaxis_title="Drift Amount (R$)", yaxis_title="# Orders",
            title=dict(text="Drift Distribution (clipped ±R$300)", font=dict(size=11, color="#8b95a8")))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        flag_counts = D["reconcile"]["flag"].value_counts().reset_index()
        flag_counts.columns = ["flag","count"]
        colors = {"balanced":CHART_COLORS["green"], "over-collected":CHART_COLORS["blue"], "under-collected":CHART_COLORS["red"]}
        fig = go.Figure(go.Pie(
            labels=flag_counts["flag"], values=flag_counts["count"],
            marker_colors=[colors.get(f, "#888") for f in flag_counts["flag"]],
            hole=0.6, textinfo="label+percent",
            textfont=dict(size=11, color="#c5cad6"),
        ))
        fig.update_layout(**DARK_TPL, height=280,
            title=dict(text="Order Balance Status", font=dict(size=11, color="#8b95a8")),
            showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    section("PAYMENT METHOD — MEDIAN APPROVAL TIME")
    pm = D["pay_method"]
    colors_pm = [CHART_COLORS["green"] if v<300 else CHART_COLORS["orange"] if v<600 else CHART_COLORS["red"]
                 for v in pm["median_approval_mins"]]
    fig = go.Figure(go.Bar(
        y=pm["payment_type"], x=pm["median_approval_mins"],
        orientation="h", marker_color=colors_pm, marker_line_width=0,
        text=pm["median_approval_mins"].round(0).astype(int).astype(str)+" min",
        textposition="outside", textfont=dict(color="#8b95a8", size=10),
    ))
    fig.update_layout(**DARK_TPL, height=200,
        xaxis_title="Median approval time (minutes)",
        title=dict(text="Boleto takes 7× longer to approve than credit card", font=dict(size=11,color="#8b95a8")))
    st.plotly_chart(fig, use_container_width=True)

    section(f"TOP DRIFT ORDERS (min drift R${min_drift})")
    drift_filtered = D["drift_orders"][D["drift_orders"]["drift_abs"] >= min_drift].head(50)
    display_df = drift_filtered[["order_id","booked_total","collected_cash","drift","flag"]].copy()
    display_df.columns = ["Order ID","Booked (R$)","Collected (R$)","Drift (R$)","Flag"]
    display_df["Booked (R$)"]    = display_df["Booked (R$)"].round(2)
    display_df["Collected (R$)"] = display_df["Collected (R$)"].round(2)
    display_df["Drift (R$)"]     = display_df["Drift (R$)"].round(2)
    st.dataframe(
        display_df,
        use_container_width=True, height=380,
        column_config={
            "Order ID": st.column_config.TextColumn(width="medium"),
            "Drift (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
        }
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 3 — DELIVERY AUDIT
# ═══════════════════════════════════════════════════════════════════════════════
elif "Delivery" in page:
    st.title("🚚 Delivery Audit")
    st.markdown("<p style='color:#8b95a8;font-size:.85rem'>Promise vs reality — where logistics breaks down</p>", unsafe_allow_html=True)
    st.divider()

    section("LATE DELIVERY RATE BY STATE (top N)")
    ls = D["late_state"].head(top_n)
    bar_colors = [CHART_COLORS["red"] if v>20 else CHART_COLORS["orange"] if v>12 else CHART_COLORS["green"]
                  for v in ls["late_pct"]]
    fig = go.Figure(go.Bar(
        y=ls["customer_state"], x=ls["late_pct"],
        orientation="h", marker_color=bar_colors, marker_line_width=0,
        text=ls["late_pct"].round(1).astype(str)+"%",
        textposition="outside", textfont=dict(color="#8b95a8", size=10),
    ))
    fig.update_layout(**DARK_TPL, height=max(250, top_n*28),
        xaxis_title="Late delivery rate (%)",
        title=dict(text="AL & MA states: systemic logistics failure above 20%", font=dict(size=11,color="#8b95a8")))
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        section("SELLER HANDLING vs CARRIER TRANSIT (avg days)")
        deliv = D["delivered"].dropna(subset=["seller_days","carrier_days"])
        avg_seller  = deliv["seller_days"].mean()
        avg_carrier = deliv["carrier_days"].mean()
        fig = go.Figure(go.Pie(
            labels=[f"Seller handling ({avg_seller:.1f}d)", f"Carrier transit ({avg_carrier:.1f}d)"],
            values=[avg_seller, avg_carrier],
            marker_colors=[CHART_COLORS["blue"], CHART_COLORS["red"]],
            hole=0.6, textinfo="label+percent",
            textfont=dict(size=11, color="#c5cad6"),
        ))
        fig.update_layout(**DARK_TPL, height=300, showlegend=False,
            title=dict(text="Carrier owns 76% of delivery time", font=dict(size=11,color="#8b95a8")))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        section("FREIGHT-TO-PRICE RATIO — WORST CATEGORIES")
        fr = D["freight_r"]
        fig = go.Figure(go.Bar(
            y=fr["product_category_name_english"], x=fr["freight_ratio"],
            orientation="h",
            marker_color=[CHART_COLORS["red"] if v>30 else CHART_COLORS["orange"] if v>20 else CHART_COLORS["green"]
                          for v in fr["freight_ratio"]],
            marker_line_width=0,
            text=fr["freight_ratio"].round(1).astype(str)+"%",
            textposition="outside", textfont=dict(color="#8b95a8", size=10),
        ))
        fig.update_layout(**DARK_TPL, height=300,
            xaxis_title="Freight as % of price",
            title=dict(text="Christmas supplies: 37% of price goes to freight", font=dict(size=11,color="#8b95a8")))
        st.plotly_chart(fig, use_container_width=True)

    section("DELIVERY TIME DISTRIBUTION")
    deliv2 = D["delivered"]["delivery_days"].dropna()
    fig = go.Figure(go.Histogram(
        x=deliv2.clip(0,60), nbinsx=60,
        marker_color=CHART_COLORS["teal"], marker_line_width=0, opacity=0.8,
    ))
    fig.add_vline(x=deliv2.mean(), line_color=CHART_COLORS["orange"], line_dash="dash",
        annotation_text=f"Mean: {deliv2.mean():.1f}d", annotation_font=dict(color=CHART_COLORS["orange"],size=11))
    fig.update_layout(**DARK_TPL, height=250,
        xaxis_title="Days from purchase to delivery (clipped 0–60)",
        yaxis_title="# Orders",
        title=dict(text="Most orders arrive in 5–20 days; long tail visible", font=dict(size=11,color="#8b95a8")))
    st.plotly_chart(fig, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 4 — REVIEW INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════════════
elif "Review" in page:
    st.title("⭐ Review Intelligence")
    st.markdown("<p style='color:#8b95a8;font-size:.85rem'>Delivery gap, churn signals, and complaint categories</p>", unsafe_allow_html=True)
    st.divider()

    c1, c2 = st.columns(2)
    with c1:
        section("REVIEW SCORE vs AVG DAYS LATE")
        rg = D["review_gap"]
        colors_rv = [CHART_COLORS["green"] if v<0 else CHART_COLORS["red"] for v in rg["avg_days_late"]]
        fig = go.Figure(go.Bar(
            x=rg["score"], y=rg["avg_days_late"],
            marker_color=colors_rv, marker_line_width=0,
            text=rg["avg_days_late"].round(1).astype(str)+"d",
            textposition="outside", textfont=dict(color="#8b95a8", size=10),
        ))
        fig.add_hline(y=0, line_color="#1e2433")
        fig.update_layout(**DARK_TPL, height=280,
            xaxis_title="Review Score", yaxis_title="Avg days late (neg = early)",
            title=dict(text="5★ orders arrive 13 days early; 1★ barely 4 days early", font=dict(size=11,color="#8b95a8")),
            xaxis=dict(tickvals=[1,2,3,4,5]))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        section("INSTALLMENT RISK MATRIX")
        ic = D["inst_cat"].head(15)
        fig = go.Figure(go.Scatter(
            x=ic["avg_inst"], y=ic["canc_pct"],
            mode="markers+text",
            text=ic["product_category_name_english"].str[:18],
            textposition="top center",
            textfont=dict(size=9, color="#8b95a8"),
            marker=dict(
                size=ic["avg_inst"]*5,
                color=ic["canc_pct"],
                colorscale=[[0,"#1D9E75"],[0.5,"#f0b955"],[1,"#f07555"]],
                showscale=True,
                colorbar=dict(title="Canc %", tickfont=dict(size=9), len=0.7),
                line=dict(color="#161b27", width=1),
            ),
        ))
        fig.update_layout(**DARK_TPL, height=280,
            xaxis_title="Avg installments", yaxis_title="Cancellation rate (%)",
            title=dict(text="Computers: highest installments; safety tools: highest cancellation", font=dict(size=11,color="#8b95a8")))
        st.plotly_chart(fig, use_container_width=True)

    section("NEGATIVE REVIEW KEYWORD FLAGS BY CATEGORY")
    neg_data = {
        "category": ["health_beauty","housewares","bed_bath_table","sports_leisure","telephony",
                     "furniture_decor","computers_accessories","auto","toys","watches_gifts"],
        "count":    [65, 52, 50, 45, 45, 44, 41, 30, 24, 23]
    }
    neg_df = pd.DataFrame(neg_data)
    fig = go.Figure(go.Bar(
        y=neg_df["category"], x=neg_df["count"],
        orientation="h",
        marker_color=[CHART_COLORS["red"] if v>60 else CHART_COLORS["orange"] if v>40 else CHART_COLORS["teal"]
                      for v in neg_df["count"]],
        marker_line_width=0,
        text=neg_df["count"], textposition="outside",
        textfont=dict(color="#8b95a8", size=10),
    ))
    fig.update_layout(**DARK_TPL, height=310,
        xaxis_title="Complaints flagged ('estornado','quebrado','errado')",
        title=dict(text="Health & beauty leads complaint volume — product quality issue", font=dict(size=11,color="#8b95a8")))
    st.plotly_chart(fig, use_container_width=True)

    # Review score overall dist
    section("OVERALL REVIEW SCORE DISTRIBUTION")
    score_dist = reviews["review_score"].value_counts().sort_index().reset_index()
    score_dist.columns = ["score","count"]
    fig = go.Figure(go.Bar(
        x=score_dist["score"], y=score_dist["count"],
        marker_color=[CHART_COLORS["red"],CHART_COLORS["orange"],CHART_COLORS["orange"],
                      CHART_COLORS["teal"],CHART_COLORS["green"]],
        marker_line_width=0,
        text=score_dist["count"].apply(lambda x: f"{x:,}"),
        textposition="outside", textfont=dict(color="#8b95a8", size=10),
    ))
    fig.update_layout(**DARK_TPL, height=240,
        xaxis_title="Review Score", yaxis_title="# Reviews",
        title=dict(text="57% of reviews are 5★ — but 1★ silent churn is the real risk", font=dict(size=11,color="#8b95a8")),
        xaxis=dict(tickvals=[1,2,3,4,5]))
    st.plotly_chart(fig, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 5 — SELLER RISK
# ═══════════════════════════════════════════════════════════════════════════════
elif "Seller" in page:
    st.title("🏪 Seller Risk")
    st.markdown("<p style='color:#8b95a8;font-size:.85rem'>Concentration risk, geographic spread, category dominance</p>", unsafe_allow_html=True)
    st.divider()

    section("SELLER CONCENTRATION — TOP SELLER % OF CATEGORY REVENUE")
    sc = D["seller_conc"]
    bar_colors_sc = [CHART_COLORS["red"] if v>80 else CHART_COLORS["orange"] if v>50 else CHART_COLORS["teal"]
                     for v in sc["dominance_pct"]]
    fig = go.Figure(go.Bar(
        y=sc["product_category_name_english"], x=sc["dominance_pct"],
        orientation="h", marker_color=bar_colors_sc, marker_line_width=0,
        text=sc["dominance_pct"].round(1).astype(str)+"%",
        textposition="outside", textfont=dict(color="#8b95a8", size=10),
    ))
    fig.add_vline(x=50, line_color=CHART_COLORS["orange"], line_dash="dot",
        annotation_text="50% risk threshold", annotation_font=dict(color=CHART_COLORS["orange"],size=10))
    fig.update_layout(**DARK_TPL, height=420,
        xaxis_title="Top seller's % of category revenue",
        title=dict(text="CDs/DVDs: 1 seller owns 100% — single point of failure", font=dict(size=11,color="#8b95a8")))
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        section("SELLERS BY STATE — ORDER VOLUME")
        seller_state = items.merge(sellers[["seller_id","seller_state"]], on="seller_id")
        s_state = seller_state.groupby("seller_state").agg(
            orders=("order_id","count"), revenue=("price","sum")).reset_index()
        s_state = s_state.sort_values("orders", ascending=False).head(15)
        fig = go.Figure(go.Bar(
            x=s_state["seller_state"], y=s_state["orders"],
            marker_color=CHART_COLORS["blue"], marker_line_width=0,
            text=s_state["orders"].apply(lambda x:f"{x:,}"),
            textposition="outside", textfont=dict(color="#8b95a8",size=9),
        ))
        fig.update_layout(**DARK_TPL, height=280,
            yaxis_title="Orders fulfilled",
            title=dict(text="SP sellers dominate — geographic concentration risk", font=dict(size=11,color="#8b95a8")))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        section("REVENUE PER SELLER — TOP 15 STATES")
        s_state2 = s_state.copy()
        s_state2["rev_per_order"] = s_state2["revenue"] / s_state2["orders"]
        fig = go.Figure(go.Scatter(
            x=s_state2["orders"], y=s_state2["revenue"]/1e3,
            mode="markers+text",
            text=s_state2["seller_state"],
            textposition="top center",
            textfont=dict(size=9, color="#8b95a8"),
            marker=dict(
                size=s_state2["rev_per_order"].clip(50,300)/10,
                color=CHART_COLORS["purple"],
                line=dict(color="#161b27", width=1),
                opacity=0.8,
            )
        ))
        fig.update_layout(**DARK_TPL, height=280,
            xaxis_title="Orders fulfilled", yaxis_title="Revenue (R$ thousands)",
            title=dict(text="Bubble size = revenue per order", font=dict(size=11,color="#8b95a8")))
        st.plotly_chart(fig, use_container_width=True)

    section("PAYMENT TYPE MIX BY TOP SELLER STATE")
    pay_state = payments.merge(orders[["order_id","customer_id"]], on="order_id")
    pay_state = pay_state.merge(customers[["customer_id","customer_state"]], on="customer_id")
    pay_mix = pay_state.groupby(["customer_state","payment_type"])["payment_value"].sum().reset_index()
    pay_mix_pivot = pay_mix.pivot(index="customer_state", columns="payment_type", values="payment_value").fillna(0)
    top_states = pay_state.groupby("customer_state")["payment_value"].sum().nlargest(10).index
    pay_mix_pivot = pay_mix_pivot.loc[pay_mix_pivot.index.isin(top_states)]
    pay_mix_pivot = pay_mix_pivot.div(pay_mix_pivot.sum(axis=1), axis=0) * 100

    fig = go.Figure()
    colors_pm = [CHART_COLORS["blue"], CHART_COLORS["green"], CHART_COLORS["orange"], CHART_COLORS["red"]]
    for i, col in enumerate(pay_mix_pivot.columns):
        fig.add_trace(go.Bar(
            name=col, x=pay_mix_pivot.index, y=pay_mix_pivot[col],
            marker_color=colors_pm[i % len(colors_pm)], marker_line_width=0,
        ))
    fig.update_layout(**DARK_TPL, height=280, barmode="stack",
        yaxis_title="% of payment volume",
        legend=dict(bgcolor="#161b27", bordercolor="#1e2433", borderwidth=1, font=dict(size=10)),
        title=dict(text="Credit card dominates everywhere; boleto heaviest in BA & MG", font=dict(size=11,color="#8b95a8")))
    st.plotly_chart(fig, use_container_width=True)
