import os, json, hashlib, datetime as dt
from .config import Settings, get_openai

def _md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def _now_utc_iso():
    return dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def structure_blob(blob: str, source_url: str = None):
    """
    Returns a LIST of vehicle dicts (one per vehicle).
    Fields per vehicle:
      id, vin, stock, year, make, model, trim, price, mileage, dealer, source_url, extracted_at
    """
    source_url = source_url or Settings.SOURCE_URL
    client = get_openai()

    user_prompt = f"""
You are a strict JSON formatter for a car dealer NEW INVENTORY page.
Extract a LIST (array) of vehicles. Return ONLY valid JSON (no code fences, no text).

For each vehicle extract:
- id            string  -> choose VIN if present; otherwise STOCK; otherwise md5(concat(year,make,model,trim,price))
- vin           string  -> "" if missing
- stock         string  -> "" if missing
- year          integer -> 0 if missing
- make          string  -> "Ford" or other brand found
- model         string  -> e.g., "F-150", "Bronco Sport"
- trim          string  -> e.g., "XLT", "Lariat"; "" if missing
- price         integer -> e.g., 45995 (no $ or commas); 0 if missing
- mileage       integer -> new vehicles often 0; parse if present; else 0
- dealer        string  -> "Stotts Ford"
- source_url    string  -> original URL
- extracted_at  string  -> UTC ISO8601 `YYYY-MM-DDTHH:MM:SSZ`

Rules:
- Output must be a VALID JSON ARRAY (UTF-8), no trailing commas, no commentary.
- Parse messy text (e.g., "$45,995" -> 45995; "12 mi." -> 12).
- If a field is missing, use the specified default.
- Deduplicate vehicles if the page repeats cards.

BLOB START
{blob[:12000]}
BLOB END
"""

    messages = [
        {"role": "system", "content": "Return a valid JSON array of vehicle objects. Output ONLY JSON."},
        {"role": "user", "content": user_prompt}
    ]

    resp = client.chat.completions.create(
        model=Settings.OPENAI_DEPLOYMENT,
        messages=messages,
        temperature=0
    )
    text = resp.choices[0].message.content.strip()

    # Parse JSON (recover if the model adds whitespace)
    try:
        arr = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("["), text.rfind("]")
        if start != -1 and end != -1:
            arr = json.loads(text[start:end+1])
        else:
            raise

    # Normalize per-vehicle fields
    now = _now_utc_iso()
    for v in arr:
        v.setdefault("dealer", "Stotts Ford")
        v.setdefault("source_url", source_url)
        v.setdefault("extracted_at", now)
        v.setdefault("vin", "")
        v.setdefault("stock", "")
        v.setdefault("year", 0)
        v.setdefault("make", "Ford")
        v.setdefault("model", "")
        v.setdefault("trim", "")
        v.setdefault("price", 0)
        v.setdefault("mileage", 0)

        # build id
        vid = v.get("vin", "") or v.get("stock", "")
        if not vid:
            base = f"{v.get('year',0)}|{v.get('make','')}|{v.get('model','')}|{v.get('trim','')}|{v.get('price',0)}"
            vid = _md5(base)
        v["id"] = vid

    # Save to disk
    os.makedirs(Settings.DATA_DIR, exist_ok=True)
    with open(os.path.join(Settings.DATA_DIR, "structured.json"), "w", encoding="utf-8") as f:
        json.dump(arr, f, ensure_ascii=False, indent=2)

    return arr
