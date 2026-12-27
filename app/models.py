"""Download the local SenseVoice model used for speech recognition."""

from __future__ import annotations

import tarfile
from pathlib import Path

import httpx

from app.paths import MODELS_DIR, ensure_dirs
from app.voice import find_sensevoice_files

SENSEVOICE_URLS = [
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2",
    "https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/resolve/main/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2",
]


def download_models() -> int:
    """Fetch SenseVoice into models/sensevoice. Return 0 on success."""
    ensure_dirs()
    if find_sensevoice_files(MODELS_DIR) is not None:
        print(f"语音识别模型已就绪：{MODELS_DIR}", flush=True)
        return 0
    print("正在下载语音识别模型，请保持联网……", flush=True)
    if _download_sensevoice(MODELS_DIR):
        return 0
    print("语音模型下载失败。仍可打字使用。稍后可再运行安装。")
    return 1


def _download_sensevoice(dest: Path) -> bool:
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "sensevoice.tar.bz2"
    last_error = ""
    for url in SENSEVOICE_URLS:
        print(f"  尝试 {url}", flush=True)
        try:
            with httpx.Client(follow_redirects=True, timeout=180.0) as client:
                with client.stream("GET", url) as response:
                    response.raise_for_status()
                    with archive.open("wb") as handle:
                        total = 0
                        last_print = 0
                        for chunk in response.iter_bytes(1024 * 64):
                            handle.write(chunk)
                            total += len(chunk)
                            if total - last_print >= 10 * 1024 * 1024:
                                print(f"  已下载 {total / 1024 / 1024:.0f} MB", flush=True)
                                last_print = total
            last_error = ""
            break
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
            print(f"  失败：{exc}")
            archive.unlink(missing_ok=True)
    if last_error and not archive.is_file():
        return False
    try:
        with tarfile.open(archive, "r:bz2") as tar:
            try:
                tar.extractall(dest, filter="data")
            except TypeError:
                tar.extractall(dest)
    except Exception as exc:  # noqa: BLE001
        print(f"  解压失败：{exc}")
        return False
    finally:
        archive.unlink(missing_ok=True)
    found = find_sensevoice_files(dest)
    if found is None:
        print("  解压后没有找到模型文件")
        return False
    print(f"  语音识别已就绪：{found[0]}")
    return True
