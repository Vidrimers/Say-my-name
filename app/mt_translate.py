"""Translation: API (DeepL/MiMo/OpenAI) or local MT models. Lazy load."""

from __future__ import annotations

import gc
import json
import threading

_model_lock = threading.Lock()
_local_model = None  # (model, tokenizer, repo_id)


def _unload_local() -> None:
    global _local_model
    with _model_lock:
        _local_model = None
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        gc.collect()
    except Exception:
        pass




def _clean_translated(text: str) -> str:
    """Strip language tags at start/end: 'en! text', 'text en'."""
    import re

    s = (text or "").strip()
    lang = r"(?:[a-z]{2,3}_[A-Za-z]{2,8}|[a-z]{2}|auto)"

    # leading: 'en. text', 'en text', 'en! text'
    for _ in range(4):
        s2 = re.sub(
            rf"^{lang}(?:\s*[.:!]|\s+)",
            "",
            s,
            count=1,
            flags=re.IGNORECASE,
        )
        if s2 == s:
            break
        s = s2.strip()

    # trailing: 'text en', 'text. en'
    s = re.sub(rf"(?:\s|[.:!])+{lang}$", "", s, flags=re.IGNORECASE).strip()
    return s


def _cloudflare_mt(text: str, cfg: dict, lang: str) -> str:
    """Cloudflare Workers AI m2m100 — shared BYOK credentials with ASR."""
    import urllib.request

    account = (cfg.get("cf_account_id") or "").strip()
    key = (cfg.get("cf_api_key") or "").strip()
    if not account or not key:
        raise RuntimeError("No API key")
    tgt = lang if lang not in ("", "auto") else "en"
    src = _state_src_lang() or "ru"
    if src == tgt:
        return text
    model = (cfg.get("tr_model") or "").strip()
    if not model.startswith("@cf/"):
        model = "@cf/meta/m2m100-1.2b"
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}",
        data=json.dumps({"text": text, "source_lang": src, "target_lang": tgt}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.loads(r.read().decode())
    res = j.get("result", j) if isinstance(j, dict) else j
    if isinstance(res, str):
        return res.strip()
    return str(res.get("translated_text") or res.get("text") or "").strip()


def translate_api(text: str, cfg: dict) -> str:
    provider = cfg.get("tr_provider", "mimo")
    key = (cfg.get("tr_api_key") or "").strip()
    lang = cfg.get("tr_lang_to", "auto")
    if not text.strip():
        return text

    if provider == "cloudflare":
        return _cloudflare_mt(text, cfg, lang)

    if not key:
        raise RuntimeError("No API key")

    import urllib.request

    if provider == "deepl":
        import urllib.parse

        data = urllib.parse.urlencode(
            {
                "text": text,
                "target_lang": "EN-US" if lang == "en" else ("RU" if lang == "ru" else "EN-US"),
            }
        ).encode()
        req = urllib.request.Request(
            "https://api-free.deepl.com/v2/translate",
            data=data,
            headers={
                "Authorization": f"DeepL-Auth-Key {key}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            j = json.loads(r.read().decode())
        return j["translations"][0]["text"]

    # MiMo / OpenAI-compatible chat
    if provider == "mimo":
        url = "https://api.xiaomimimo.com/v1/chat/completions"
        model = "mimo-v2.6-flash"
    else:
        url = cfg.get("tr_base_url") or "https://api.openai.com/v1/chat/completions"
        model = cfg.get("tr_model") or "gpt-4o-mini"

    tgt = {"en": "English", "ru": "Russian", "auto": "the same language"}.get(lang, "the same language")
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": f"Translate the user text to {tgt}. Reply with only the translation.",
            },
            {"role": "user", "content": text},
        ],
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.loads(r.read().decode())
    return j["choices"][0]["message"]["content"].strip()


def _load_local(cfg: dict):
    global _local_model
    with _model_lock:
        if _local_model is not None:
            return _local_model
        # also stop any half-built instance
        mid = cfg.get("tr_local_model", "opus-mt-en-ru")
        m = next(
            (
                x
                for x in __import__("mt_models").MT_MODELS
                if x["id"] == mid
            ),
            None,
        )
        if not m:
            raise RuntimeError("Unknown MT model")
        repo = m["repo"]
        device = cfg.get("tr_device", "auto")
        try:
            import torch

            if device == "auto":
                device = "cuda" if torch.cuda.is_available() else "cpu"
            dtype = torch.float16 if device == "cuda" else torch.int8
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            tok = AutoTokenizer.from_pretrained(repo)
            model = AutoModelForSeq2SeqLM.from_pretrained(
                repo,
                torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            )
            if device == "cuda":
                model = model.to("cuda")
            model.eval()
        except Exception as e:
            raise RuntimeError(f"Load failed: {e}")
        _local_model = (model, tok, repo, device)
        return _local_model


_src_lang_override = None


def set_source_language(lang) -> None:
    """Whisper-detected language used as translation source."""
    global _src_lang_override
    _src_lang_override = lang


def _state_src_lang():
    return _src_lang_override


def translate_local(text: str, cfg: dict) -> str:
    if not text.strip():
        return text
    mid = cfg.get("tr_local_model", "opus-mt-en-ru")
    try:
        import mt_models

        if not mt_models.is_downloaded(mid):
            raise RuntimeError("NOT_DOWNLOADED")
    except RuntimeError:
        raise
    except Exception:
        pass
    try:
        import torch  # noqa: F401
    except ImportError:
        raise RuntimeError("NO_TORCH")

    model, tok, repo, device = _load_local(cfg)
    lang = cfg.get("tr_lang_to", "auto")

    def gen(src_lang=None, tgt_token=None, **kw):
        if src_lang:
            tok.src_lang = src_lang
        inputs = tok(text, return_tensors="pt", truncation=True, max_length=512)
        if device == "cuda":
            inputs = {k: v.to(model.device) for k, v in inputs.items()}
        kw.setdefault("max_new_tokens", 400)
        if tgt_token is not None:
            kw["forced_bos_token_id"] = tgt_token
        out = model.generate(**inputs, **kw)
        return tok.decode(out[0], skip_special_tokens=True).strip()

    try:
        import tr_langs as _tl

        if "nllb" in repo:
            tgt_short = lang if lang != "auto" else "en"
            tgt = _tl.nllb_code(tgt_short)
            src_short = _state_src_lang() or "ru"
            src = _tl.nllb_code(src_short)
            if src == tgt:
                # same language -> no translate needed
                return text
            tok.src_lang = src
            tgt_id = tok.convert_tokens_to_ids(tgt)
            return gen(src_lang=src, tgt_token=tgt_id)

        if "m2m100" in repo:
            tgt_short = lang if lang != "auto" else "en"
            tgt = _tl.m2m_code(tgt_short)
            src_short = _state_src_lang() or "ru"
            src = _tl.m2m_code(src_short)
            if src == tgt:
                return text
            tok.src_lang = src
            tgt_id = tok.convert_tokens_to_ids(tgt)
            return gen(src_lang=src, tgt_token=tgt_id)

        # opus-mt pair models: target is fixed by the pair
        if "en-ru" in repo:
            src, tgt = "en", "ru"
        elif "ru-en" in repo:
            src, tgt = "ru", "en"
        elif "mul-en" in repo:
            return gen()
        else:
            src, tgt = ("en", "ru") if lang == "ru" else ("ru", "en")
        tgt_id = tok.convert_tokens_to_ids(tgt)
        return gen(tgt_token=tgt_id)

    except Exception as e:
        raise RuntimeError(f"Translate failed: {e}")


def translate(text: str, cfg: dict) -> str:
    """Translate if enabled. Unloads local model unless keep_model."""
    if not cfg.get("tr_enable"):
        return text
    mode = cfg.get("tr_mode", "api")
    if mode == "local":
        result = translate_local(text, cfg)
        if not cfg.get("tr_keep_model"):
            _unload_local()
        return _clean_translated(result)
    return _clean_translated(translate_api(text, cfg))
