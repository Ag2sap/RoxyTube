"""YouTube extraction policy shared by RoxyTube's yt-dlp and MPV paths."""

from pathlib import Path


def ytdlp_network_arguments():
    """Retry transient YouTube/network failures with bounded exponential backoff."""
    return [
        "--retries", "3",
        "--extractor-retries", "3",
        "--retry-sleep", "http:exp=1:8",
        "--retry-sleep", "extractor:exp=1:4",
    ]


def mpv_ytdl_raw_options(quality, config_file=None, deno_path=None):
    """Build MPV ytdl_hook options without losing commas in extractor arguments."""
    resolution = quality.replace("p", "") if quality != "Auto" else "1080"
    options = [
        "ignore-config=",
        "sub-langs=none",
        f"format-sort=res:{resolution}",
        # Keep yt-dlp's normal clients first, with Android as a compatibility
        # fallback for sessions where YouTube exposes only its combined AVC/AAC
        # format (for example format 18). Brackets protect the comma from mpv's
        # comma-separated ytdl-raw-options parser.
        "extractor-args=[youtube:player_client=default,android]",
        "sleep-requests=1",
        "retries=3",
        "extractor-retries=3",
        "retry-sleep=[http:exp=1:8]",
    ]
    if config_file and Path(config_file).is_file():
        options.append(f"config-locations={config_file}")
    if deno_path and Path(deno_path).is_file():
        options.append(f"js-runtimes=deno:{deno_path}")
    return ",".join(options)


def is_youtube_rate_limited(stderr):
    """Recognize terminal 429 errors, not webpage warnings followed by success."""
    message = str(stderr or "").lower()
    lines = message.splitlines() or [message]
    return any(
        ("429" in line or "too many requests" in line or "rate limit" in line or "ratelimit" in line)
        and "warning" not in line
        and ("error" in line or "blocked" in line)
        for line in lines
    )


def youtube_playback_error_hint(stderr):
    """Return a useful user-facing explanation for known YouTube extraction failures."""
    message = str(stderr or "").lower()
    if is_youtube_rate_limited(message):
        return (
            "YouTube sedang membatasi permintaan (HTTP 429). "
            "RoxyTube tidak menurunkan resolusi untuk kesalahan ini. "
            "Tunggu sebentar sebelum mencoba lagi."
        )
    if "sabr" in message or "missing a url" in message:
        return (
            "YouTube sedang menyajikan stream melalui SABR atau format tanpa URL langsung. "
            "RoxyTube sudah mencoba klien alternatif; coba lagi beberapa saat."
        )
    if "requested format is not available" in message or "no video formats found" in message:
        return (
            "Format H.264 yang kompatibel tidak tersedia dari YouTube untuk video ini. "
            "Coba kualitas Auto atau video lain."
        )
    return ""
