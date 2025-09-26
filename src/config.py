import os
from dotenv import load_dotenv
from openai import OpenAI
from supabase import create_client, Client

load_dotenv()

class Settings:
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL") or os.getenv("OPENAI_ENDPOINT", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_KEY", "")
    OPENAI_DEPLOYMENT = os.getenv("OPENAI_DEPLOYMENT_NAME", "gpt-4o")

    SUPABASE_URL = os.environ["SUPABASE_URL"]
    SUPABASE_KEY = os.environ["SUPABASE_ANON_KEY"]
    SUPABASE_TABLE = os.getenv("SUPABASE_TABLE", "depop_shop")

    SOURCE_URL = os.getenv("SOURCE_URL")
    DATA_DIR = os.getenv("DATA_DIR", "data")

def get_openai() -> OpenAI:
    if not Settings.OPENAI_BASE_URL or not Settings.OPENAI_API_KEY:
        raise RuntimeError("Missing OpenAI config (OPENAI_BASE_URL or OPENAI_API_KEY).")
    return OpenAI(base_url=Settings.OPENAI_BASE_URL, api_key=Settings.OPENAI_API_KEY)

def get_supabase() -> Client:
    return create_client(Settings.SUPABASE_URL, Settings.SUPABASE_KEY)
