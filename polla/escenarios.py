"""Resumen de escenarios F30: probabilidad de podio y último lugar de cada jugador."""
import itertools, sys
from functools import cmp_to_key
import numpy as np
import optimizar_polla as m

MIAS = "LVEVELVL"                # apuesta de TRONCO
VIGIL = "LLLVLLVL"
apuestas = dict(m.APUESTAS, TRONCO=MIAS, VIGIL=VIGIL)
jug = list(m.PUNTOS)
n = len(m.PARTIDOS)
combos = np.array(list(itertools.product(range(3), repeat=n)))
P = np.array([m.PROB[p] for p in m.PARTIDOS])
pr = np.prod(P[np.arange(n), combos], axis=1)

hits = {}
for j in jug:
    a = apuestas[j]
    hits[j] = np.zeros(len(combos), int) if a == "SIN" else \
        (combos == np.array(["LEV".index(c) for c in a])).sum(1)
hist = {j: np.array(m.HISTORIAL.get(j) or [0] * 29) for j in jug}
if not m.HISTORIAL.get("VIGIL"):
    hist["VIGIL"] = np.array([2,6,5,3,5,4,4,7,6,2,1,5,4,4,3,4,4,4,4,1,2,6,5,3,3,5,6,4,6])

def duel(a, b, o):  # >0 gana a
    d = int((hist[a] > hist[b]).sum() - (hist[a] < hist[b]).sum())
    return d + np.sign(hits[a][o] - hits[b][o])

N = len(jug)
pos_p = {j: np.zeros(N + 1) for j in jug}
tron_pos = np.zeros(len(combos), int)
segundo = [None] * len(combos)
for o in range(len(combos)):
    pts = {j: m.PUNTOS[j] + hits[j][o] for j in jug}
    def key(j):
        tied = [k for k in jug if k != j and pts[k] == pts[j]]
        w = sum(1 if duel(j, k, o) > 0 else (0.5 if duel(j, k, o) == 0 else 0) for k in tied)
        return (pts[j], w)
    def cmp(a, b):
        ka, kb = key(a), key(b)
        if ka != kb:
            return -1 if ka > kb else 1
        d = duel(a, b, o)          # empate total: duelo directo
        return -1 if d > 0 else (1 if d < 0 else 0)
    orden = sorted(jug, key=cmp_to_key(cmp))
    for i, j in enumerate(orden):
        pos_p[j][i + 1] += pr[o]
    tron_pos[o] = orden.index("TRONCO") + 1
    segundo[o] = orden[1]

print(f"{'Jugador':9s} {'Pts':>4s} {'1°':>6s} {'2°':>6s} {'3°':>6s} {'Último':>7s}")
for j in jug:
    p = pos_p[j]
    print(f"{j:9s} {m.PUNTOS[j]:4d} {p[1]:6.1%} {p[2]:6.1%} {p[3]:6.1%} {p[N]:7.1%}")

print("\nTRONCO: distribución de puesto")
for k in range(1, N + 1):
    v = pr[tron_pos == k].sum()
    if v > 0.0005: print(f"  {k}°: {v:.1%}")

print("\nP(TRONCO 2°) según resultado de cada partido")
for i, p in enumerate(m.PARTIDOS):
    row = []
    for r in range(3):
        msk = combos[:, i] == r
        row.append(f"{'LEV'[r]}={pr[msk & (tron_pos == 2)].sum() / pr[msk].sum():5.1%}")
    print(f"  {p:30s} " + "  ".join(row))

# quién me pasa cuando no salgo 2°
print("\nCuando TRONCO NO es 2°, quién queda 2°:")
quien = {}
for o in np.where(tron_pos != 2)[0]:
    j = segundo[o]
    quien[j] = quien.get(j, 0) + pr[o]
for j, v in sorted(quien.items(), key=lambda x: -x[1]):
    print(f"  {j:9s} {v:.1%}")
