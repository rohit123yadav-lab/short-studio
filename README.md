# YouTube Shorts bot (amazing facts)

Groq writes the script, Edge TTS reads it, Pexels supplies clips, FFmpeg builds a
1080x1920 video, and the YouTube Data API uploads it.

## 1. Create the repo
Create a new repo on github.com (public = free standard Actions minutes).
Upload these files. The `.github` folder is hidden and drag-and-drop may skip it:
if so, use Add file > Create new file, name it `.github/workflows/shorts.yml`
and paste the contents.

## 2. Free API keys
- Groq: console.groq.com > API Keys
- Pexels: pexels.com/api

## 3. YouTube access
1. console.cloud.google.com > new project.
2. APIs & Services > Library > enable **YouTube Data API v3**.
3. Configure the OAuth consent screen (Google Auth Platform), audience External.
4. Publish the app to **In production**. In Testing mode the refresh token
   expires after 7 days. For personal use you can click through the
   "unverified app" warning.
5. Credentials > Create OAuth client ID > **Desktop app** > download the JSON.
6. On your computer: rename it `client_secret.json`, put it next to
   `get_refresh_token.py`, then run:
       pip install google-auth-oauthlib
       python get_refresh_token.py
   Sign in with the account that owns your channel.
Never upload `client_secret.json` or the token to GitHub.

## 4. Add secrets
Settings > Secrets and variables > Actions > New repository secret:
GROQ_API_KEY, PEXELS_API_KEY, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN

## 5. Make a video
1. Actions > Run workflow > step `draft`. A file appears in `drafts/`.
2. Open the source link and check every fact. Edit the file on GitHub (pencil icon):
   rewrite lines, add `my_take` (required: your opinion or example), optionally
   `my_opening`, then set `"approved": true` and commit.
3. Optional own voice: record on your phone and upload to `recordings/` as
   `<draft_id>-take.m4a` and `<draft_id>-opening.m4a`. Say the same words as in the
   draft, because the captions come from the text. In a public repo, anyone can
   download these recordings and drafts.
4. Run workflow > step `render`, paste the draft id, upload off. Watch the video.
5. Run it again with upload on (stays private), then publish in YouTube Studio.
   Or upload the downloaded file yourself and skip the API.

## 6. Schedule drafts
Add the repository variable `AUTO_DRAFT` = `true` for drafts on Mon, Wed, Fri.
Optional secret `PIXABAY_API_KEY` adds a backup video source.

## Change topics
`config.json` topics must be English Wikipedia article titles.

## Notes
- Tick "altered or synthetic content" if a video looks real and could mislead.
- No setup can guarantee monetisation. Vary your wording and add real input.
- Edge TTS is an unofficial free service and can stop working.
- Text is adapted from Wikipedia (CC BY-SA); keep the source link in the description.
