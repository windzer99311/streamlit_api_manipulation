import json
import re
from urllib.parse import quote_plus

from bs4 import BeautifulSoup
import requests
import streamlit as st


def search_youtube(query: str) -> dict:
  searched_data = []
  search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
  headers = {
      "User-Agent": (
          "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
          " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
      )
  }

  response = requests.get(search_url, headers=headers, timeout=15)
  response.raise_for_status()

  soup = BeautifulSoup(response.text, "html.parser")
  script_tag = soup.find("script", string=re.compile(r"ytInitialData"))

  if not script_tag or not script_tag.string:
    return {"results": searched_data}

  # Match the ytInitialData JSON object up to the closing brace before semicolon/end
  match = re.search(
      r"var\s+ytInitialData\s*=\s*(\{.*?\});", script_tag.string, re.DOTALL
  )
  if not match:
    match = re.search(
        r"ytInitialData\s*=\s*(\{.*?\});", script_tag.string, re.DOTALL
    )
  if not match:
    return {"results": searched_data}

  data = json.loads(match.group(1))

  try:
    sections = data["contents"]["twoColumnSearchResultsRenderer"][
        "primaryContents"
    ]["sectionListRenderer"]["contents"]
  except (KeyError, TypeError):
    return {"results": searched_data}

  for section in sections:
    item_section = section.get("itemSectionRenderer")
    if not item_section:
      continue

    for item in item_section.get("contents", []):
      video = item.get("videoRenderer")
      if not video:
        continue

      runs = video.get("title", {}).get("runs", [])
      title = runs[0].get("text", "") if runs else ""
      video_id = video.get("videoId", "")
      thumbnails = video.get("thumbnail", {}).get("thumbnails", [])
      thumbnail_url = thumbnails[-1].get("url", "") if thumbnails else ""

      if title and video_id:
        searched_data.append(
            {"title": title, "thumbnail": thumbnail_url, "videoId": video_id}
        )

  return {"results": searched_data}


st.set_page_config(page_title="YouTube JSON Search", page_icon="🔍")
st.title("YouTube Search")

query = st.text_input("Search query", placeholder="Enter a song or video name")

if query:
  try:
    with st.spinner("Searching YouTube..."):
      payload = search_youtube(query)
    st.json(payload)
  except requests.RequestException as exc:
    st.error(f"Network error while fetching YouTube results: {exc}")
  except json.JSONDecodeError as exc:
    st.error(f"Failed to parse YouTube response JSON: {exc}")
