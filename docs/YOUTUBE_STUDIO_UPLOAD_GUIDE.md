# YouTube Studio Upload & Viral Growth Guide

A step-by-step visual guide showing **which generated export files go where** inside **YouTube Studio** (`https://studio.youtube.com/`), plus how to publish and maximize reach.

---

## Export Package File Map (`exports/YouTube/Illumen_Dev_Journey/`)

| Generated File | Where It Goes in YouTube Studio |
| :--- | :--- |
| `Illumen_Dev_Journey.mp4` | **Create → Upload videos** (main video file) |
| `title.txt` | **Details → Title** |
| `Illumen_Dev_Journey.youtube.json` | **Details → Description** (`snippet.description` + Chapters) & **Show More → Tags** (`snippet.tags`) |
| `Illumen_Dev_Journey_thumbnail.png` | **Details → Thumbnail → Upload thumbnail** |
| `Illumen_Dev_Journey.srt` | **Video elements → Subtitles (Add) → Upload file → With timing** |

---

## Step 1 — Upload the Exported Video

1. Go to **https://studio.youtube.com/** and click **+ CREATE → Upload videos** in the top right.
2. Select `exports/YouTube/Illumen_Dev_Journey/Illumen_Dev_Journey.mp4`.

![Step 1 — Upload Video Diagram](assets/yt-step-01-upload.png)

---

## Step 2 — Details, SEO Metadata & Thumbnail

1. **Title**: Paste the contents of `title.txt`.
2. **Description**: Paste `snippet.description` from `Illumen_Dev_Journey.youtube.json` (includes `00:00`, `00:18`, `00:48` chapters).
3. **Thumbnail**: Click **Upload thumbnail** and choose `Illumen_Dev_Journey_thumbnail.png`.
4. **Tags**: Expand **Show more** and paste `snippet.tags` from `Illumen_Dev_Journey.youtube.json`.
5. **Audience**: Select **No, it's not made for kids**.

![Step 2 — Details and Thumbnail Diagram](assets/yt-step-02-details-thumbnail.png)

---

## Step 3 — Captions (`.srt`), End Screen & Cards

1. Go to **Video elements → Subtitles → Add → Upload file → With timing**.
2. Select `Illumen_Dev_Journey.srt`.
3. Add an **End screen** (Subscribe + Best for viewer) over the last 5 seconds (`"ILLUMEN DEV / The Journey Continues..."`).
4. Add a **Card** around `00:18` pointing to another channel video (e.g., `Into My Cat (Pintu)`).

![Step 3 — Video Elements and Captions Diagram](assets/yt-step-03-elements-captions.png)

---

## Step 4 — Checks & Visibility

1. On **Checks**, confirm **Copyright: No issues found** (Wikimedia CC acoustic track + Mixkit SFX).
2. On **Visibility**, choose **Public** (or **Schedule** for peak local evening viewing hours, e.g. `18:00–20:00`).

![Step 4 — Checks and Visibility Diagram](assets/yt-step-04-checks-visibility.png)

---

## Step 5 — How to Post & Make It Viral

1. **First 15 Minutes — Pin a Comment**: Pin an engaging question right after publishing (e.g. *"Which sunrise moment hit hardest — the stream or the bus window? 🌅"*).
2. **Protect the 0:02–0:15 Hook**: Keep the opening 13-second sunrise/stream/bus-window sequence intact to maximize 30-second retention.
3. **Shorts Funnel**: Export a 9:16 vertical cutdown (`reels_shorts_9_16` → `exports/Reels_Shorts/`) and link it to the full video via **Related Video**.
4. **CTR Check at 24 Hours**: If Click-Through Rate is below `5%`, swap in a higher-contrast thumbnail crop or tighten the title hook.
5. **Optional API Auto-Upload**: Set `YOUTUBE_OAUTH_TOKEN` and run `actioncam_youtube_prepare_upload` with `execute_upload=true` to automate metadata + resumable upload.

![Step 5 — Viral Distribution Checklist Diagram](assets/yt-step-05-viral-checklist.png)
