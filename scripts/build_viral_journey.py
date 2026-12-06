"""
Builds the Viral International-Style Journey Edit in DaVinci Resolve Studio 21 (project 'test1'):
- Clip 1 Hook: DJI_20261109063747_0038_D.MP4 strictly from 0:02 to 0:15 (frames 48 -> 360 @ 23.976fps)
  capturing Sunrise, Stream, and moving Bus Window view, with an intro text overlay.
- Remaining cuts: Fast-paced viral travel clippings from 0038_D (0:15+) and 0039_D (100fps Speed Warp).
- Watermark: Overlays IlluMen_Dev-action4-overlay-hd.png from ACTIONCAM_WATERMARKS_DIR on Track V2.
- Original noisy camera/bus audio completely removed.
- Color Grade: DJI D-Log M to Rec.709 V1.cube + brightened natural CDL keeping the original look.
- Audio Mix from ACTIONCAM_SOUNDS_DIR: Soothing ambience + cinematic travel sweeps.
- Exports video, thumbnail still, .srt captions, and title.txt into gitignored exports/YouTube/Illumen_Dev_Journey/.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from actioncam_mcp.config import DEFAULT_WATERMARKS_DIR
from actioncam_mcp.core.resolve_client import ResolveClient
from actioncam_mcp.core.audio_engine import AudioEngine
from actioncam_mcp.core.export_manager import ExportManager
from actioncam_mcp.core.youtube_publisher import YouTubePublisher

LUT_DLOG = "DJI/DJI OSMO Action 4 D-Log M to Rec.709 V1.cube"

VIRAL_JOURNEY_CDL = {
    "Slope": "1.08 1.07 1.04",
    "Offset": "0.025 0.025 0.022",
    "Power": "0.97 0.98 1.00",
    "Saturation": "1.10",
}


def get_or_create_clean_timeline(client: ResolveClient, proj, mp, name: str):
    tl_count = proj.GetTimelineCount() or 0
    tl = None
    for idx in range(1, tl_count + 1):
        candidate = proj.GetTimelineByIndex(idx)
        if candidate and candidate.GetName() == name:
            tl = candidate
            break
    if tl is None:
        tl = mp.CreateEmptyTimeline(name)
        if not tl:
            raise RuntimeError(f"Failed to create timeline '{name}'")
    else:
        proj.SetCurrentTimeline(tl)
        client.clear_timeline_tracks(tl)
    proj.SetCurrentTimeline(tl)
    return tl


def strip_all_audio(tl) -> int:
    removed = 0
    for t_idx in range(1, (tl.GetTrackCount("audio") or 0) + 1):
        items = tl.GetItemListInTrack("audio", t_idx) or []
        if items:
            tl.DeleteClips(items, False)
            removed += len(items)
    return removed


def main():
    client = ResolveClient()
    if not client.is_connected():
        print("[ERROR] DaVinci Resolve Studio is not connected. Open Resolve Studio with project 'test1' first.")
        return False

    proj = client.get_current_project()
    mp = proj.GetMediaPool()
    tl = get_or_create_clean_timeline(client, proj, mp, "Journey_Edit")

    # Opening Intro Text Card
    client.insert_fusion_text_plus(tl, "THE JOURNEY\nSunrise • Stream • Bus Window", fps=100.0, at_end=True)

    # 0038_D is 23.976fps: 0:02 = frame 48, 0:15 = frame 360 (13.01s hook)
    shots = [
        {"clip": "DJI_20261109063747_0038_D.MP4", "in": 48,   "out": 360,  "zoom": True,  "speed_warp": False, "label": "Intro Hook (0:02-0:15 Sunrise/Stream/Bus)"},
        {"clip": "DJI_20261109064017_0039_D.MP4", "in": 250,  "out": 600,  "zoom": False, "speed_warp": True,  "label": "Fast Travel Glide 1"},
        {"clip": "DJI_20261109063747_0038_D.MP4", "in": 370,  "out": 490,  "zoom": True,  "speed_warp": False, "label": "Bus Window Beat"},
        {"clip": "DJI_20261109064017_0039_D.MP4", "in": 1600, "out": 1950, "zoom": False, "speed_warp": True,  "label": "Momentum Cut"},
        {"clip": "DJI_20261109064017_0039_D.MP4", "in": 3400, "out": 3750, "zoom": False, "speed_warp": True,  "label": "Scenic Sweep"},
        {"clip": "DJI_20261109063747_0038_D.MP4", "in": 520,  "out": 660,  "zoom": True,  "speed_warp": False, "label": "Stream & Horizon"},
        {"clip": "DJI_20261109064017_0039_D.MP4", "in": 5400, "out": 5800, "zoom": False, "speed_warp": True,  "label": "High-Energy Reveal"},
        {"clip": "DJI_20261109064017_0039_D.MP4", "in": 7600, "out": 8100, "zoom": True,  "speed_warp": True,  "label": "Golden Climax"},
    ]

    append_list = []
    for s in shots:
        item = client.find_media_item_by_name(s["clip"])
        if not item:
            raise RuntimeError(f"Clip {s['clip']} not found in Media Pool")
        append_list.append({"mediaPoolItem": item, "startFrame": float(s["in"]), "endFrame": float(s["out"])})

    mp.AppendToTimeline(append_list)
    v1_items = [it for it in (tl.GetItemListInTrack("video", 1) or []) if it.GetName() != "Text+"]
    cut_frames = []
    for idx, item in enumerate(v1_items):
        cfg = shots[idx]
        client.apply_color_grade(item, lut_path=LUT_DLOG, cdl=VIRAL_JOURNEY_CDL, node_index=1)
        if cfg["speed_warp"]:
            client.apply_studio_speed_warp(item)
        if cfg["zoom"]:
            item.SetProperty("DynamicZoomEnabled", True)
        cut_frames.append(item.GetStart())

    client.insert_fusion_text_plus(tl, "ILLUMEN DEV\nThe Journey Continues...", fps=100.0, at_end=True)

    # Embedded transparent SVG-rendered Watermark on Track V2 (small, top-left, 45% opacity)
    wm_dir = Path(os.getenv("ACTIONCAM_WATERMARKS_DIR", str(DEFAULT_WATERMARKS_DIR)))
    wm_file = wm_dir / "IlluMen_Dev-watermark-transparent.png"
    if not wm_file.exists():
        wm_file = wm_dir / "IlluMen_Dev-action4-overlay-hd.png"
    if wm_file.exists():
        wm_ok = client.overlay_watermark(
            tl, str(wm_file), track_index=2, opacity=45.0, zoom=0.22, pan=-700.0, tilt=410.0
        )
        print(f"Watermark overlaid on V2 (top-left, small, transparent): {wm_ok}")

    # Strip noisy camera audio
    stripped = strip_all_audio(tl)
    print(f"Removed {stripped} original camera audio clips.")

    # Audio mixin from ACTIONCAM_SOUNDS_DIR (travel acoustic music + transition sweeps)
    sounds_dir = AudioEngine().sfx_library_dir
    travel_music = str(sounds_dir / "wikimedia-travel-acoustic.ogg")
    ambience = str(sounds_dir / "mixkit-crickets-and-insects-in-the-wild-ambience-39.wav")
    trailer_swoosh = str(sounds_dir / "mixkit-cinematic-transition-swoosh-heartbeat-trailer-488.wav")
    reverb_woosh = str(sounds_dir / "mixkit-cinematic-tunnel-reverb-woosh-1486.wav")
    small_sweep = str(sounds_dir / "mixkit-fast-small-sweep-transition-166.wav")
    rocket_whoosh = str(sounds_dir / "mixkit-fast-rocket-whoosh-1714.wav")
    bgm_track = travel_music if os.path.exists(travel_music) else ambience
    audio_entries = [
        {"path": bgm_track,      "track_index": 1, "record_frame": 360000},
        {"path": trailer_swoosh, "track_index": 2, "record_frame": max(360000, cut_frames[1] - 40)},
        {"path": small_sweep,    "track_index": 2, "record_frame": max(360000, cut_frames[2] - 20)},
        {"path": reverb_woosh,   "track_index": 2, "record_frame": max(360000, cut_frames[4] - 35)},
        {"path": small_sweep,    "track_index": 2, "record_frame": max(360000, cut_frames[5] - 20)},
        {"path": rocket_whoosh,  "track_index": 2, "record_frame": max(360000, cut_frames[7] - 30)},
    ]
    client.append_audio_clips(tl, audio_entries, bin_name="03 Audio & SFX")

    # Separate gitignored YouTube package folder
    yt_base = ExportManager.classify_export_dir(str(ROOT / "exports"), profile_key="youtube_1080p")
    pkg_dir = yt_base / "Illumen_Dev_Journey"
    pkg_dir.mkdir(parents=True, exist_ok=True)

    thumb_path = client.export_thumbnail_still(str(pkg_dir / "Illumen_Dev_Journey_thumbnail.png"), timecode="01:00:08:00")
    YouTubePublisher.prepare_youtube_package(
        package_dir=str(pkg_dir),
        video_stem="Illumen_Dev_Journey",
        title="Sunrise Through the Bus Window | Morning Journey (DJI Osmo Action 4)",
        description="A calm sunrise journey by bus past flowing streams and golden morning light. Shot on DJI Osmo Action 4 in 10-bit D-Log M and graded in DaVinci Resolve Studio.",
        tags=["DJI Osmo Action 4", "Sunrise Journey", "Travel Vlog", "DaVinci Resolve", "Illumen dev"],
        chapters=[
            {"time": "00:00", "title": "Intro — Sunrise, Stream & Bus Window"},
            {"time": "00:18", "title": "Morning Travel Montage"},
            {"time": "00:48", "title": "Outro — Illumen dev"},
        ],
        caption_cues=[
            {"start": 0.0, "end": 5.0, "text": "THE JOURNEY — Sunrise, Stream & Bus Window"},
            {"start": 5.0, "end": 18.0, "text": "Morning light passing through the bus window."},
            {"start": 18.0, "end": 48.0, "text": "Chasing golden hour along the open road."},
        ],
        thumbnail_path=thumb_path,
    )

    res = client.render_timeline(tl, str(pkg_dir), "Illumen_Dev_Journey", preset_name="YouTube - 1080p", wait=True)
    print("Render & YouTube Package Result:", res)
    return True


if __name__ == "__main__":
    main()
