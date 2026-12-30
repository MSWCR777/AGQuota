import json
from datetime import datetime


def parse(raw, detailed=False):
    data = json.loads(raw[raw.index("{"):])
    groups = []
    for group in data["command"]["data"]["groups"]:
        name = group.get("name") or "Models"
        if "gemini" in name.lower():
            name = "Gemini"
        elif any(k in name.lower() for k in ("claude", "gpt")):
            name = "Claude & GPT"
        limits = {}
        for bucket in group.get("buckets") or []:
            key = " ".join(str(bucket.get(k)) for k in ("window", "id", "name")).lower()
            if any(k in key for k in ("five", "5h", "hour")):
                period = "5h"
            elif "week" in key or "7d" in key:
                period = "7d"
            else:
                continue
            value = bucket.get("remaining_fraction")
            if value is None:
                continue
            reset = "—"
            if bucket.get("reset_time"):
                dt = datetime.fromisoformat(bucket["reset_time"].replace("Z", "+00:00"))
                if dt.year > 1970:
                    reset = dt.timestamp() if detailed else dt.astimezone().strftime("%m/%d %H:%M")
            limits[period] = (f"{max(0, min(1, value)):.0%}", reset)
        if limits:
            models = (group.get("description") or "").split(":")[-1].strip()
            groups.append((name, limits, models) if detailed else (name, limits))
    if not groups:
        raise ValueError("No quota windows")
    return groups
