"""Speech-to-text via cloud APIs (BYOK): Cloudflare Workers AI, OpenAI-compatible.

The user supplies their own credentials; the app never ships keys.
Errors use sentinel prefixes (ASR_NO_KEY / ASR_FAIL) mapped to i18n
messages by the caller.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

CLOUDFLARE_WHISPER = "@cf/openai/whisper"


def transcribe_api(audio: bytes, cfg: dict, content_type: str = "audio/wav") -> str:
    if not audio:
        raise RuntimeError("ASR_FAIL: empty audio")
    provider = cfg.get("asr_provider", "cloudflare")
    if provider == "cloudflare":
        return _cloudflare(audio, cfg, content_type)
    return _openai_compatible(audio, cfg, content_type)


def _cloudflare(audio: bytes, cfg: dict, content_type: str) -> str:
    account = (cfg.get("cf_account_id") or "").strip()
    token = (cfg.get("cf_api_key") or "").strip()
    if not account or not token:
        raise RuntimeError("ASR_NO_KEY")
    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account}/ai/run/{CLOUDFLARE_WHISPER}"
    )
    req = urllib.request.Request(
        url,
        data=audio,
        headers={"Authorization": f"Bearer {token}", "Content-Type": content_type},
    )
    data = _post(req)
    if isinstance(data, dict):
        if data.get("success") is False:
            raise RuntimeError(f"ASR_FAIL: {data.get('errors') or data.get('messages') or data}")
        res = data.get("result", data)
    else:
        res = data
    if isinstance(res, str):
        return res.strip()
    if isinstance(res, dict):
        return str(res.get("text") or "").strip()
    return ""


def _openai_compatible(audio: bytes, cfg: dict, content_type: str) -> str:
    key = (cfg.get("asr_api_key") or "").strip()
    if not key:
        raise RuntimeError("ASR_NO_KEY")
    base = (cfg.get("asr_base_url") or "https://api.openai.com/v1").strip().rstrip("/")
    model = (cfg.get("asr_model") or "whisper-1").strip()

    boundary = "----saymyname"
    body = b""
    for name, value in (("model", model), ("response_format", "json")):
        body += (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n"
        ).encode()
    body += (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode()
    body += audio + f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        f"{base}/audio/transcriptions",
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    raw = _post(req, raw=True)
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    try:
        return str(json.loads(raw).get("text") or "").strip()
    except Exception:
        return str(raw).strip()


def _post(req: urllib.request.Request, raw: bool = False, timeout: float = 120.0):
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            blob = r.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"ASR_FAIL: HTTP {e.code} {body}") from None
    except Exception as e:
        raise RuntimeError(f"ASR_FAIL: {e}") from None
    if raw:
        return blob
    return json.loads(blob.decode("utf-8", "replace"))
