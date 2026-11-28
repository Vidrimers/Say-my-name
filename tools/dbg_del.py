from pathlib import Path

t = Path(r"X:/Programs/AI/say-my-name/app/asr_ui.py").read_text(encoding="utf-8")
i = t.find("    def _delete_model(self)")
print("==== _delete_model ====")
print(t[i : i + 500])
print("\n==== _refresh_model_status ====")
i = t.find("    def _refresh_model_status")
print(t[i : i + 1400])
