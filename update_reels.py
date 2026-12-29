import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CHANNELS = [
    # كوميديا يمنية
    {"handle": "@مصطفىالمومري2026", "category": "كوميديا"},
    {"handle": "@mustfa-h1l2k", "category": "كوميديا"},
    # كوميديا ونقد ساخر عربي
    {"handle": "@Temsa7LY", "category": "كوميديا"},
    {"handle": "@ahmadmmassad", "category": "كوميديا"},
    {"search_query": "موصللي", "category": "كوميديا"},
    {"search_query": "كوكي وبابا", "category": "كوميديا"},
    # أبرز الصناع العرب
    {"search_query": "Yosef Joo", "category": "ترفيه"},
    {"search_query": "أم سيف Om Sayf", "category": "ترفيه"},
    {"search_query": "غيث مروان", "category": "ترفيه"},
    {"search_query": "أبو فلة AboFlah", "category": "ترفيه"},
    {"search_query": "عبد الرحمن الدسوقي", "category": "ترفيه"},
    {"handle": "@JoeHattab", "category": "سفر"},
    {"handle": "@alhashim", "category": "غموض"},
    # كوميديا أجنبية
    {"handle": "@smosh", "category": "كوميديا"},
    {"handle": "@RyanGeorge", "category": "كوميديا"},
    {"search_query": "Key and Peele", "category": "كوميديا"},
    {"handle": "@ERB", "category": "كوميديا"},
    # محتوى ابتكاري ومبدع
    {"handle": "@ZachKing", "category": "إبداع"},
    {"handle": "@MichaelReeves", "category": "إبداع"},
    {"handle": "@StuffMadeHere", "category": "إبداع"},
    {"handle": "@Ididathing", "category": "إبداع"},
    # الترفيه والتحديات
    {"handle": "@MrBeast", "category": "ترفيه"},
    {"handle": "@StokesTwins", "category": "ترفيه"},
    {"handle": "@AlejoIgoa", "category": "ترفيه"},
    {"handle": "@AlanChikinChow", "category": "ترفيه"},
    {"handle": "@DudePerfect", "category": "ترفيه"},
    # الألعاب
    {"handle": "@PewDiePie", "category": "ألعاب"},
    {"handle": "@markiplier", "category": "ألعاب"},
    {"handle": "@jacksepticeye", "category": "ألعاب"},
    {"handle": "@DanTDM", "category": "ألعاب"},
    {"handle": "@Dream", "category": "ألعاب"},
    # التعليم
    {"handle": "@TEDEd", "category": "تعليم"},
    {"handle": "@khanacademy", "category": "تعليم"},
    {"handle": "@crashcourse", "category": "تعليم"},
    {"handle": "@ElzeroWebSchool", "category": "تعليم"},
    {"search_query": "Codezilla", "category": "تعليم"},
    # العلوم
    {"handle": "@MarkRober", "category": "علوم"},
    {"handle": "@veritasium", "category": "علوم"},
    {"handle": "@kurzgesagt", "category": "علوم"},
    {"handle": "@Vsauce", "category": "علوم"},
    {"search_query": "الدحيح", "category": "علوم"},
    # التكنولوجيا
    {"handle": "@mkbhd", "category": "تقنية"},
    {"handle": "@LinusTechTips", "category": "تقنية"},
    {"handle": "@Mrwhosetheboss", "category": "تقنية"},
    {"handle": "@unboxtherapy", "category": "تقنية"},
    # الأنمي
    {"handle": "@Crunchyroll", "category": "أنمي"},
    {"handle": "@MuseAsia", "category": "أنمي"},
    {"handle": "@AniOneAsia", "category": "أنمي"},
    {"handle": "@Gigguk", "category": "أنمي"},
    {"handle": "@TheAnimeMan", "category": "أنمي"},
    # الرسوم المتحركة
    {"handle": "@alanbecker", "category": "رسوم متحركة"},
    {"search_query": "DaFuqBoom", "category": "رسوم متحركة"},
    # الأطفال
    {"handle": "@CoComelon", "category": "عائلة"},
    {"handle": "@VladandNiki", "category": "عائلة"},
    {"handle": "@KidsDianaShow", "category": "عائلة"},
    {"handle": "@LikeNastyaofficial", "category": "عائلة"},
    # الموسيقى
    {"handle": "@tseries", "category": "موسيقى"},
    # الرياضة
    {"handle": "@WWE", "category": "رياضة"},
    # الطبخ
    {"handle": "@JoshuaWeissman", "category": "طبخ"},
    {"handle": "@babishculinaryuniverse", "category": "طبخ"},
    {"search_query": "فتافيت", "category": "طبخ"},
    # السفر والوثائقيات
    {"handle": "@MarkWiens", "category": "سفر"},
    {"handle": "@drewbinsky", "category": "سفر"},
    {"handle": "@NatGeo", "category": "وثائقيات"},
    {"handle": "@bbcearth", "category": "وثائقيات"},
]

REELS_FILE = "reels.json"
CACHE_FILE = "channels_cache.json"
SYNC_EXISTING_META = True
TOP_PIN_NEW = True  # ضع الجديد دائماً في الأعلى دون أي خلط

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}


def load_json_list(path):
  if not os.path.exists(path):
    return []
  with open(path, "r", encoding="utf-8") as f:
    try:
      data = json.load(f)
      return data if isinstance(data, list) else []
    except json.JSONDecodeError:
      return []


def load_cache():
  if not os.path.exists(CACHE_FILE):
    return {}
  with open(CACHE_FILE, "r", encoding="utf-8") as f:
    try:
      data = json.load(f)
      return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
      return {}


def save_cache(cache):
  with open(CACHE_FILE, "w", encoding="utf-8") as f:
    json.dump(cache, f, ensure_ascii=False, indent=2)
    f.write("\n")


def fetch_url_text(url, timeout=20):
  req = urllib.request.Request(
      url,
      headers={
          "User-Agent": "Mozilla/5.0",
          "Accept-Language": "en-US,en;q=0.9",
      },
  )
  with urllib.request.urlopen(req, timeout=timeout) as resp:
    return resp.read().decode("utf-8", errors="ignore")


def extract_channel_id_from_html(html):
  patterns = [
      r'"channelId":"(UC[\w-]+)"',
      r'"externalId":"(UC[\w-]+)"',
      r"https://www\.youtube\.com/channel/(UC[\w-]+)",
  ]
  for pat in patterns:
    m = re.search(pat, html)
    if m:
      return m.group(1)
  return None


def resolve_channel_id(ch, cache):
  if ch.get("handle"):
    handle = ch["handle"]
    cache_key = f"handle:{handle}"
    if cache_key in cache and str(cache[cache_key]).startswith("UC"):
      return cache[cache_key]
    if handle in cache and str(cache[handle]).startswith("UC"):
      return cache[handle]

    encoded = urllib.parse.quote(handle, safe="@.")
    html = fetch_url_text(f"https://www.youtube.com/{encoded}")
    cid = extract_channel_id_from_html(html)
    if cid:
      cache[cache_key] = cid
      return cid
    raise ValueError(f"Could not resolve channel_id for {handle}")

  if ch.get("search_query"):
    query = ch["search_query"]
    cache_key = f"query:{query}"
    if cache_key in cache and str(cache[cache_key]).startswith("UC"):
      return cache[cache_key]

    encoded_q = urllib.parse.quote_plus(query)
    html = fetch_url_text(
        f"https://www.youtube.com/results?search_query={encoded_q}"
    )
    cid = extract_channel_id_from_html(html)
    if cid:
      cache[cache_key] = cid
      return cid
    raise ValueError(f"Could not resolve channel_id for query '{query}'")

  raise ValueError("Channel entry missing handle or search_query")


def fetch_channel_videos(channel_id, category="عام"):
  url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
  req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
  with urllib.request.urlopen(req, timeout=20) as resp:
    xml_data = resp.read()

  root = ET.fromstring(xml_data)
  feed_title_el = root.find("atom:title", NS)
  channel_name = (
      feed_title_el.text.strip()
      if (feed_title_el is not None and feed_title_el.text)
      else "مكتبة_نبض"
  )

  items = []
  for entry in root.findall("atom:entry", NS):
    vid_el = entry.find("yt:videoId", NS)
    author_el = entry.find("atom:author/atom:name", NS)
    if vid_el is None or not vid_el.text:
      continue

    vid = vid_el.text.strip()
    user_name = (
        author_el.text.strip()
        if (author_el is not None and author_el.text)
        else channel_name
    )

    items.append({
        "id": f"yt_short_{vid}",
        "user": user_name,
        "title": "",
        "category": category,
        "desc": "",
        "type": "youtube",
        "url": f"https://www.youtube.com/shorts/{vid}",
    })
  return items


def extract_video_id(url_or_id):
  if not url_or_id:
    return ""
  s = str(url_or_id).strip()
  if re.fullmatch(r"[\w-]{11}", s):
    return s
  m = re.search(r"(?:/shorts/|/v/|/embed/|v=)([\w-]{11})", s)
  return m.group(1) if m else ""


def normalize_manual_entry(item):
  if isinstance(item, str):
    vid = extract_video_id(item)
    if not vid:
      return None
    return {
        "id": f"yt_short_{vid}",
        "user": "مكتبة_نبض",
        "title": "",
        "category": "عام",
        "desc": "",
        "type": "youtube",
        "url": f"https://www.youtube.com/shorts/{vid}",
    }

  if isinstance(item, dict):
    entry = dict(item)
    vid = extract_video_id(entry.get("url") or entry.get("id") or "")
    if vid and not entry.get("id"):
      entry["id"] = f"yt_short_{vid}"
    if vid and not entry.get("url"):
      entry["url"] = f"https://www.youtube.com/shorts/{vid}"
    entry.setdefault("user", "مكتبة_نبض")
    entry.setdefault("title", "")
    entry.setdefault("category", "عام")
    entry.setdefault("desc", "")
    entry.setdefault("type", "youtube")
    return entry if entry.get("id") else None

  return None


def merge_ordered_reels(existing_reels, newly_added, sync_meta=True, top_pin=True):
  # توحيد العناصر الجديدة (يدوية + قادمة من القنوات) مع الحفاظ على ترتيبها
  dedup_new = []
  new_by_id = {}
  for raw in newly_added:
    item = normalize_manual_entry(raw)
    if not item:
      continue
    iid = item["id"]
    if iid in new_by_id:
      continue
    new_by_id[iid] = item
    dedup_new.append(item)

  # تحديث العناصر الموجودة مسبقاً في مكانها دون تغيير ترتيبها
  kept_existing = []
  updated_count = 0
  for raw in existing_reels:
    if not isinstance(raw, dict):
      continue
    iid = raw.get("id")
    if not iid:
      continue
    if iid in new_by_id:
      incoming = new_by_id[iid]
      if sync_meta:
        changed = False
        for k in ("user", "category", "url", "type"):
          if incoming.get(k) and raw.get(k) != incoming.get(k):
            raw[k] = incoming[k]
            changed = True
        if changed:
          updated_count += 1
      # إزالته من قائمة الإضافات الجديدة حتى لا يُكرر في الأعلى
      dedup_new = [x for x in dedup_new if x["id"] != iid]
    kept_existing.append(raw)

  if top_pin:
    merged = dedup_new + kept_existing
  else:
    merged = kept_existing + dedup_new

  return merged, len(dedup_new), updated_count


def main():
  reels = load_json_list(REELS_FILE)
  cache = load_cache()

  # دعم إضافة روابط يدوية مؤقتة عبر متغير البيئة MANUAL_REELS_JSON (مصفوفة JSON لروابط أو كائنات)
  manual_raw = os.environ.get("MANUAL_REELS_JSON", "").strip()
  manual_items = []
  if manual_raw:
    try:
      parsed_manual = json.loads(manual_raw)
      if isinstance(parsed_manual, list):
        manual_items = parsed_manual
    except json.JSONDecodeError as e:
      print(f"Invalid MANUAL_REELS_JSON: {e}")

  fetched_items = []
  for ch in CHANNELS:
    label = ch.get("handle") or ch.get("search_query") or "unknown"
    cat = ch.get("category", "عام")
    try:
      cid = resolve_channel_id(ch, cache)
      fetched_items.extend(fetch_channel_videos(cid, cat))
    except Exception as e:
      print(f"Error fetching {label}: {e}")

  save_cache(cache)

  # الأولوية القصوى في القمة: الروابط اليدوية المضافة ثم أحدث فيديوهات القنوات، ثم الباقي كما هو
  combined_new = manual_items + fetched_items
  merged_reels, added_count, updated_count = merge_ordered_reels(
      reels,
      combined_new,
      sync_meta=SYNC_EXISTING_META,
      top_pin=TOP_PIN_NEW,
  )

  if added_count > 0 or updated_count > 0 or merged_reels != reels:
    with open(REELS_FILE, "w", encoding="utf-8") as f:
      json.dump(merged_reels, f, ensure_ascii=False, indent=2)
      f.write("\n")
    print(f"Added at top: {added_count}, Updated meta: {updated_count}")
  else:
    print("No new videos or updates.")


if __name__ == "__main__":
  main()
