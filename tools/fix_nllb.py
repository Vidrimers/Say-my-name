from pathlib import Path

root = Path(r"X:/Programs/AI/say-my-name")

# --- mt_translate: fix NLLB target language + thread-safe load ---
p = root / "app/mt_translate.py"
t = p.read_text(encoding="utf-8")

# replace translate_local nllb branch and m2m branch with correct forced_bos
start = t.find("def translate_local(")
end = t.find("def translate(")
if start == -1 or end == -1:
    raise SystemExit(f"bounds {start} {end}")

new = '''def translate_local(text: str, cfg: dict) -> str:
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
        if "nllb" in repo:
            # explicit direction: translate INTO lang (auto -> English)
            if lang == "ru":
                src, tgt = "eng_Latn", "rus_Cyrl"
            else:
                src, tgt = "rus_Cyrl", "eng_Latn"
            tok.src_lang = src
            tgt_id = tok.convert_tokens_to_ids(tgt)
            return gen(src_lang=src, tgt_token=tgt_id)

        if "m2m100" in repo:
            if lang == "ru":
                src, tgt = "en", "ru"
            else:
                src, tgt = "ru", "en"
            tok.src_lang = src
            tgt_id = tok.convert_tokens_to_ids(tgt)
            return gen(src_lang=src, tgt_token=tgt_id)

        # opus-mt pair models
        if "en-ru" in repo:
            src, tgt = "en", "ru"
        elif "ru-en" in repo:
            src, tgt = "ru", "en"
        elif "mul-en" in repo:
            # many -> english
            return gen()
        else:
            src, tgt = ("en", "ru") if lang == "ru" else ("ru", "en")
        tgt_id = tok.convert_tokens_to_ids(tgt)
        return gen(tgt_token=tgt_id)
    except Exception as e:
        raise RuntimeError(f"Translate failed: {e}")


'''
t = t[:start] + new + t[end:]

# make _load_local thread-safe and avoid device_map weirdness
t = t.replace(
    '''def _load_local(cfg: dict):
    global _local_model
    with _model_lock:
        if _local_model is not None:
            return _local_model''',
    '''def _load_local(cfg: dict):
    global _local_model
    with _model_lock:
        if _local_model is not None:
            return _local_model
        # also stop any half-built instance''',
    1,
)

# simpler model load without device_map="auto" (causes accelerate/Thread issues)
t = t.replace(
    '''            tok = AutoTokenizer.from_pretrained(repo)
            model = AutoModelForSeq2SeqLM.from_pretrained(
                repo,
                device_map="auto" if device == "cuda" else None,
                torch_dtype=torch.float16 if device == "cuda" else None,
            )
            if device != "cuda":
                model.eval()''',
    '''            tok = AutoTokenizer.from_pretrained(repo)
            model = AutoModelForSeq2SeqLM.from_pretrained(
                repo,
                torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            )
            if device == "cuda":
                model = model.to("cuda")
            model.eval()''',
    1,
)

p.write_text(t, encoding="utf-8")
import ast
ast.parse(t)
print("nllb direction + no device_map")

# --- size: count only main weights file ---
p = root / "app/mt_models.py"
t = p.read_text(encoding="utf-8")
old = '''def model_size_label(model_id: str) -> str:
    m = get(model_id)
    if not m:
        return ""
    name = m["repo"].replace("/", "--")
    return human_size(folder_size_bytes(hf_cache_dir() / f"models--{name}"))'''
new = '''def model_size_label(model_id: str) -> str:
    """Size of the actual weights file used for inference (not whole cache)."""
    m = get(model_id)
    if not m:
        return ""
    name = m["repo"].replace("/", "--")
    snap = hf_cache_dir() / f"models--{name}" / "snapshots"
    if not snap.is_dir():
        return human_size(0)
    best = 0
    for rev in snap.iterdir():
        if not rev.is_dir():
            continue
        for f in ("model.safetensors", "pytorch_model.bin", "tf_model.h5", "model.bin"):
            fp = rev / f
            if fp.exists():
                best = max(best, fp.stat().st_size)
    return human_size(best) if best else human_size(folder_size_bytes(hf_cache_dir() / f"models--{name}"))'''
if old not in t:
    raise SystemExit("size label not found")
t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")
ast.parse(t)
print("size label fixed")
print("syntax OK")
