from src.collector import collect_blob
from src.structurer import structure_blob
from src.loader import json_to_df, upsert_supabase

def main():
    print("1) Collecting raw blob...")
    blob = collect_blob()

    print("2) Structuring with LLM (vehicles)...")
    vehicles = structure_blob(blob)

    print(f"3) Loading {len(vehicles)} vehicles -> Supabase upsert...")
    df = json_to_df(vehicles)
    res = upsert_supabase(df)
    print("Done. Rows:", len(res.data) if hasattr(res, "data") else "ok")

if __name__ == "__main__":
    main()
