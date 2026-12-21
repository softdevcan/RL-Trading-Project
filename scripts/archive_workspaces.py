"""Calisma alanlarindaki eski tek ajanli hat dosyalarini arsive tasir (Faz 12 E; K-F12-7, B3 §6.4).

    python scripts/archive_workspaces.py --dry-run          # yalniz ne tasinacagini yazar
    python scripts/archive_workspaces.py --apply            # workspaces/<id>/{models,results,data,logs} -> <id>/_arsiv_faz12/
    python scripts/archive_workspaces.py --undo             # geri tasir (--dry-run ile: yalniz yazar)

Dosya SILINMEZ; sanal portfoyler (`portfolios/`) yerinde kalir. Yalniz bos dizinler kaldirilir. Hedefte ayni adli dizin
varsa o dizine dokunulmaz, satir "CAKISMA" olur ve cikis kodu 1'dir. Tekrar kosmak guvenlidir.
Docker: docker compose exec rltrading python scripts/archive_workspaces.py --dry-run
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.auth.workspace import ARCHIVE_DIR, archived_names  # noqa: E402
from app.core.config import get_settings  # noqa: E402


def measure(path: str) -> tuple[int, int]:
    """(dosya sayisi, bayt)."""
    files = [os.path.join(d, f) for d, _, names in os.walk(path) for f in names]
    return len(files), sum(os.path.getsize(f) for f in files)


def drop_empty(path: str) -> None:
    """Icinde dosya olmayan dizin agacini kaldirir; `os.rmdir` dolu dizinde hata verir."""
    for d, _, _ in os.walk(path, topdown=False):
        os.rmdir(d)


def move(src_root: str, dst_root: str, name: str, write: bool) -> tuple[str, int, int] | None:
    """Tek dizini tasir -> (sonuc, dosya, bayt); kaynak yoksa None."""
    src, dst = os.path.join(src_root, name), os.path.join(dst_root, name)
    if not os.path.isdir(src) or os.path.islink(src):
        return None
    n, size = measure(src)
    if n == 0:
        if write:
            drop_empty(src)
        return "bos", 0, 0
    if os.path.lexists(dst) and (not os.path.isdir(dst) or measure(dst)[0]):
        return "CAKISMA", n, size
    if write:
        if os.path.isdir(dst):
            drop_empty(dst)
        os.makedirs(dst_root, exist_ok=True)
        os.rename(src, dst)                       # ayni disk: tek adimda, yarim kalmaz
        if measure(dst) != (n, size):
            raise RuntimeError(f"tasima sonrasi sayim farkli: {dst}")
    return "tasindi", n, size


def run(root: str, undo: bool, write: bool) -> list[tuple]:
    """Her calisma alani icin [(kimlik, dizin, sonuc, dosya, bayt)]."""
    out = []
    for uid in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        home = os.path.join(root, uid)
        if not os.path.isdir(home) or os.path.islink(home):
            continue
        arch = os.path.join(home, ARCHIVE_DIR)
        a, b = (arch, home) if undo else (home, arch)
        out += [(uid, name, *r) for name in archived_names() if (r := move(a, b, name, write))]
        if undo and write and os.path.isdir(arch) and not os.listdir(arch):
            os.rmdir(arch)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="yalniz yaz, dokunma")
    ap.add_argument("--apply", action="store_true", help="arsive tasi")
    ap.add_argument("--undo", action="store_true", help="arsivden geri tasi")
    a = ap.parse_args()
    if a.apply and (a.undo or a.dry_run) or not (a.apply or a.undo or a.dry_run):
        ap.error("birini secin: --dry-run, --apply, --undo (--undo --dry-run olur)")
    root = get_settings().WORKSPACES_DIR
    rows = run(root, a.undo, not a.dry_run)
    print(f"{'GERI ALMA' if a.undo else 'ARSIVLEME'}{' (deneme, dosyalara dokunulmadi)' if a.dry_run else ''}: {root}")
    for uid, name, res, n, size in rows:
        print(f"  {uid[:8]}  {name:8s} {res:8s} {n:6d} dosya {size / 1e6:9.1f} MB")
    bad = sum(r[2] == "CAKISMA" for r in rows)
    print(f"{len({r[0] for r in rows})} calisma alani, {sum(r[3] for r in rows if r[2] == 'tasindi')} dosya, {bad} cakisma")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
