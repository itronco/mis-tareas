"""
Optimizador de la última apuesta de la polla (Fecha 30) para TRONCO.

No hay red neuronal: las apuestas de todos son conocidas, así que el único azar
está en los resultados. Se enumeran TODOS los resultados posibles de los 8
partidos (3^8 = 6.561) con su probabilidad y, para cada una de MIS 6.561
apuestas posibles, se calcula exactamente:

  - P(2°)  -> premio: 30% del pozo
  - P(3°)  -> premio: no paga los 40.000
  - valor esperado en pesos  (criterio principal)
  - peor caso contra el mejor rival

Empates: se resuelven con el "duelo fecha a fecha" (quién ganó más fechas
contra el otro, incluida la F30). Si no hay historial cargado o el duelo
queda igualado, se cuenta 50/50.

Uso:  python3 optimizar_polla.py
"""
import itertools
import numpy as np

YO = "TRONCO"
LIDER = "VIGIL"  # 118: campeón matemático (máximo de cualquiera = 109 + 8 = 117)

POZO = 11 * 40_000           # CONFIRMAR
PREMIO_2 = 0.30 * POZO
PREMIO_3 = 40_000            # el 3° no paga la cuota

PARTIDOS = [
    "Limache vs Concepción",
    "Huachipato vs Ñublense",
    "Palestino vs Everton",
    "UDC vs UC",
    "O'Higgins vs Coquimbo Unido",
    "U vs La Calera",
    "Cobresal vs Colo Colo",
    "La Serena vs Audax Italiano",
]

PUNTOS = {
    "VIGIL": 118, "TRONCO": 109, "CHUMI": 109, "VILA": 108, "JUANE": 108,
    "SOLI": 107, "CANCINO": 106, "VELASCO": 105, "PK": 102, "BRUNO": 101,
    "TATA": 99,
}

# Tarjeta amarilla (VIGIL, JUANE, SOLI, CANCINO, TATA): si vuelven a atrasarse
# reciben roja y -2 puntos. Anotar aquí a quien se atrase al apostar la F30.
ROJAS = ["CANCINO"]  # apostó tarde la F30
for _j in ROJAS:
    PUNTOS[_j] -= 2

# Cuotas 1X2 -> probabilidades (Local, Empate, Visita) sin margen de la casa.
# Cuotas 1 / X / 2 de cada casa (03-dic-2026): (Jugabet, Rojabet).
CUOTAS = {
    "Limache vs Concepción":        [(2.26, 3.65, 2.83), (2.36, 3.95, 3.00)],
    "Huachipato vs Ñublense":       [(2.93, 3.50, 2.25), (3.10, 3.79, 2.36)],
    "Palestino vs Everton":         [(2.58, 3.62, 2.46), (2.71, 3.90, 2.60)],
    "UDC vs UC":                    [(4.07, 3.97, 1.74), (3.80, 4.20, 1.72)],
    "O'Higgins vs Coquimbo Unido":  [(2.12, 3.37, 3.32), (2.14, 3.20, 3.33)],
    "U vs La Calera":               [(1.92, 3.90, 3.40), (1.88, 4.00, 3.33)],
    "Cobresal vs Colo Colo":        [(2.31, 3.82, 2.65), (2.20, 4.00, 2.66)],
    "La Serena vs Audax Italiano":  [(1.70, 3.99, 4.29), (1.74, 4.50, 4.70)],
}

# Apuestas: 8 letras L/E/V en el orden de PARTIDOS. None = desconocida.
# "SIN" = no apostó (0 puntos en la F30).  Fuente: app, 05-dic.
APUESTAS = {
    "CANCINO": "LLLVLLEL",
    "CHUMI":   "LVEVELVL",
    "JUANE":   "LVEVLEEL",
    "PK":      "LVEVVLEL",
    "SOLI":    "LLLVLLVL",
    "TATA":    "LVLVVEEV",
    "VILA":    "LVVVELVL",
    "BRUNO":   "LLVVLLVL",
    "VELASCO": "LLVVELVL",
}

# Puntos por fecha F1..F29 (para el duelo). Lista vacía = desconocido.
HISTORIAL = {  # de tabla-puntos-por-fecha-2026-12-03.xlsx
    "CHUMI": [2, 6, 4, 5, 4, 3, 5, 8, 5, 2, 4, 4, 3, 3, 2, 5, 4, 3, 3, 2, 3, 5, 3, 1, 4, 5, 3, 3, 5],
    "TRONCO": [2, 7, 5, 4, 4, 2, 1, 6, 4, 1, 2, 5, 2, 4, 3, 4, 5, 4, 4, 2, 3, 6, 5, 3, 2, 6, 6, 3, 4],
    "JUANE": [1, 7, 3, 6, 3, 4, 2, 8, 5, 2, 4, 5, 4, 3, 3, 3, 4, 5, 4, 1, 2, 3, 3, 4, 2, 4, 4, 4, 5],
    "VILA": [2, 6, 5, 4, 1, 3, 3, 6, 4, 0, 4, 5, 5, 3, 2, 4, 4, 4, 4, 2, 3, 5, 3, 3, 2, 5, 6, 4, 6],
    "SOLI": [3, 6, 4, 5, 4, 2, 3, 7, 5, 1, 2, 5, 2, 3, 1, 4, 3, 4, 4, 2, 3, 6, 5, 3, 2, 6, 4, 3, 5],
    "CANCINO": [2, 7, 5, 4, 3, 2, 3, 8, 5, 3, 3, 5, 3, 3, 0, 4, 4, 4, 4, 1, 2, 5, 3, 3, 4, 5, 4, 2, 5],
    "VELASCO": [2, 5, 4, 3, 3, 3, 3, 8, 5, 2, 4, 4, 2, 3, 2, 3, 3, 4, 4, 2, 4, 3, 4, 4, 2, 4, 6, 5, 4],
    "PK": [2, 6, 2, 5, 2, 1, 3, 7, 3, 5, 3, 5, 1, 3, 2, 2, 4, 5, 5, 2, 3, 6, 3, 4, 2, 4, 3, 4, 5],
    "BRUNO": [2, 7, 5, 3, 3, 3, 2, 6, 3, 2, 4, 5, 2, 3, 4, 3, 2, 4, 2, 3, 3, 5, 4, 2, 2, 4, 6, 2, 5],
    "TATA": [2, 5, 5, 5, 2, 3, 2, 8, 4, 2, 2, 4, 1, 4, 3, 2, 3, 3, 3, 3, 3, 5, 4, 3, 4, 4, 4, 2, 4],
    "Celdas rojas: fecha con tarjeta roja o penalización (ya descontada). Celda vacía: sin resultado registrado.": [None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None],
}

COD = {"L": 0, "E": 1, "V": 2}
LET = "LEV"


def cuotas_a_prob(l, e, v):
    inv = np.array([1 / l, 1 / e, 1 / v])
    return tuple(inv / inv.sum())


# promedio de las probabilidades sin margen de cada casa
PROB = {p: tuple(np.mean([cuotas_a_prob(*c) for c in cs], axis=0))
        for p, cs in CUOTAS.items()}


def duelo_previo(j):
    """fechas ganadas por mí - fechas ganadas por j (F1..F29). None si falta."""
    a, b = HISTORIAL.get(YO, []), HISTORIAL.get(j, [])
    if not a or not b or len(a) != len(b):
        return None
    a, b = np.array(a), np.array(b)
    return int((a > b).sum() - (a < b).sum())


def main(top_n=12, chunk=400):
    n = len(PARTIDOS)
    combos = np.array(list(itertools.product(range(3), repeat=n)), dtype=np.int8)
    P = np.array([PROB[p] for p in PARTIDOS])
    assert np.allclose(P.sum(axis=1), 1), "cada fila de PROB debe sumar 1"
    p_res = np.prod(P[np.arange(n), combos], axis=1)

    rivales = [j for j in PUNTOS if j not in (YO, LIDER)]
    faltan = [j for j in rivales if not APUESTAS.get(j)]
    if faltan:
        print("AVISO: faltan apuestas de", ", ".join(faltan),
              "-> se asume que apuestan todo L (aproximación).")

    hits_r, score_r, duel = [], [], []
    for j in rivales:
        a = (APUESTAS.get(j) or "L" * n).replace(" ", "").upper()
        if a == "SIN":
            h = np.zeros(len(combos), dtype=np.int16)
        else:
            assert len(a) == n and set(a) <= set("LEV"), f"apuesta inválida {j}: {a}"
            v = np.array([COD[c] for c in a], dtype=np.int8)
            h = (combos == v).sum(axis=1).astype(np.int16)
        hits_r.append(h)
        score_r.append(PUNTOS[j] + h)
        duel.append(duelo_previo(j))
    hits_r, score_r = np.array(hits_r), np.array(score_r)
    sin_duelo = [j for j, d in zip(rivales, duel) if d is None]
    if sin_duelo:
        print("AVISO: sin historial para duelo con", ", ".join(sin_duelo),
              "-> empates contados 50/50.")

    N = len(combos)
    p2, p3, ev, peor = (np.zeros(N) for _ in range(4))
    best_riv = score_r.max(axis=0)
    for s in range(0, N, chunk):
        c = combos[s:s + chunk]
        A = np.zeros((len(c), N), dtype=np.int16)
        for k in range(n):
            A += c[:, k][:, None] == combos[:, k][None, :]
        mine = A + PUNTOS[YO]
        peor[s:s + chunk] = (mine - best_riv).min(axis=1)
        # prob de que cada rival termine sobre mí, por (apuesta, resultado)
        q0 = np.ones(A.shape, dtype=np.float32)   # P(nadie sobre mí)
        q1 = np.zeros(A.shape, dtype=np.float32)  # P(exactamente uno)
        for j in range(len(rivales)):
            sj = score_r[j][None, :]
            pj = (sj > mine).astype(np.float32)
            tie = sj == mine
            if tie.any():
                if duel[j] is None:
                    pt = 0.5
                else:
                    m = duel[j] + np.sign(A - hits_r[j][None, :])
                    pt = np.where(m < 0, 1.0, np.where(m == 0, 0.5, 0.0))
                pj = pj + tie * pt
            q1 = q1 * (1 - pj) + q0 * pj
            q0 = q0 * (1 - pj)
        p2[s:s + chunk] = q0 @ p_res
        p3[s:s + chunk] = q1 @ p_res
    ev = p2 * PREMIO_2 + p3 * PREMIO_3

    orden = np.argsort(-ev)
    print(f"\nPozo {POZO:,.0f} | 2° = {PREMIO_2:,.0f} | 3° = {PREMIO_3:,.0f}")
    print(f"Top {top_n} apuestas para {YO} (orden: valor esperado)")
    print("apuesta     P(2°)   P(3°)   P(2° o 3°)   valor esp.   peor caso")
    for i in orden[:top_n]:
        s = "".join(LET[x] for x in combos[i])
        print(f"{s}   {p2[i]:6.1%}  {p3[i]:6.1%}   {p2[i]+p3[i]:8.1%}   "
              f"{ev[i]:10,.0f}   {int(peor[i]):+d}")

    b = orden[0]
    print("\nApuesta recomendada:")
    for k, p in enumerate(PARTIDOS):
        pr = PROB[p][combos[b, k]]
        print(f"  {p:30s} {LET[combos[b, k]]}   (prob {pr:.0%})")
    i2 = int(np.argmax(p2))
    print("\nSi solo importa el 2°:", "".join(LET[x] for x in combos[i2]),
          f"P(2°) = {p2[i2]:.1%}")
    g = int((peor > 0).sum())
    if g:
        print(f"¡Hay {g} apuestas que GARANTIZAN superar a todos los rivales!")
    return combos, p2, p3, ev


if __name__ == "__main__":
    main()
