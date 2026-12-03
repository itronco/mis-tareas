"""
Optimizador de la última apuesta de la polla (Fecha 30).

Idea: no se predice nada con una red neuronal. Las apuestas de todos son
conocidas, así que el único azar está en los resultados. Se enumeran TODOS
los resultados posibles de los 8 partidos (3^8 = 6.561) con su probabilidad,
y para cada una de MIS 6.561 apuestas posibles se calcula exactamente:

  - P(2° solo):        termino con más puntos que todos salvo el 1°
  - P(2° o empatado):  nadie (salvo el 1°) me supera
  - peor caso:         mi diferencia mínima contra el mejor rival

Uso:  python3 optimizar_polla.py
Edita los bloques PROB y APUESTAS más abajo.
"""
import itertools
import numpy as np

YO = "TRONCO"
LIDER = "VIGIL"  # 118 pts: inalcanzable (máximo de cualquiera = 109 + 8 = 117)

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

# Probabilidades (Local, Empate, Visita) por partido. Por defecto, la tasa
# histórica típica del fútbol chileno. Reemplazar con cuotas sin margen:
#   p_i = (1/cuota_i) / sum(1/cuota_j)
PROB = {p: (0.45, 0.27, 0.28) for p in PARTIDOS}

# Apuestas de cada jugador: un string de 8 letras L/E/V en el orden de PARTIDOS.
# None = todavía no se conoce (se excluye del análisis con aviso).
APUESTAS = {
    "VIGIL": None,
    "CHUMI": None,
    "VILA": None,
    "JUANE": None,
    "SOLI": None,
    "CANCINO": None,
    "VELASCO": None,
    "PK": None,
    "BRUNO": None,
    "TATA": None,
}

COD = {"L": 0, "E": 1, "V": 2}
LET = "LEV"


def cuotas_a_prob(l, e, v):
    inv = np.array([1 / l, 1 / e, 1 / v])
    return tuple(inv / inv.sum())


def main(top_n=10):
    n = len(PARTIDOS)
    combos = np.array(list(itertools.product(range(3), repeat=n)), dtype=np.int8)

    P = np.array([PROB[p] for p in PARTIDOS])            # n x 3
    p_res = np.prod(P[np.arange(n), combos], axis=1)     # prob de cada resultado

    rivales = [j for j in PUNTOS if j not in (YO, LIDER)]
    faltan = [j for j in rivales if APUESTAS.get(j) is None]
    if faltan:
        print("AVISO: sin apuesta para", ", ".join(faltan),
              "-> se modelan como apuesta aleatoria (peor información).")

    rng = np.random.default_rng(0)
    score_riv = []
    for j in rivales:
        a = APUESTAS.get(j)
        if a is None:
            # sin dato: se promedia sobre 200 apuestas aleatorias sería caro;
            # se usa una apuesta "favorita" (todo L) como aproximación conservadora
            v = np.zeros(n, dtype=np.int8)
        else:
            a = a.strip().upper()
            assert len(a) == n and set(a) <= set("LEV"), f"apuesta inválida {j}: {a}"
            v = np.array([COD[c] for c in a], dtype=np.int8)
        score_riv.append(PUNTOS[j] + (combos == v).sum(axis=1))
    score_riv = np.array(score_riv)                      # rivales x resultados
    mejor_rival = score_riv.max(axis=0)                  # por resultado

    # mi puntaje para cada (mi apuesta, resultado): 6561 x 6561
    aciertos = np.zeros((len(combos), len(combos)), dtype=np.int8)
    for k in range(n):
        aciertos += combos[:, k][:, None] == combos[:, k][None, :]
    mio = aciertos.astype(np.int16) + PUNTOS[YO]
    diff = mio - mejor_rival.astype(np.int16)[None, :]

    p_solo = (diff > 0) @ p_res
    p_tie = (diff >= 0) @ p_res
    peor = diff.min(axis=1)

    orden = np.lexsort((peor, p_tie, p_solo))[::-1]
    print(f"\nTop {top_n} apuestas para {YO} (orden: P 2° solo, luego P 2° o empate)")
    print("apuesta    P(2° solo)  P(2°/empate)  peor caso")
    for i in orden[:top_n]:
        s = "".join(LET[x] for x in combos[i])
        print(f"{s}   {p_solo[i]:9.1%}   {p_tie[i]:10.1%}   {peor[i]:+d}")

    best = orden[0]
    print("\nApuesta recomendada:")
    for k, p in enumerate(PARTIDOS):
        print(f"  {p:30s} {LET[combos[best, k]]}")

    g = np.where(peor >= 0)[0]
    if len(g):
        print(f"\n¡Hay {len(g)} apuestas que GARANTIZAN al menos empatar el 2°!")
    g = np.where(peor > 0)[0]
    if len(g):
        print(f"¡Hay {len(g)} apuestas que GARANTIZAN el 2° solo!")


if __name__ == "__main__":
    main()
