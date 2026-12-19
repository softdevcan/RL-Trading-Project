"""Kurulum denetimi (Faz 12 C0 / U2): scripts/check_install.py. Ag yok, hicbir sey kurmaz.

    python tests/test_check_install.py
"""

from __future__ import annotations

import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_install as ci  # noqa: E402

FAILED: list[str] = []
PASSED: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    (PASSED if ok else FAILED).append(name)
    print(f"  [{'OK' if ok else 'FAIL'}]   {name} {'' if ok else detail}")


reqs = {f: ci.read_requirements(os.path.join(ROOT, f)) for f in ci.CRITICAL}
names = {r.name.lower() for r in reqs["requirements.txt"]}

print("\n1) Gereksinim dosyalari okunuyor")
check("iki dosya da okunur, U2'nin bes paketi listede",
      len(reqs["requirements-marl.txt"]) == 6
      and {"python-multipart", "arch", "statsmodels", "rliable", "pyarrow"} <= names, str(sorted(names))[:200])

print("\n2) U2 senaryosu: bes paket eksik")
pinned = {r.name: next(iter(r.specifier)).version for r in reqs["requirements.txt"]}
missing = {"python-multipart", "arch", "statsmodels", "rliable", "pyarrow"}
e, w, ok = ci.compare(reqs["requirements.txt"], lambda n: None if n in missing else pinned[n])
check("besi de HATA, gerisi uyumlu", {x.split(":")[0] for x in e} == missing and not w and ok == len(pinned) - 5,
      f"{e} {w}")

print("\n3) Surum farki ve istege bagli paket UYARI'dir")
e, w, _ = ci.compare(reqs["requirements.txt"],
                     lambda n: None if n == "black" else "2.6.0+cu124" if n == "torch" else pinned[n])
check("torch CUDA derlemesi + eksik black -> 0 hata, 2 uyari", not e and len(w) == 2, f"{e} {w}")
marl_torch = [r for r in reqs["requirements-marl.txt"] if r.name == "torch"]
check("yerel surum etiketi (+cu124) uyumlu sayilir", ci.compare(marl_torch, lambda n: "2.6.0+cu124")[2] == 1)

print("\n4) Acilmayan modul yakalanir")
check("olmayan modul HATA", len(ci.import_errors(["json", "boyle_bir_modul_yok"])) == 1)

print("\n5) OPTIONAL listesi dogru: uretim kodu bu paketleri `try` disinda ice aktarmiyor")
MODULES = {"black": "black", "flake8": "flake8", "email-validator": "email_validator", "nvidia-ml-py": "pynvml"}
check("her OPTIONAL paketin modul adi burada", set(MODULES) == set(ci.OPTIONAL))
hits, guarded = [], []
for top in ("app", "dashboard", "data", "env", "evaluation", "hyperparameter_optimization", "marl", "prediction"):
    for folder, _, files in os.walk(os.path.join(ROOT, top)):
        for name in (f for f in files if f.endswith(".py")):
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            in_try = {id(n) for t in ast.walk(tree) if isinstance(t, ast.Try) for b in t.body for n in ast.walk(b)}
            for node in ast.walk(tree):
                mods = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
                (guarded if id(node) in in_try else hits).extend(
                    (os.path.relpath(path, ROOT), m) for m in mods if m.split(".")[0] in MODULES.values())
check("korumasiz ice aktarma yok; tarama korumali olani (pynvml) goruyor", not hits and guarded, f"{hits} {guarded}")

print(f"\n  Gecen: {len(PASSED)}   Kalan: {len(FAILED)}")
sys.exit(1 if FAILED else 0)
