import json
import re

import requests
import streamlit as st
from st_keyup import st_keyup


def get_autocomplete_suggestions(q: str) -> dict:
  query = q.strip()
  url = "https://suggestqueries-clients6.youtube.com/complete/search"
  headers = {
      "accept": "*/*",
      "accept-language": "en-US,en;q=0.9",
      "origin": "https://www.youtube.com",
      "referer": "https://www.youtube.com/",
      "user-agent": (
          "Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) "
          "AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/143.0.0.0 Mobile Safari/537.36"
      ),
  }
  params = {
      "ds": "yt",
      "hl": "en",
      "gl": "in",
      "client": "youtube",
      "gs_ri": "youtube",
      "tok": "iNaG2NDGF_Ti2dPRguRNIQ",
      "h": "180",
      "w": "320",
      "ytvs": "1",
      "gs_id": "2",
      "q": query,
      "cp": str(len(query)),
  }

  response = requests.get(url, params=params, headers=headers, timeout=15)
  response.raise_for_status()

  match = re.search(
      r"window\.google\.ac\.h\((.*)\)\s*$", response.text.strip(), re.DOTALL
  )
  if not match:
    raise ValueError("Invalid Google AC response format")

  data = json.loads(match.group(1))
  raw_suggestions = data[1] if isinstance(data, list) and len(data) > 1 else []

  suggestions = [
      {"text": item[0]}
      for item in raw_suggestions
      if isinstance(item, list) and item and isinstance(item[0], str)
  ]

  return {"suggestions": suggestions}


@st.cache_data(ttl=120, show_spinner=False)
def cached_suggestions(query: str) -> dict:
  return get_autocomplete_suggestions(query)


st.set_page_config(page_title="Live YouTube Autocomplete JSON", page_icon="⚡")
st.title("Live YouTube Autocomplete Search")

# debounce=200 waits 200ms after the user pauses typing before triggering a rerun
q = st_keyup(
    "Search prefix",
    placeholder="Start typing...",
    debounce=200,
)

if q and q.strip():
  try:
    payload = cached_suggestions(q.strip())
    st.json(payload)
  except ValueError as exc:
    st.error(str(exc))
  except requests.RequestException as exc:
    st.error(f"Request failed: {exc}")
  except (json.JSONDecodeError, TypeError) as exc:
    st.error(f"Failed to parse autocomplete JSON: {exc}")
