
import os
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

SUBREDDIT = "buildapcsales"
STATE_FILE = "reddit_seen.json"
FEED_URL = f"https://www.reddit.com/r/{SUBREDDIT}/new/.rss"

PUSHOVER_TOKEN = os.environ["PUSHOVER_TOKEN"]
PUSHOVER_USER = os.environ["PUSHOVER_USER"]

def get_posts():
    req = urllib.request.Request(
        FEED_URL,
        headers={"User-Agent": "RedditPushoverMonitor/1.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        root = ET.fromstring(response.read())

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    posts = []
    for entry in root.findall("atom:entry", ns):
        post_id = entry.findtext("atom:id", default="", namespaces=ns)
        title = entry.findtext("atom:title", default="New Reddit post", namespaces=ns)
        link = entry.find("atom:link", ns).attrib["href"]
        if post_id:
            posts.append({"id": post_id, "title": title, "link": link})
    return posts

def send_notification(title, link):
    data = urllib.parse.urlencode({
        "token": PUSHOVER_TOKEN,
        "user": PUSHOVER_USER,
        "title": f"r/{SUBREDDIT}",
        "message": f"{title}\n{link}",
        "priority": 0
    }).encode()
    req = urllib.request.Request(
        "https://api.pushover.net/1/messages.json",
        data=data
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.loads(response.read())
    if result.get("status") != 1:
        raise RuntimeError(f"Pushover error: {result}")

def main():
    posts = get_posts()
    if not posts:
        print("No posts found.")
        return

    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            seen = set(json.load(f))
        new_posts = [p for p in posts if p["id"] not in seen]
        for post in reversed(new_posts):
            send_notification(post["title"], post["link"])
            print("Sent:", post["title"])
        seen.update(p["id"] for p in posts)
    else:
        seen = {p["id"] for p in posts}
        print("First run: saved existing posts without sending alerts.")

    with open(STATE_FILE, "w") as f:
        json.dump(sorted(seen)[-5000:], f, indent=2)

if __name__ == "__main__":
    main()
