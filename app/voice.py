"""Chinese/English speech: local SenseVoice plus Edge or Windows TTS."""

from __future__ import annotations

import asyncio
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from app.paths import MODELS_DIR

SAMPLE_RATE = 16000
_SENSEVOICE_TAG = re.compile(r"<\|[^|>]*\|>")


def find_sensevoice_files(model_dir: Path) -> tuple[Path, Path] | None:
    """Locate SenseVoice onnx and tokens under model_dir."""
    if not model_dir.exists():
        return None
    for name in ("model.int8.onnx", "model.onnx"):
        for model in model_dir.rglob(name):
            tokens = model.parent / "tokens.txt"
            if tokens.is_file():
                return model, tokens
    return None


def strip_sensevoice_tags(text: str) -> str:
    """Remove SenseVoice tags such as <|zh|>."""
    cleaned = _SENSEVOICE_TAG.sub("", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()


def _apply_edge_tts_host_patch() -> None:
    """Use the current Edge synthesis host."""
    try:
        import edge_tts.communicate as communicate
        from edge_tts.constants import TRUSTED_CLIENT_TOKEN
    except Exception:
        return
    new_wss = (
        "wss://api.msedgeservices.com/tts/cognitiveservices/websocket/v1"
        f"?Ocp-Apim-Subscription-Key={TRUSTED_CLIENT_TOKEN}"
    )
    if getattr(communicate, "WSS_URL", "") != new_wss:
        communicate.WSS_URL = new_wss


class Voice:
    """Microphone listener and speaker. Falls back to text when hardware is missing."""

    def __init__(self, cfg: dict[str, Any], *, enable_stt: bool = True) -> None:
        self.cfg = cfg
        self.enable_stt = enable_stt
        self.stt_ready = False
        self.tts_ready = False
        self._recognizer: Any = None
        self._input_device: int | None = None

    def start(self) -> None:
        """Load microphone, recognizer and TTS if possible."""
        try:
            import sounddevice as sd

            devices = sd.query_devices()
            default_in = sd.default.device[0] if sd.default.device else None
            self._input_device = _pick_mic(devices, default_in)
        except Exception:
            self._input_device = None
        if self.enable_stt:
            self._recognizer = _load_sensevoice(MODELS_DIR)
            self.stt_ready = self._recognizer is not None and self._input_device is not None
        try:
            import edge_tts  # noqa: F401

            _apply_edge_tts_host_patch()
            self.tts_ready = True
        except Exception:
            try:
                import pyttsx3  # noqa: F401

                self.tts_ready = True
            except Exception:
                self.tts_ready = False

    def listen(self, seconds: float = 5.0) -> str:
        """Record a short clip and transcribe it."""
        if not self.stt_ready:
            return ""
        audio = _record(seconds, self._input_device)
        if audio is None or audio.size < SAMPLE_RATE // 4:
            return ""
        return _transcribe(self._recognizer, audio)

    def speak(self, text: str, *, english: bool = False) -> None:
        """Speak text in Chinese or English."""
        cleaned = _for_speech(text)
        if not cleaned:
            return
        voice = (
            self.cfg.get("speak", {}).get("english_voice")
            if english
            else self.cfg.get("speak", {}).get("chinese_voice")
        ) or ("en-US-AnaNeural" if english else "zh-CN-XiaoxiaoNeural")
        if _speak_edge(cleaned, str(voice)):
            return
        _speak_sapi(cleaned)


def looks_like_english_request(text: str) -> bool:
    """True when the child asked to hear or practice English."""
    blob = text or ""
    keys = ("英语", "英文", "用英语", "english", "跟读", "读一遍", "how ", "what ", "where ")
    return any(key in blob.lower() or key in blob for key in keys)


def looks_like_wake(text: str) -> bool:
    """True when the utterance is calling Ale."""
    compact = re.sub(r"[\s，。,.!！？?]", "", text or "").lower()
    return any(token in compact for token in ("你好阿乐", "阿乐", "hellobuddy", "hello buddy"))


def strip_wake(text: str) -> str:
    """Remove the wake name so the rest can be treated as the question."""
    cleaned = text or ""
    for token in ("你好阿乐", "阿乐", "Hello Buddy", "hello buddy", "HelloBuddy"):
        cleaned = cleaned.replace(token, " ")
    return re.sub(r"\s+", " ", cleaned).strip(" ，,。")


def _pick_mic(devices: Any, default_in: Any) -> int | None:
    ranked: list[tuple[int, int]] = []
    for index, item in enumerate(devices):
        if int(item.get("max_input_channels") or 0) < 1:
            continue
        if int(item.get("hostapi") or 0) != 0:
            continue
        name = str(item.get("name") or "").lower()
        if any(token in name for token in ("mapper", "stereo mix", "loopback")):
            continue
        score = 0
        if "麦克风" in name or "microphone" in name or "mic" in name:
            score += 5
        if default_in is not None and index == int(default_in):
            score += 1
        ranked.append((score, index))
    if ranked:
        ranked.sort(key=lambda row: (-row[0], row[1]))
        return ranked[0][1]
    return int(default_in) if default_in is not None else None


def _record(seconds: float, device: int | None) -> np.ndarray | None:
    try:
        import sounddevice as sd
    except Exception:
        return None
    frames = max(int(SAMPLE_RATE * seconds), SAMPLE_RATE)
    kwargs: dict[str, Any] = {"samplerate": SAMPLE_RATE, "channels": 1, "dtype": "float32"}
    if device is not None:
        kwargs["device"] = device
    try:
        audio = sd.rec(frames, **kwargs)
        sd.wait()
    except Exception:
        return None
    return np.squeeze(np.asarray(audio, dtype=np.float32))


def _load_sensevoice(model_dir: Path) -> Any | None:
    found = find_sensevoice_files(model_dir)
    if found is None:
        return None
    try:
        import sherpa_onnx
    except Exception:
        return None
    model_path, tokens_path = found
    kwargs = {
        "model": str(model_path),
        "tokens": str(tokens_path),
        "num_threads": 4,
        "use_itn": True,
        "debug": False,
    }
    try:
        try:
            return sherpa_onnx.OfflineRecognizer.from_sense_voice(**kwargs, language="zh")
        except TypeError:
            return sherpa_onnx.OfflineRecognizer.from_sense_voice(**kwargs)
    except Exception:
        return None


def _transcribe(recognizer: Any, audio: np.ndarray) -> str:
    samples = np.asarray(audio, dtype=np.float32).reshape(-1)
    stream = recognizer.create_stream()
    stream.accept_waveform(SAMPLE_RATE, samples)
    recognizer.decode_stream(stream)
    raw = ""
    result = getattr(stream, "result", None)
    if result is not None:
        raw = str(getattr(result, "text", "") or "")
    return strip_sensevoice_tags(raw)


def _for_speech(text: str) -> str:
    lines = []
    in_fence = False
    for line in (text or "").splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            lines.append(line)
    return " ".join(lines).strip()[:800]


def _speak_edge(text: str, voice: str) -> bool:
    try:
        import edge_tts
    except Exception:
        return False
    _apply_edge_tts_host_patch()
    tmp = Path(tempfile.gettempdir()) / "hellobuddy_tts.mp3"
    try:
        asyncio.run(edge_tts.Communicate(text, voice).save(str(tmp)))
        return _play_mp3(tmp)
    except Exception:
        return False


def _play_mp3(path: Path) -> bool:
    script = (
        "Add-Type -AssemblyName presentationCore; "
        "$p = New-Object System.Windows.Media.MediaPlayer; "
        f"$p.Open([uri]'{path.as_uri()}'); "
        "$p.Play(); "
        "Start-Sleep -Milliseconds 400; "
        "while ($p.NaturalDuration.HasTimeSpan -eq $false) { Start-Sleep -Milliseconds 100 }; "
        "$left = $p.NaturalDuration.TimeSpan.TotalMilliseconds - $p.Position.TotalMilliseconds; "
        "if ($left -gt 0) { Start-Sleep -Milliseconds ([int]$left + 200) }; "
        "$p.Close();"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            check=False,
            timeout=120,
            capture_output=True,
        )
        return True
    except Exception:
        return False


def _speak_sapi(text: str) -> None:
    try:
        import pyttsx3

        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception:
        return
