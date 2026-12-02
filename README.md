# Tiny Checkers Engine

[![make.fun · tiny-checkers-01-run-20261201](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/Iyannn11/tiny-checkers-engine/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/Iyannn11/tiny-checkers-engine/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)

A 4KB Python checkers (English draughts) engine for the
[make.fun tiny-checkers bounty](https://make.fun/bounty/tiny-checkers-01-run-20261201).

## Engine

- 32-square bitboards (Black/White men + kings as Python ints)
- PVS + transposition table + killer/history move ordering
- LMR + futility pruning (depth 1–2) + quiescence through forced captures
- Piece-square-table eval via 8-bit lookup tables, endgame
  material-lead amplification, 40-ply no-capture draw term
- Adaptive node budget by piece count (more nodes in the middlegame),
  fully deterministic — fixed node budget, never the clock
- Python 3.13, stdlib only, single file

`main.py` is the packed entrypoint (LZMA via `makefun compress`);
`engine.py` is the readable source it was packed from.

## Practice results (manual harness, kit env server + scorer)

| version | trial-0 | trial-1 | trial-2 | trial-3 | mean |
|---------|---------|---------|---------|---------|------|
| v11 (this entry) | 1154 | 1055 | 1161 | 1111 | **1120** |

Think time ~170 s of the 360 s trial clock. Practice Elo is measured
against the house ladder; the Top-46 line for the final is ~1370 Elo,
so this entry is below the line — submitted as a best-effort entry.

Parent-verified trial-0 (2 Dec 2026, read-only copy of the packed entry):
Elo **1125** — 24 games, 5 won / 15 drawn / 4 lost, think time 191.2 s
of 360 s, bot exit 0. Builder packed trial-0: 1178. The baseline
checkers-lite (depth 7) sits at ~1200–1400 Elo, so this engine is below
both the Top-46 line and likely the baseline — the prize gate (beat the
baseline and reach Top-46) likely does not pass.

## Run

The grader runs `python3 -P -s /bot/main.py` with `MAKEFUN_ENV_URL`
pointing at the game server. No files are read, no network is used
beyond the env server, no clock is read.
