"""Upload output/short.mp4 using the YouTube Data API."""
import json
import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

creds = Credentials(
    None,
    refresh_token=os.environ["YT_REFRESH_TOKEN"],
    client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"],
    token_uri="https://oauth2.googleapis.com/token",
)
with open("output/meta.json", encoding="utf-8") as f:
    meta = json.load(f)

request = build("youtube", "v3", credentials=creds).videos().insert(
    part="snippet,status",
    body={
        "snippet": {**meta, "categoryId": "27"},  # 27 = Education
        "status": {"privacyStatus": os.getenv("PRIVACY") or "private",
                   "selfDeclaredMadeForKids": False},
    },
    media_body=MediaFileUpload("output/short.mp4", mimetype="video/mp4", resumable=True),
)
response = None
while response is None:
    _, response = request.next_chunk(num_retries=3)
print("Uploaded: https://youtube.com/shorts/" + response["id"])
