"""
YouTube Export & Publish Helper for ActionCam MCP Studio.
Combines reference discovery / metadata extraction (inspired by ia-programming/youtube-mcp)
with YouTube Data API v3 resumable upload & SEO sidecar generation for exports/YouTube/.
"""

import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


YOUTUBE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"


class YouTubePublisher:
    """Prepares YouTube SEO metadata sidecars, searches reference videos, and uploads via OAuth2."""

    def __init__(self, oauth_token: Optional[str] = None):
        self.oauth_token = oauth_token or os.getenv("YOUTUBE_OAUTH_TOKEN")

    @staticmethod
    def generate_youtube_metadata(
        title: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        category_id: str = "22",
        privacy_status: str = "private",
        chapters: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        """Builds a YouTube Data API v3 snippet + status payload."""
        desc_lines = [description.strip()] if description else []
        if chapters:
            desc_lines.append("\nChapters:")
            for ch in chapters:
                desc_lines.append(f"{ch.get('time', '00:00')} {ch.get('title', 'Section')}")
        return {
            "snippet": {
                "title": title[:100],
                "description": "\n".join(desc_lines).strip(),
                "tags": tags or ["DJI Action 4", "DaVinci Resolve", "Travel"],
                "categoryId": str(category_id),
            },
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }

    @staticmethod
    def _format_srt_time(seconds: float) -> str:
        ms = int(round((seconds % 1.0) * 1000))
        total_s = int(seconds)
        hh = total_s // 3600
        mm = (total_s % 3600) // 60
        ss = total_s % 60
        return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"

    @classmethod
    def generate_srt_captions(cls, cues: List[Dict[str, Any]]) -> str:
        """
        Generates an SRT subtitle string from cues:
        [{"start": 0.0, "end": 4.5, "text": "Sunrise over the stream..."}]
        """
        blocks = []
        for idx, cue in enumerate(cues, start=1):
            start_str = cls._format_srt_time(float(cue.get("start", 0.0)))
            end_str = cls._format_srt_time(float(cue.get("end", 3.0)))
            text = str(cue.get("text", "")).strip()
            if text:
                blocks.append(f"{idx}\n{start_str} --> {end_str}\n{text}\n")
        return "\n".join(blocks)

    @classmethod
    def prepare_youtube_package(
        cls,
        package_dir: str,
        video_stem: str,
        title: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        chapters: Optional[List[Dict[str, str]]] = None,
        caption_cues: Optional[List[Dict[str, Any]]] = None,
        thumbnail_path: Optional[str] = None,
        privacy_status: str = "private",
    ) -> Dict[str, Any]:
        """
        Creates a dedicated gitignored YouTube export package folder containing:
        - title.txt
        - <video_stem>.youtube.json
        - <video_stem>.srt (captions)
        - <video_stem>_thumbnail.png (if captured)
        """
        pkg = Path(package_dir)
        pkg.mkdir(parents=True, exist_ok=True)

        title_file = pkg / "title.txt"
        title_file.write_text(title.strip() + "\n", encoding="utf-8")

        metadata = cls.generate_youtube_metadata(
            title=title,
            description=description,
            tags=tags,
            privacy_status=privacy_status,
            chapters=chapters,
        )
        sidecar = cls.write_metadata_sidecar(str(pkg / f"{video_stem}.mp4"), metadata)

        srt_file = pkg / f"{video_stem}.srt"
        srt_text = cls.generate_srt_captions(caption_cues or [
            {"start": 0.0, "end": 5.0, "text": title},
        ])
        srt_file.write_text(srt_text, encoding="utf-8")

        return {
            "package_dir": str(pkg),
            "title_file": str(title_file),
            "metadata_sidecar": str(sidecar),
            "captions_srt": str(srt_file),
            "thumbnail_path": thumbnail_path,
        }

    @classmethod
    def write_metadata_sidecar(cls, video_path: str, metadata: Dict[str, Any]) -> Path:
        """Writes `<video>.youtube.json` next to the exported YouTube MP4."""
        vpath = Path(video_path)
        sidecar = vpath.with_suffix(".youtube.json")
        sidecar.parent.mkdir(parents=True, exist_ok=True)
        sidecar.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return sidecar

    def upload_video_resumable(
        self,
        video_path: str,
        metadata: Dict[str, Any],
        execute_upload: bool = False,
    ) -> Dict[str, Any]:
        """
        Writes the `.youtube.json` metadata sidecar and, when `execute_upload=True`
        with `YOUTUBE_OAUTH_TOKEN` set, performs a YouTube Data API v3 resumable upload.
        """
        vpath = Path(video_path)
        sidecar = self.write_metadata_sidecar(str(vpath), metadata)
        result: Dict[str, Any] = {
            "video_path": str(vpath),
            "metadata_sidecar": str(sidecar),
            "title": metadata["snippet"]["title"],
            "privacy_status": metadata["status"]["privacyStatus"],
        }

        if not execute_upload or not self.oauth_token:
            result["status"] = "Prepared (set YOUTUBE_OAUTH_TOKEN and execute_upload=True to publish)"
            return result

        if not vpath.exists():
            result["status"] = "Error: video file not found"
            return result

        init_req = urllib.request.Request(
            YOUTUBE_UPLOAD_URL,
            data=json.dumps(metadata).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.oauth_token}",
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Length": str(vpath.stat().st_size),
                "X-Upload-Content-Type": "video/mp4",
            },
            method="POST",
        )
        with urllib.request.urlopen(init_req, timeout=30) as resp:
            upload_session_url = resp.headers.get("Location")

        if not upload_session_url:
            result["status"] = "Error: missing resumable upload Location header"
            return result

        video_bytes = vpath.read_bytes()
        put_req = urllib.request.Request(
            upload_session_url,
            data=video_bytes,
            headers={"Content-Type": "video/mp4"},
            method="PUT",
        )
        with urllib.request.urlopen(put_req, timeout=300) as resp:
            uploaded = json.loads(resp.read().decode("utf-8"))

        result["status"] = "Uploaded"
        result["video_id"] = uploaded.get("id")
        result["url"] = f"https://www.youtube.com/watch?v={uploaded.get('id')}" if uploaded.get("id") else None
        return result

    @staticmethod
    def search_reference_videos(query: str, max_results: int = 5) -> List[Dict[str, str]]:
        """
        Lightweight YouTube reference search without API key (inspired by ia-programming/youtube-mcp).
        Returns video IDs, titles, and watch URLs for edit inspiration.
        """
        q = urllib.parse.quote_plus(query)
        url = f"https://www.youtube.com/results?search_query={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        matches = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})".*?"title":\{"runs":\[\{"text":"([^"]+)"\}', html)
        seen = set()
        results: List[Dict[str, str]] = []
        for vid, title in matches:
            if vid in seen:
                continue
            seen.add(vid)
            results.append({
                "video_id": vid,
                "title": title,
                "url": f"https://www.youtube.com/watch?v={vid}",
            })
            if len(results) >= max_results:
                break
        return results
