"""Faz 12 D2: ileri veri nesilleri (plan `docs/development/phase-12-plan.md` §4 D2). Saf yapilandirma; agir import YOK.

Her nesil bir dondurulmus politika kumesidir: kendi deposu ve gunlugu (`data/marl/forward/<ad>/`), on kayitli ilk
yurutme gunu ve okuma penceresi. M8 ornegi `forward_job`'un bugunku sabitlerini ve yollarini bayt bayt uretir
(`tests/test_marl_forward_m9.py` 1: dondurulmus degerlerle karsilastirma).

Ortak olanlar nesil basina DEGIL, gunluk isin tamamina aittir: ileri panel (M8'in kesinlesmis paneli; sonraki nesiller
SALT okur, ikinci cekim yok), kilit ve tek yazar bekcisi (`forward/m8/.job.lock`, `forward/m8/WRITER`). Sonraki nesiller
(`LATER`) M8 bitip gunlugune yazdiktan SONRA, her biri kendi try blogunda kosar; birinin cokmesi M8'i durdurmaz.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

FORWARD_ROOT = os.path.join('data', 'marl', 'forward')
FROZEN_ROOT = os.path.join('data', 'marl', 'frozen')


@dataclass(frozen=True)
class Generation:
    name: str              # 'm8' | 'm9' (depo dizini)
    label: str             # pano etiketi
    forward_start: str     # on kayitli ilk yurutme gunu; ilk karar satiri ondan onceki son panel satiri
    read_sessions: int     # okuma penceresi (yurutme seansi)
    archives: tuple        # dondurulmus politika arsivleri (git disi, salt okunur)
    prereg: str            # kurali veren belge (koda ustun)
    policy_list: str       # on kayitli politika listesi; gunluk is arsivi buna karsi dogrular
    job: str               # gunluk is modulu (`run`)

    @property
    def root(self) -> str:
        return os.path.join(FORWARD_ROOT, self.name)

    @property
    def ledger_dir(self) -> str:
        return os.path.join(self.root, 'ledger')

    @property
    def log_path(self) -> str:
        return os.path.join(self.root, 'log.jsonl')


M8 = Generation(name='m8', label='M8 (Faz 10 MARL)', forward_start='2026-11-23', read_sessions=126,
                archives=(os.path.join(FROZEN_ROOT, 'm8-2026'),),
                prereg='docs/development/phase-11-m8-forward-annex.md',
                policy_list=os.path.join('docs', 'development', 'measurements', 'phase10-m8', 'm8_reading.json'),
                job='marl.forward_job')
M9 = Generation(name='m9', label='M9 (Faz 12, yürütme katmanı)', forward_start='2027-01-04', read_sessions=252,
                archives=(os.path.join(FROZEN_ROOT, 'm9'), os.path.join(FROZEN_ROOT, 'm8-2026-final')),
                prereg='docs/development/phase-12-m9-prereg.md',
                policy_list=os.path.join('docs', 'development', 'measurements', 'phase12-f5', 'archives.json'),
                job='marl.forward_m9')
ALL = (M8, M9)
LATER = (M9,)               # M8'den sonra, kendi try blogunda (hata yalitimi)
BY_NAME = {g.name: g for g in ALL}
