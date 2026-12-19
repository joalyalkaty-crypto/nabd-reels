import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CHANNELS = [
    # كوميديا
    {"handle": "@albalqeny", "category": "كوميديا"},
    {"handle": "@saleh_alhmad", "category": "كوميديا"},
    {"handle": "@العقل_الفضولي", "category": "كوميديا"},
    {"handle": "@heromeowarabia", "category": "كوميديا"},
    # علوم / معلومات عامة
    {"handle": "@هل_كنت_تعلم", "category": "علوم"},
    {"handle": "@prof.elfaidi.science", "category": "علوم"},
    {"handle": "@miwusciencearabic", "category": "علوم"},
    # عائلة / أطفال
    {"handle": "@MashaBearARAB", "category": "عائلة"},
    {"handle": "@arabiclionfamily", "category": "عائلة"},
    {"handle": "@aboraadfamily9744", "category": "عائلة"},
    # حيوانات / قطط
    {"handle": "@rami.alahmed", "category": "حيوانات"},
    # رياضة
    {"handle": "@arabfootball-p1z", "category": "رياضة"},
    {"handle": "@barcahub-sanae", "category": "رياضة"},
    {"handle": "@SaudiProLeague", "category": "رياضة"},
    # طبخ
    {"handle": "@aklatlubnan", "category": "طبخ"},
    {"handle": "@beit_albaraka", "category": "طبخ"},
    {"handle": "@MalikaKitchen", "category": "طبخ"},
    {"handle": "@rehamelbarrag", "category": "طبخ"},
    {"handle": "@shaimarecipes", "category": "طبخ"},
    # تقنية
    {"handle": "@ArabProTech", "category": "تقنية"},
    # سفر
    {"handle": "@ahmedalmazmi", "category": "سفر"},
    {"handle": "@ThomsonTravels", "category": "سفر"},
    {"handle": "@TravelwithSindbad", "category": "سفر"},
    {"handle": "@IbnHattutaTravels", "category": "سفر"},
    # جمال
    {"handle": "@DNBeautyArabic", "category": "جمال"},
    # سيارات
    {"handle": "@tarekabdelsalam", "category": "سيارات"},
    {"handle": "@GearsMe", "category": "سيارات"},
    {"handle": "@AmrHafez", "category": "سيارات"},
    # ألعاب
    {"handle": "@ahmedalsharari", "category": "ألعاب"},
    {"handle": "@AliHashem", "category": "ألعاب"},
    {"handle": "@ArabGamesNetwork", "category": "ألعاب"},
    # موسيقى
    {"handle": "@ArabicTechnoShorts", "category": "موسيقى"},
    # تعليم
    {"handle": "@Arabic_Lughotiy", "category": "تعليم"},
    # صحة
    {"handle": "@DrMujahidAlJawfi", "category": "صحة"},
    {"handle": "@HealthTipsArabic", "category": "صحة"},
    {"handle": "@DrGhamdanAlQusari", "category": "صحة"},
    # دين
    {"handle": "@TowardsEternityArabic", "category": "دين"},
    {"handle": "@Thewayoftruth", "category": "دين"},
    {"handle": "@DrKhaledAlMusleh", "category": "دين"},
    # تاريخ
    {"handle": "@KhafayaHistory", "category": "تاريخ"},
    {"handle": "@SijillalMalahim", "category": "تاريخ"},
    # طبيعة
    {"handle": "@NatureAroundWorld", "category": "طبيعة"},
    {"handle": "@OmerGhabban", "category": "طبيعة"},
    # تحديات
    {"handle": "@MamlakatAlTahadi", "category": "تحديات"},
]

REELS_FILE = "reels.json"
CACHE_FILE = "channels_cache.json"
SYNC_EXISTING_META = True  # حدّث اسم القناة وتصنيفها للعناصر الموجودة مسبقاً
INSERT_NEW_AT_TOP = True  # ضع الفيديوهات الجديدة في بداية القائمة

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


def resolve_channel_id(handle, cache):
  if handle in cache and str(cache[handle]).startswith("UC"):
    return cache[handle]

  encoded = urllib.parse.quote(handle, safe="@.")
  url = f"https://www.youtube.com/{encoded}"
  req = urllib.request.Request(
      url,
      headers={
          "User-Agent": "Mozilla/5.0",
          "Accept-Language": "en-US,en;q=0.9",
      },
  )
  with urllib.request.urlopen(req, timeout=20) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

  patterns = [
      r'"channelId":"(UC[\w-]+)"',
      r'"externalId":"(UC[\w-]+)"',
      r"https://www\.youtube\.com/channel/(UC[\w-]+)",
  ]
  for pat in patterns:
    m = re.search(pat, html)
    if m:
      cid = m.group(1)
      cache[handle] = cid
      return cid

  raise ValueError(f"Could not resolve channel_id for {handle}")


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


def main():
  reels = load_json_list(REELS_FILE)
  index_by_id = {
      item.get("id"): idx
      for idx, item in enumerate(reels)
      if isinstance(item, dict) and item.get("id")
  }
  cache = load_cache()

  added_items = []
  updated = 0

  for ch in CHANNELS:
    handle = ch["handle"]
    cat = ch.get("category", "عام")
    try:
      cid = resolve_channel_id(handle, cache)
      fetched = fetch_channel_videos(cid, cat)

      for v in fetched:
        vid_id = v["id"]
        if vid_id in index_by_id:
          if SYNC_EXISTING_META:
            existing = reels[index_by_id[vid_id]]
            changed = False
            if existing.get("user") != v["user"]:
              existing["user"] = v["user"]
              changed = True
            if cat != "عام" and existing.get("category") != cat:
              existing["category"] = cat
              changed = True
            if existing.get("title") != "" or existing.get("desc") != "":
              existing["title"] = ""
              existing["desc"] = ""
              changed = True
            if changed:
              updated += 1
        else:
          added_items.append(v)
          index_by_id[vid_id] = -1  # علامة لمنع التكرار داخل نفس الدورة
    except Exception as e:
      print(f"Error fetching {handle}: {e}")

  save_cache(cache)

  if added_items:
    if INSERT_NEW_AT_TOP:
      reels = added_items + reels
    else:
      reels.extend(added_items)

  if added_items or updated > 0:
    with open(REELS_FILE, "w", encoding="utf-8") as f:
      json.dump(reels, f, ensure_ascii=False, indent=2)
      f.write("\n")
    print(f"Added: {len(added_items)}, Updated meta: {updated}")
  else:
    print("No new videos or updates.")


if __name__ == "__main__":
  main()
