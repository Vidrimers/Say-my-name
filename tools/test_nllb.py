import sys
sys.path.insert(0, r"X:/Programs/AI/say-my-name/app")
import traceback

import mt_translate, mt_models

print("size", mt_models.model_size_label("nllb-200-distilled-600M"))
print("is_dl", mt_models.is_downloaded("nllb-200-distilled-600M"))

cfg = {
    "tr_enable": True,
    "tr_mode": "local",
    "tr_local_model": "nllb-200-distilled-600M",
    "tr_device": "cpu",
    "tr_lang_to": "en",
    "tr_keep_model": True,
}
try:
    print("EN:", mt_translate.translate("Ты сказал, что ты шаришь в этой теме.", cfg))
except Exception:
    traceback.print_exc()

cfg2 = dict(cfg, tr_lang_to="ru")
try:
    print("RU:", mt_translate.translate("You said you know this topic.", cfg2))
except Exception:
    traceback.print_exc()
