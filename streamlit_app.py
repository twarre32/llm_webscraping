import os, pandas as pd, altair as alt, streamlit as st
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()
SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_ANON_KEY"]
TABLE = os.getenv("SUPABASE_TABLE", "stotts_inventory")

@st.cache_data(ttl=60)
def fetch():
    sb = create_client(SUPABASE_URL, SUPABASE_KEY)
    data = sb.table(TABLE).select("*").order("extracted_at", desc=False).execute().data
    df = pd.DataFrame(data)
    if not df.empty:
        df["extracted_at"] = pd.to_datetime(df["extracted_at"], errors="coerce")
        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        df["mileage"] = pd.to_numeric(df["mileage"], errors="coerce")
    return df

st.title("Stotts Ford — New Inventory")

df = fetch()
if df.empty:
    st.info("No data yet — run `python run_pipeline.py` first.")
    st.stop()

with st.sidebar:
    st.subheader("Filters")
    models = ["(all)"] + sorted([m for m in df["model"].dropna().unique() if m])
    model_sel = st.selectbox("Model", models)
    min_year, max_year = int(df["year"].min() or 0), int(df["year"].max() or 0)
    year_range = st.slider("Year", min_year, max_year, (min_year, max_year))
    max_price = int((df["price"].dropna().max() or 0))
    price_cap = st.slider("Max Price", 0, max(100000, max_price), max_price)

fdf = df.copy()
if model_sel != "(all)":
    fdf = fdf[fdf["model"] == model_sel]
fdf = fdf[(fdf["year"].between(year_range[0], year_range[1])) & ((fdf["price"].fillna(0) <= price_cap))]

st.subheader("Inventory Table")
st.dataframe(fdf.sort_values(["model","trim","price","year"], ascending=[True, True, True, False]), use_container_width=True)

st.subheader("Price Distribution")
if not fdf["price"].dropna().empty:
    hist = alt.Chart(fdf.dropna(subset=["price"])).mark_bar().encode(
        x=alt.X("price:Q", bin=alt.Bin(maxbins=30)),
        y="count()",
        tooltip=["count()"]
    )
    st.altair_chart(hist, use_container_width=True)

st.subheader("Average Price by Model")
if "model" in fdf.columns and "price" in fdf.columns:
    grp = fdf.dropna(subset=["model","price"]).groupby("model", as_index=False)["price"].mean()
    bar = alt.Chart(grp).mark_bar().encode(
        x=alt.X("model:N", sort="-y"),
        y="price:Q",
        tooltip=["model","price"]
    )
    st.altair_chart(bar, use_container_width=True)
