import asyncio
import logging
import os
import re
import uuid
from dataclasses import dataclass, field
from typing import List, Optional

import yt_dlp

logger = logging.getLogger(__name__)


@dataclass
class VideoFormat:
    format_id: str
    format_note: Optional[str] = None
    ext: Optional[str] = None
    resolution: Optional[str] = None
    fps: Optional[int] = None
    filesize: Optional[int] = None
    vcodec: Optional[str] = None
    acodec: Optional[str] = None
    is_video_only: bool = False
    is_audio_only: bool = False

    def to_dict(self):
        return {
            "format_id": self.format_id,
            "format_note": self.format_note or "",
            "ext": self.ext or "",
            "resolution": self.resolution or "",
            "fps": self.fps,
            "filesize": self.filesize,
            "filesize_mb": round(self.filesize / (1024 * 1024), 2) if self.filesize else None,
            "vcodec": self.vcodec or "",
            "acodec": self.acodec or "",
            "is_video_only": self.is_video_only,
            "is_audio_only": self.is_audio_only,
        }


@dataclass
class VideoInfo:
    title: str
    description: str
    thumbnail: str
    duration: int
    uploader: str
    webpage_url: str
    formats: List[VideoFormat]
    platform: str
    audio_formats: List[VideoFormat] = field(default_factory=list)
    video_formats: List[VideoFormat] = field(default_factory=list)
    best_video: Optional[VideoFormat] = None
    best_audio: Optional[VideoFormat] = None

    def to_dict(self):
        return {
            "title": self.title or "未知标题",
            "description": self.description or "",
            "thumbnail": self.thumbnail or "",
            "duration": self.duration,
            "duration_str": f"{self.duration // 60}:{self.duration % 60:02d}",
            "uploader": self.uploader or "",
            "webpage_url": self.webpage_url or "",
            "platform": self.platform,
            "formats": [f.to_dict() for f in self.formats],
            "audio_formats": [f.to_dict() for f in self.audio_formats],
            "video_formats": [f.to_dict() for f in self.video_formats],
            "best_video": self.best_video.to_dict() if self.best_video else None,
            "best_audio": self.best_audio.to_dict() if self.best_audio else None,
        }


@dataclass
class DownloadTask:
    task_id: str
    title: str
    status: str = "pending"
    progress: int = 0
    file_path: str = ""
    download_url: str = ""
    error: str = ""

    def to_dict(self):
        return {
            "task_id": self.task_id,
            "title": self.title,
            "status": self.status,
            "progress": self.progress,
            "file_path": self.file_path,
            "download_url": self.download_url,
            "error": self.error,
        }


class VideoParser:
    PLATFORM_MAP = {
        "douyin": ["douyin.com", "iesdouyin.com"],
        "bilibili": ["bilibili.com", "b23.tv"],
        "youtube": ["youtube.com", "youtu.be"],
        "xigua": ["ixigua.com"],
        "weibo": ["weibo.com"],
        "kuaishou": ["kuaishou.com"],
        "xiaohongshu": ["xiaohongshu.com"],
        "zhihu": ["zhihu.com"],
        "instagram": ["instagram.com"],
        "twitter": ["twitter.com", "x.com"],
        "facebook": ["facebook.com", "fb.watch"],
    }

    def __init__(self, download_dir: str):
        self.download_dir = download_dir
        self._tasks: dict[str, DownloadTask] = {}

    def detect_platform(self, url: str) -> str:
        for platform, domains in self.PLATFORM_MAP.items():
            for domain in domains:
                if domain in url:
                    return platform
        return "unknown"

    def _build_ydl_opts(self, download: bool = False, outtmpl: str = None, platform: str = "") -> dict:
        opts = {
            "quiet": False,
            "no_warnings": False,
            "ignoreerrors": False,
            "skip_download": not download,
            "outtmpl": outtmpl or os.path.join(self.download_dir, "%(title)s.%(ext)s"),
            "http_headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": "https://www.bilibili.com/" if platform == "bilibili" else "https://www.google.com/",
            },
        }
        if download:
            opts["format"] = "best"
        return opts

    def extract_video_info(self, url: str) -> VideoInfo:
        platform = self.detect_platform(url)
        logger.info(f"解析视频: {url}, 平台: {platform}")

        ydl_opts = self._build_ydl_opts(download=False, platform=platform)

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                logger.info("开始提取视频信息...")
                info = ydl.extract_info(url, download=False)
                if "entries" in info:
                    info = info["entries"][0]
                logger.info(f"提取成功: {info.get('title', '未知')}")
        except Exception as e:
            logger.error(f"yt-dlp 提取失败: {e}")
            raise

        formats = []
        audio_formats = []
        video_formats = []

        for fmt in info.get("formats", []):
            if not fmt.get("format_id"):
                continue

            vcodec = fmt.get("vcodec")
            acodec = fmt.get("acodec")

            is_video_only = vcodec and vcodec != "none" and (not acodec or acodec == "none")
            is_audio_only = (not vcodec or vcodec == "none") and acodec and acodec != "none"

            video_format = VideoFormat(
                format_id=fmt.get("format_id", ""),
                format_note=fmt.get("format_note"),
                ext=fmt.get("ext"),
                resolution=fmt.get("resolution"),
                fps=fmt.get("fps"),
                filesize=fmt.get("filesize") or fmt.get("filesize_approx"),
                vcodec=vcodec,
                acodec=acodec,
                is_video_only=is_video_only,
                is_audio_only=is_audio_only,
            )

            formats.append(video_format)

            if is_audio_only:
                audio_formats.append(video_format)
            elif is_video_only or (vcodec and vcodec != "none"):
                video_formats.append(video_format)

        logger.info(f"找到 {len(formats)} 个格式, 视频: {len(video_formats)}, 音频: {len(audio_formats)}")

        audio_formats.sort(key=lambda x: x.filesize or 0, reverse=True)
        video_formats.sort(
            key=lambda x: (
                int(x.resolution.split("x")[1]) if x.resolution and "x" in x.resolution else 0,
                x.fps or 0,
                x.filesize or 0,
            ),
            reverse=True,
        )

        best_video = video_formats[0] if video_formats else None
        best_audio = audio_formats[0] if audio_formats else None

        return VideoInfo(
            title=info.get("title", "未知标题"),
            description=info.get("description", ""),
            thumbnail=info.get("thumbnail", ""),
            duration=int(info.get("duration", 0)),
            uploader=info.get("uploader", info.get("channel", "")),
            webpage_url=info.get("webpage_url", url),
            formats=formats,
            platform=platform,
            audio_formats=audio_formats,
            video_formats=video_formats,
            best_video=best_video,
            best_audio=best_audio,
        )

    async def extract_video_info_async(self, url: str) -> VideoInfo:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.extract_video_info, url)

    def download_video(
        self,
        url: str,
        title: str,
        format_id: str = None,
        audio_only: bool = False,
        filename: str = None,
    ) -> DownloadTask:
        task_id = str(uuid.uuid4())[:8]
        safe_title = re.sub(r'[\\/*?:"<>|]', "_", title)
        outtmpl = os.path.join(
            self.download_dir, f"{safe_title}_{task_id}.%(ext)s"
        )

        ydl_opts = self._build_ydl_opts(download=True, outtmpl=outtmpl)

        if audio_only:
            ydl_opts["format"] = "bestaudio/best"
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ]
        elif format_id:
            ydl_opts["format"] = format_id

        def progress_hook(d):
            if d["status"] == "downloading":
                downloaded = d.get("downloaded_bytes", 0)
                total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                if total > 0:
                    self._tasks[task_id].progress = int(downloaded / total * 100)
            elif d["status"] == "finished":
                self._tasks[task_id].progress = 100
                self._tasks[task_id].status = "completed"
                self._tasks[task_id].file_path = d.get("filepath", "")

        ydl_opts["progress_hooks"] = [progress_hook]

        task = DownloadTask(task_id=task_id, title=title, status="downloading")
        self._tasks[task_id] = task

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
        except Exception as e:
            task.status = "error"
            task.error = str(e)

        if task.status == "downloading":
            task.status = "completed"
            task.progress = 100

        return task

    async def download_video_async(
        self,
        url: str,
        title: str,
        format_id: str = None,
        audio_only: bool = False,
    ) -> DownloadTask:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self.download_video, url, title, format_id, audio_only
        )

    def get_task(self, task_id: str) -> Optional[DownloadTask]:
        return self._tasks.get(task_id)

    def batch_download(self, items: List[dict]) -> List[DownloadTask]:
        tasks = []
        for item in items:
            task = self.download_video(
                url=item["url"],
                title=item.get("title", "未命名"),
                format_id=item.get("format_id"),
                audio_only=item.get("audio_only", False),
            )
            tasks.append(task)
        return tasks
