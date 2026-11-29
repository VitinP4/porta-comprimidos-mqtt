"""Gera o gráfico e a tabela de tempos de resposta a partir de ../resultados/medicoes.csv.

    python grafico.py

Saídas em ../resultados/: tempos_resposta.png e tabela_tempos.md
Se houver mais de 4 medições do mesmo item, usa as 4 mais recentes.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent / "resultados"
ORDEM = ["LDR (sensor)", "LED (atuador)", "Buzzer (atuador)"]
CORES = {"LDR (sensor)": "#2a78d6", "LED (atuador)": "#eb6834", "Buzzer (atuador)": "#1baf7a"}
TINTA, TINTA2, FUNDO = "#0b0b0b", "#52514e", "#fcfcfb"


def carregar() -> tuple[dict[str, list[float]], bool]:
    dados: dict[str, list[float]] = defaultdict(list)
    simulado = False
    with (PASTA / "medicoes.csv").open(encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            dados[linha["sensor_atuador"]].append(float(linha["tempo_ms"]))
            simulado |= linha["modo"] != "real"
    return {k: v[-4:] for k, v in dados.items()}, simulado


def main() -> None:
    dados, simulado = carregar()
    itens = [i for i in ORDEM if i in dados]

    # Tabela no formato pedido pelo trabalho
    linhas = ["| Núm. medida | Sensor/atuador | Tempo de resposta (ms) |", "|---|---|---|"]
    for item in itens:
        for n, t in enumerate(dados[item], 1):
            linhas.append(f"| {n} | {item} | {t:.1f} |")
        linhas.append(f"| **Média** | **{item}** | **{sum(dados[item]) / len(dados[item]):.1f}** |")
    (PASTA / "tabela_tempos.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))

    # Gráfico: um painel por item, mesmo eixo y, 4 barras + linha da média
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, eixos = plt.subplots(1, len(itens), figsize=(3.2 * len(itens), 3.6), sharey=True, facecolor=FUNDO)
    if len(itens) == 1:
        eixos = [eixos]
    for ax, item in zip(eixos, itens):
        valores = dados[item]
        media = sum(valores) / len(valores)
        xs = range(1, len(valores) + 1)
        ax.set_facecolor(FUNDO)
        ax.bar(xs, valores, width=0.6, color=CORES[item], edgecolor=FUNDO, linewidth=2)
        ax.axhline(media, color=TINTA2, linestyle="--", linewidth=1.2)
        ax.text(len(valores) + 0.45, media, f"média\n{media:.0f} ms", va="center", ha="left", fontsize=8.5, color=TINTA)
        ax.set_title(item, color=TINTA, fontsize=10.5)
        ax.set_xticks(list(xs))
        ax.set_xlabel("medida", color=TINTA2)
        ax.set_xlim(0.4, len(valores) + 1.6)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        for lado in ("left", "bottom"):
            ax.spines[lado].set_color("#c9c8c2")
        ax.tick_params(colors=TINTA2)
        ax.grid(axis="y", color="#e6e5e0", linewidth=0.8)
        ax.set_axisbelow(True)
    eixos[0].set_ylabel("tempo de resposta (ms)", color=TINTA2)
    titulo = "Tempo de resposta via MQTT (broker público HiveMQ)"
    if simulado:
        titulo += " — DADOS SIMULADOS, NÃO USAR"
    fig.suptitle(titulo, color=TINTA, fontsize=11)
    fig.tight_layout()
    fig.savefig(PASTA / "tempos_resposta.png", dpi=200, facecolor=FUNDO)
    print(f"\nGráfico salvo em {PASTA / 'tempos_resposta.png'}")


if __name__ == "__main__":
    main()
