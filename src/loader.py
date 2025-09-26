import pandas as pd
from .config import Settings, get_supabase

def json_to_df(obj_or_list):
    data = obj_or_list if isinstance(obj_or_list, list) else [obj_or_list]
    df = pd.DataFrame(data)
    # normalize times
    if "extracted_at" in df.columns:
        df["extracted_at"] = pd.to_datetime(df["extracted_at"], errors="coerce").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    df["updated_at"] = pd.Timestamp.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    # ensure required columns exist
    for col in ["id","vin","stock","year","make","model","trim","price","mileage","dealer","source_url","extracted_at","updated_at"]:
        if col not in df.columns:
            df[col] = None
    return df

def upsert_supabase(df: pd.DataFrame):
    sb = get_supabase()
    payload = df.to_dict(orient="records")
    res = sb.table(Settings.SUPABASE_TABLE).upsert(payload).execute()
    return res
