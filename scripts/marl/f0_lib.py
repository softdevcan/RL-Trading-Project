"""Faz 12 F0 (egitimsiz politika referansi): saf hesaplar. numpy + marl.selection; torch/BenchMARL YOK.

Ana venv'de test edilir (`tests/test_f0_lib.py`); olcum betigi `scripts/marl/f0_untrained_reference.py` (venv-marl) bunu
cagirir. Kaynak: sistem denetimi ikinci tur §9 (`audit_init_policy.py`, yalniz denetim dalinda) — burada genisletildi:
egitim penceresi de, agirlik metrikleri, test penceresi bekcisi (plan phase-12-plan.md §4 F pencere kurallari).

PENCERE KURALI: yalniz 'train' ve 'val' okunur. Test satirlariyla kesisen her pencere `WindowGuardError` ile reddedilir
(M8 §6.8: secilmemis kontrol noktasi test penceresinde okunmaz; denetim §9 da yalniz dogrulamayi okudu).
"""

from __future__ import annotations

import numpy as np

ALLOWED_WINDOWS = ("train", "val")
C1 = 0.001  # tek yon 10 bps (M8 §1: 20 bps gidis-donus)


class WindowGuardError(ValueError):
    """Test penceresine dokunan okuma istegi."""


def window_rows(name: str, train_rows: tuple[int, int], val_rows: tuple[int, int],
                test_rows: tuple[int, int] | None) -> tuple[int, int]:
    """Okunacak satir araligini dondurur; test penceresine dokunursa reddeder.

    train_rows: meta['task_cfg'] (start_row, end_row), val_rows / test_rows: fold_eval['rows'].
    test_rows bilinmiyorsa (None) okuma YAPILMAZ: bekci kanitsiz gecmez.
    """
    if name not in ALLOWED_WINDOWS:
        raise WindowGuardError(f"pencere '{name}' yasak; yalniz {ALLOWED_WINDOWS}")
    if test_rows is None:
        raise WindowGuardError("test satirlari bilinmiyor; bekci kanitsiz gecmez")
    ts, te = (int(x) for x in test_rows)
    vs, ve = (int(x) for x in val_rows)
    rs, re_ = (int(x) for x in (train_rows if name == "train" else val_rows))
    if not rs < re_:
        raise WindowGuardError(f"bos ya da ters pencere {name}: {rs}..{re_}")
    if name == "train" and re_ > vs:
        raise WindowGuardError(f"egitim penceresi dogrulamaya tasiyor: {rs}..{re_} > {vs}")
    if re_ > ts and rs < te:
        raise WindowGuardError(f"{name} penceresi {rs}..{re_} test {ts}..{te} ile kesisiyor")
    return rs, re_


def weight_metrics(W) -> dict:
    """Gunluk agirlik matrisi W (T x (N+1), 0. sutun nakit) icin ortalama etkin hisse sayisi, 1/N'e uzaklik, nakit.

    etkin hisse sayisi = (sum w_i)^2 / sum w_i^2 (yalniz hisseler; nakit disi), hisse yoksa 0.
    1/N'e uzaklik = 0.5 * ||w - e||_1, e = (0, 1/N, ..., 1/N); 0 = tam 1/N, 1 = tamamen nakit ya da tek hisse uca yakin.
    """
    W = np.asarray(W, dtype=float)
    if W.ndim != 2 or W.shape[1] < 2:
        raise ValueError("W (T x (N+1)) bekleniyor")
    stocks = W[:, 1:]
    N = stocks.shape[1]
    s = stocks.sum(axis=1)
    sq = (stocks ** 2).sum(axis=1)
    eff = np.where(sq > 0, s ** 2 / np.where(sq > 0, sq, 1.0), 0.0)
    e = np.zeros(W.shape[1])
    e[1:] = 1.0 / N
    dist = 0.5 * np.abs(W - e).sum(axis=1)
    return {"eff_n": float(eff.mean()), "dist_1n": float(dist.mean()), "cash": float(W[:, 0].mean()), "n_assets": int(N)}


def score_series(R, X, turnover) -> dict:
    """Maliyet sonrasi (20 bps) ve maliyetsiz fazla getiri Sharpe'i + ortalama devir.

    R: maliyet sonrasi gunluk getiri, X: fazla getiri (R - rf), turnover: gunluk devir. Maliyetsiz getiri
    R0 = (1 + R) / (1 - C1 * tau) - 1 (agirlik yolu maliyetten bagimsiz; M8 §6 D4 ile ayni donusum).
    """
    from marl.selection import excess_sharpe

    R, X, tau = (np.asarray(v, dtype=float) for v in (R, X, turnover))
    rf = R - X
    R0 = (1 + R) / (1 - C1 * tau) - 1
    sr = excess_sharpe(R, rf=rf)
    sr0 = excess_sharpe(R0, rf=rf)
    return {"sr": None if sr is None else float(sr), "sr_0bps": None if sr0 is None else float(sr0),
            "turnover": float(tau[1:].mean()) if tau.size > 1 else float("nan"), "n_days": int(R.size)}


def paired(x) -> dict:
    """Tohum basina esli fark ozeti: ortalama, tohum SE'si, pozitif sayisi, isaret cevirme p'si (20.000 tekrar)."""
    x = np.asarray([v for v in x if v is not None and np.isfinite(v)], dtype=float)
    if x.size < 2:
        return {"mean": float(x.mean()) if x.size else None, "se_seed": None, "n_pos": int((x > 0).sum()), "n": int(x.size),
                "p_signflip": None}
    rng = np.random.default_rng(0)
    null = np.abs((rng.choice([-1.0, 1.0], size=(20000, x.size)) * x).mean(axis=1))
    return {"mean": float(x.mean()), "se_seed": float(x.std(ddof=1) / np.sqrt(x.size)), "n_pos": int((x > 0).sum()),
            "n": int(x.size), "p_signflip": float((1 + (null >= abs(x.mean()) - 1e-15).sum()) / 20001)}


CONTRASTS = {"H1": ("M-none", "S-esm"), "H2": ("M-none", "S-agr"), "H3": ("M-gat", "M-self"), "NK": ("M-none", "null")}


def aggregate(recs: list[dict]) -> dict:
    """Politika kayitlarini (kat, kol, tohum) kat x kol ozetine ve egitimsiz kol farklarina indirger.

    Kayit bicimi: {'fold','arm','seed','points': {'init'|'selected'|'final': {'train'|'val': {sr, sr_0bps, turnover,
    eff_n, dist_1n, cash}}}}. Egitim etkisi `final - init` ile okunur (secilen = 10 noktanin en iyisi, yukari yanli).
    """
    out: dict = {"folds": {}}
    folds = sorted({r["fold"] for r in recs})
    for f in folds:
        fr = [r for r in recs if r["fold"] == f]
        arms = sorted({r["arm"] for r in fr})
        fold_out: dict = {"arms": {}, "untrained_contrasts": {}}
        for a in arms:
            ar = sorted((r for r in fr if r["arm"] == a), key=lambda r: r["seed"])
            arm_out: dict = {"n_seeds": len(ar)}
            for w in ALLOWED_WINDOWS:
                for pt in ("init", "selected", "final"):
                    vals = [r["points"].get(pt, {}).get(w) for r in ar]
                    vals = [v for v in vals if v]
                    if not vals:
                        continue
                    for m in ("sr", "sr_0bps", "turnover", "eff_n", "dist_1n", "cash"):
                        xs = [v.get(m) for v in vals if v.get(m) is not None]
                        if xs:
                            arm_out[f"{w}.{pt}.{m}"] = float(np.mean(xs))
                for later in ("final", "selected"):
                    d = [(r["points"].get(later, {}).get(w) or {}).get("sr") for r in ar]
                    i = [(r["points"].get("init", {}).get(w) or {}).get("sr") for r in ar]
                    diffs = [a_ - b_ for a_, b_ in zip(d, i) if a_ is not None and b_ is not None]
                    if diffs:
                        arm_out[f"{w}.{later}_minus_init.sr"] = paired(diffs)
            fold_out["arms"][a] = arm_out
        for name, (a, b) in CONTRASTS.items():
            for w in ALLOWED_WINDOWS:
                ra = {r["seed"]: (r["points"].get("init", {}).get(w) or {}).get("sr") for r in fr if r["arm"] == a}
                rb = {r["seed"]: (r["points"].get("init", {}).get(w) or {}).get("sr") for r in fr if r["arm"] == b}
                diffs = [ra[s] - rb[s] for s in sorted(set(ra) & set(rb)) if ra[s] is not None and rb[s] is not None]
                if diffs:
                    fold_out["untrained_contrasts"][f"{name}.{w}"] = paired(diffs)
        out["folds"][str(f)] = fold_out
    return out
