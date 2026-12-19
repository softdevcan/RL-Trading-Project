"""Kurulum denetimi (Faz 12 C0 / U2): kurulu paketler requirements dosyasiyla uyusuyor mu, kritik moduller aciliyor mu?

    python scripts/check_install.py            # bu ortam (venv) + varsa venv-marl
    python scripts/check_install.py --only-this

Hicbir sey kurmaz, hicbir dosyaya yazmaz. Cikis kodu: 0 = calisir (UYARI olabilir), 1 = eksik paket ya da acilmayan modul.
Paketi kurulu olmayan satir HATA'dir; yalniz OPTIONAL'dakiler UYARI. Surum farki UYARI'dir (calisip calismadigini
"kritik moduller" adimi soyler).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from importlib import metadata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Uretim kodunun korumasiz ice aktarmadigi paketler: eksikligi sistemi durdurmaz (tests/test_check_install.py denetler).
OPTIONAL = {
    "black": "bicimlendirme araci",
    "flake8": "stil denetimi araci",
    "email-validator": "kodda ice aktarilmiyor",
    "nvidia-ml-py": "yalniz elle kosulan GPU izleme araci kullanir, onsuz da calisir",
}

# Dagitim adi degil MODUL adi. multipart: /login formu onsuz 500 verir ve kodda dogrudan ice aktarilmaz (U2).
CRITICAL = {
    "requirements.txt": [
        "fastapi", "uvicorn", "multipart", "sqlalchemy", "jwt", "bcrypt", "pydantic_settings", "dash",
        "dash_bootstrap_components", "numpy", "pandas", "pandas_ta", "scipy", "sklearn", "torch", "gymnasium",
        "stable_baselines3", "optuna", "xgboost", "lightgbm", "catboost", "yfinance", "evds", "borsapy",
        "arch", "statsmodels", "rliable", "pyarrow",
    ],
    "requirements-marl.txt": ["torch", "torchrl", "tensordict", "benchmarl", "pettingzoo"],
}


def read_requirements(path: str) -> list:
    """Dosyadaki gereksinimler (packaging.Requirement); yorumlar ve `--secenek` satirlari atlanir."""
    from packaging.requirements import Requirement
    out = []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.split("#", 1)[0].strip()
            if line and not line.startswith("-"):
                req = Requirement(line)
                if req.marker is None or req.marker.evaluate():
                    out.append(req)
    return out


def compare(reqs: list, installed) -> tuple[list[str], list[str], int]:
    """(hatalar, uyarilar, uyumlu sayisi). `installed(ad)` kurulu surumu ya da None dondurur."""
    errors, warnings, ok = [], [], 0
    for req in reqs:
        version = installed(req.name)
        if version is None:
            reason = OPTIONAL.get(req.name.lower())
            (warnings if reason else errors).append(
                f"{req.name}: kurulu degil (istenen {req.specifier or 'herhangi'}){f'; {reason}' if reason else ''}")
        elif not req.specifier.contains(version, prereleases=True):
            warnings.append(f"{req.name}: kurulu {version}, istenen {req.specifier}")
        else:
            ok += 1
    return errors, warnings, ok


def installed_version(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def import_errors(modules: list[str]) -> list[str]:
    import importlib
    out = []
    for name in modules:
        try:
            importlib.import_module(name)
        except Exception as exc:   # bozuk DLL ImportError disinda da patlayabilir
            out.append(f"{name}: acilmadi ({type(exc).__name__}: {str(exc).splitlines()[0] if str(exc) else ''})")
    return out


def check_this(req_file: str) -> int:
    """Calisan Python'u bir gereksinim dosyasina gore denetler ve raporu basar."""
    print(f"\n== {req_file}  <->  {sys.prefix}  (Python {sys.version.split()[0]})")
    try:
        reqs = read_requirements(os.path.join(ROOT, req_file))
    except ModuleNotFoundError:
        print("  HATA   packaging kurulu degil: bu ortama hic kurulum yapilmamis gorunuyor")
        errors = ["packaging"]
    else:
        errors, warnings, ok = compare(reqs, installed_version)
        errors += import_errors(CRITICAL[req_file])
        for text in errors:
            print(f"  HATA   {text}")
        for text in warnings:
            print(f"  UYARI  {text}")
        print(f"  {ok}/{len(reqs)} paket uyumlu, {len(CRITICAL[req_file])} kritik modul denendi, "
              f"{len(errors)} hata, {len(warnings)} uyari")
    if errors:
        print(f"  Kurmak icin (bu ortamda): python -m pip install -r {req_file}"
              "   (GPU'lu makinede once dosyadaki torch notunu oku)")
    return 1 if errors else 0


def marl_python(root: str = ROOT) -> str | None:
    for rel in (("Scripts", "python.exe"), ("bin", "python")):
        path = os.path.join(root, "venv-marl", *rel)
        if os.path.exists(path):
            return path
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Kurulu paketler <-> requirements denetimi")
    ap.add_argument("--file", default="requirements.txt", choices=sorted(CRITICAL), help="bu ortamin dosyasi")
    ap.add_argument("--only-this", action="store_true", help="venv-marl'a bakma")
    args = ap.parse_args()

    code = check_this(args.file)
    if not args.only_this and args.file == "requirements.txt":
        other = marl_python()
        if other is None:
            print("\n== venv-marl yok: atlandi (yalniz MARL egitimi icin gerekir)")
        else:
            sys.stdout.flush()
            code |= subprocess.run([other, os.path.abspath(__file__), "--file", "requirements-marl.txt"],
                                   cwd=ROOT).returncode
    if args.file == "requirements.txt":
        print("\nSONUC: " + ("kurulumda EKSIK var" if code else "calisir durumda"))
    return 1 if code else 0


if __name__ == "__main__":
    raise SystemExit(main())
