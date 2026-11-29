"""Transforma os registros reais (resultados/log_ponte.txt e log_cliente_mqtt.txt) em figuras para o artigo.

    python docs/gerar_registros.py
"""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / "resultados"
IMG = RAIZ / "docs" / "img"


def limpar(linha: str) -> str:
    linha = re.sub(r"'t_ponte': (\d+\.\d{3})\d+", r"'t_ponte': \1", linha)
    linha = re.sub(r'"t_ponte": (\d+\.\d{3})\d+', r'"t_ponte": \1', linha)
    return linha.replace("mackenzie/portacomprimidos/caixa01", "…/caixa01")


def terminal(linhas: list[str], titulo: str, arquivo: str, largura=118) -> None:
    quebradas = []
    for l in linhas:
        quebradas += textwrap.wrap(l, largura, subsequent_indent="      ") or [""]
    altura = 0.75 + 0.235 * len(quebradas)
    fig = plt.figure(figsize=(13, altura), facecolor="#1e1e1e")
    fig.text(0.012, 1 - 0.32 / altura, titulo, color="#9cdcfe", family="DejaVu Sans Mono", fontsize=10, va="top")
    for i, l in enumerate(quebradas):
        cor = "#d4d4d4"
        if "sensor/tampa" in l or "evento" in l:
            cor = "#ffd479"
        elif "/ack" in l or "comando" in l:
            cor = "#8fe39a"
        fig.text(0.012, 1 - (0.62 + 0.235 * i) / altura, l, color=cor, family="DejaVu Sans Mono", fontsize=8.6, va="top")
    fig.savefig(IMG / arquivo, dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    ponte = (RES / "log_ponte.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    escolhidas = [l for l in ponte if "Serial aberta" in l or "Conectado" in l or "Assinando" in l][:3]
    acks = [l for l in ponte if "/ack" in l or "MQTT -> serial" in l][:4]
    tampa = [l for l in ponte if "sensor/tampa" in l][:4]
    terminal([limpar(l) for l in escolhidas + acks + tampa],
             "$ python ponte_mqtt.py --porta COM4     (trechos do registro real)", "log_ponte.png")

    cliente = (RES / "log_cliente_mqtt.txt").read_text(encoding="utf-8").splitlines()
    terminal([limpar(l) for l in cliente],
             "Cliente MQTT do cuidador — assinando mackenzie/portacomprimidos/caixa01/#  (broker.hivemq.com:1883)",
             "log_cliente_mqtt.png")
    print("Figuras de registro salvas em", IMG)


if __name__ == "__main__":
    main()
