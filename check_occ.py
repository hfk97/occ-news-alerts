import os
import re
import urllib.request
from pathlib import Path

PR_URL = "https://www.prnewswire.com/news/optical-cable-corporation/"
STATE_FILE = Path("last_seen.txt")
NTFY_TOPIC = os.environ["NTFY_TOPIC"]


def fetch_latest_release():
  req = urllib.request.Request(
      PR_URL,
      headers={
          "User-Agent": (
              "Mozilla/5.0 (compatible; OCC-Alert-Bot/1.0)"
          )
      },
  )
  with urllib.request.urlopen(req, timeout=20) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

  # Match the first PR Newswire news-releases link and title
  match = re.search(
      r'href="(/news-releases/[^"]+\.html)"[^>]*>.*?<h3[^>]*>(.*?)</h3>',
      html,
      re.DOTALL | re.IGNORECASE,
  )
  if not match:
    # Fallback: match the first news-releases link directly
    match_link = re.search(r'href="(/news-releases/[^"]+\.html)"', html)
    if not match_link:
      raise RuntimeError("Could not find any news release links on the page.")
    rel_url = match_link.group(1)
    title = rel_url.split("/")[-1].replace(".html", "").replace("-", " ").title()
    return f"https://www.prnewswire.com{rel_url}", title

  rel_url = match.group(1)
  raw_title = re.sub(r"<[^>]+>", "", match.group(2))
  title = " ".join(raw_title.split())
  return f"https://www.prnewswire.com{rel_url}", title


def send_ntfy(title, link):
  req = urllib.request.Request(
      f"https://ntfy.sh/{NTFY_TOPIC}",
      data=f"{title}\n{link}".encode("utf-8"),
      method="POST",
      headers={
          "Title": "New OCC Press Release",
          "Click": link,
          "Tags": "newspaper",
      },
  )
  with urllib.request.urlopen(req, timeout=15) as resp:
    print(f"Notification sent! Status: {resp.status}")


def main():
  latest_url, latest_title = fetch_latest_release()
  print(f"Latest found: {latest_title} -> {latest_url}")

  last_seen = (
      STATE_FILE.read_text(encoding="utf-8").strip()
      if STATE_FILE.exists()
      else ""
  )

  if latest_url != last_seen:
    send_ntfy(latest_title, latest_url)
    STATE_FILE.write_text(latest_url, encoding="utf-8")
    print("Updated last_seen.txt")
  else:
    print("No new press releases.")


if __name__ == "__main__":
  main()
