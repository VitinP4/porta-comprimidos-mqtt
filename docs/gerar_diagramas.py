"""Gera as figuras do artigo/README em docs/img/: esquema elétrico, arquitetura e fluxograma.

    pip install schemdraw matplotlib
    python docs/gerar_diagramas.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon  # noqa: E402

import schemdraw  # noqa: E402
import schemdraw.elements as elm  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "img"
SAIDA.mkdir(exist_ok=True)
TINTA, TINTA2 = "#0b0b0b", "#52514e"
AZUL, LARANJA, VERDE, CINZA = "#dbe8f8", "#fbe3d8", "#d6f2e7", "#efeeea"


# ---------------------------------------------------------------- esquema elétrico
def esquema() -> None:
    with schemdraw.Drawing(file=str(SAIDA / "esquema_eletrico.png"), dpi=200, show=False) as d:
        d.config(fontsize=11, unit=2.5)
        uno = elm.Ic(
            pins=[
                elm.IcPin(name="5V", side="right", slot="5/5"),
                elm.IcPin(name="A0", side="right", slot="4/5"),
                elm.IcPin(name="D7", side="right", slot="3/5"),
                elm.IcPin(name="D8", side="right", slot="2/5"),
                elm.IcPin(name="GND", side="right", slot="1/5"),
                elm.IcPin(name="USB", side="left", slot="1/5"),
            ],
            size=(3.2, 6.5),
        )
        d += uno
        d += elm.Label().at((uno.center[0], uno.center[1] + 0.8)).label("Arduino Uno\n(ATmega328P)")
        d += elm.Line().left(1.5).at(uno.USB)
        d += elm.Dot(open=True).label("PC (ponte MQTT)\ncabo USB", loc="left")

        # GND comum: barramento vertical à direita
        d += elm.Line().right(10.5).at(uno.GND)
        gnd_fim = d.here
        d += elm.Ground()

        # Divisor do LDR: 5V -> LDR -> nó A0 -> 10k -> GND
        d += elm.Line().right(2).at(uno["5V"])
        d += elm.Photoresistor().down(uno["5V"][1] - uno.A0[1]).label("LDR GL5528", loc="top", ofst=0.25)
        no_a0 = d.here
        d += elm.Dot()
        d += elm.Line().left(2).to(uno.A0)
        d += elm.Resistor().at(no_a0).right(3).label("10 kΩ", loc="bottom")
        d += elm.Line().right(3)
        d += elm.Line().down(no_a0[1] - uno.GND[1])
        d += elm.Dot()

        # LED: D7 -> 220 Ω -> LED -> GND
        d += elm.Resistor().at(uno.D7).right(3.2).label("220 Ω")
        d += elm.LED().right(2.2).label("LED\nvermelho")
        d += elm.Line().down(uno.D7[1] - uno.GND[1])
        d += elm.Dot()

        # Buzzer ativo: D8 -> buzzer -> GND
        d += elm.Line().at(uno.D8).right(9.5)
        d += elm.RBox().down(uno.D8[1] - uno.GND[1]).label("Buzzer\nativo 5 V (+ em cima)", loc="bottom", ofst=0.2)
        _ = gnd_fim


# ---------------------------------------------------------------- utilitários de caixas
def caixa(ax, x, y, w, h, texto, cor, tam=9.5, forma="ret"):
    if forma == "losango":
        pts = [(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=cor, edgecolor=TINTA2, linewidth=1.1))
    else:
        estilo = "round,pad=0.02,rounding_size=0.25" if forma == "term" else "round,pad=0.02,rounding_size=0.06"
        ax.add_patch(
            FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=estilo, facecolor=cor, edgecolor=TINTA2, linewidth=1.1)
        )
    ax.text(x, y, texto, ha="center", va="center", fontsize=tam, color=TINTA, wrap=True)


def seta(ax, x1, y1, x2, y2, texto=None, lado="right", estilo="-|>"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=estilo, color=TINTA2, lw=1.2, shrinkA=0, shrinkB=0))
    if texto:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if y1 == y2:  # seta horizontal: rótulo acima da linha
            ax.text(mx, my + 0.15, texto, fontsize=8.5, color=TINTA2, ha="center", va="bottom")
        else:
            ax.text(mx + (0.12 if lado == "right" else -0.12), my, texto, fontsize=8.5, color=TINTA2,
                    ha="left" if lado == "right" else "right", va="center")


def poli(ax, pontos, estilo="-|>"):
    for (x1, y1), (x2, y2) in zip(pontos[:-2], pontos[1:-1]):
        ax.plot([x1, x2], [y1, y2], color=TINTA2, lw=1.2)
    seta(ax, *pontos[-2], *pontos[-1], estilo=estilo)


# ---------------------------------------------------------------- arquitetura
def arquitetura() -> None:
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.set_xlim(0, 24)
    ax.set_ylim(0, 10.4)
    ax.axis("off")

    caixa(ax, 2.2, 8.2, 3.4, 1.1, "LDR (sensor)\ntampa aberta/fechada", AZUL)
    caixa(ax, 2.2, 5.6, 3.4, 1.1, "LED (atuador)", LARANJA)
    caixa(ax, 2.2, 3.0, 3.4, 1.1, "Buzzer ativo (atuador)", LARANJA)
    caixa(ax, 7.4, 5.6, 3.2, 3.2, "Arduino Uno\nfirmware\nporta_comprimidos.ino\n\nADC A0 · D7 · D8", CINZA)
    seta(ax, 3.9, 8.2, 5.8, 6.6, "A0 (analógico)")
    seta(ax, 5.8, 5.6, 3.9, 5.6)
    ax.text(4.85, 5.85, "D7", fontsize=8.5, color=TINTA2, ha="center")
    seta(ax, 5.8, 4.6, 3.9, 3.0, "D8", lado="left")

    caixa(ax, 12.6, 5.6, 3.6, 3.2, "PC — ponte_mqtt.py\n(Python: pyserial +\npaho-mqtt)\n\nconverte serial ⇄ JSON\nagenda lembretes", CINZA, tam=9)
    seta(ax, 9.0, 6.1, 10.8, 6.1)
    seta(ax, 10.8, 5.1, 9.0, 5.1)
    ax.text(9.9, 6.45, "USB serial\n57600 bps", fontsize=8.3, color=TINTA2, ha="center")
    ax.text(9.9, 4.35, "texto:\nEVT/TEL/ACK\n⇄ CMD", fontsize=7.8, color=TINTA2, ha="center", va="top")

    caixa(ax, 18.0, 5.6, 3.2, 2.2, "Broker MQTT\nbroker.hivemq.com\nporta 1883 (TCP/IP)", VERDE)
    seta(ax, 14.4, 6.1, 16.4, 6.1)
    seta(ax, 16.4, 5.1, 14.4, 5.1)
    ax.text(15.4, 6.45, "publica", fontsize=8.5, color=TINTA2, ha="center")
    ax.text(15.4, 4.6, "assina /cmd", fontsize=8.5, color=TINTA2, ha="center")

    caixa(ax, 22.0, 8.0, 3.6, 1.6, "Cuidador / familiar\nMQTT Explorer ou\napp IoT MQTT Panel", AZUL, tam=9)
    caixa(ax, 22.0, 3.2, 3.6, 1.6, "medir.py\n(tempos de resposta)", AZUL, tam=9)
    seta(ax, 19.6, 6.4, 20.2, 7.2)
    seta(ax, 20.2, 7.6, 19.6, 6.8)
    seta(ax, 19.6, 4.8, 20.2, 4.0)
    seta(ax, 20.2, 3.6, 19.6, 4.4)

    ax.text(12, 0.9,
            "Tópicos (base = mackenzie/portacomprimidos/caixa01):  sensor/tampa · evento · telemetria · ack · status  "
            "(publicados)   |   cmd (assinado pela ponte)",
            ha="center", fontsize=9, color=TINTA)
    ax.text(12, 10.0, "Arquitetura do porta-comprimidos inteligente", ha="center", fontsize=12.5, color=TINTA)
    fig.tight_layout()
    fig.savefig(SAIDA / "arquitetura.png", dpi=200, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- fluxograma
def fluxograma() -> None:
    fig, ax = plt.subplots(figsize=(10, 15))
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 31)
    ax.axis("off")
    X, XD = 8, 15.5  # coluna principal e coluna das ações "sim"
    W, H = 6.4, 1.2

    caixa(ax, X, 30, 3.4, 1.0, "Início", CINZA, forma="term")
    caixa(ax, X, 28.2, W, 1.4, "Configura D7 e D8 como saída (desligados)\nSerial 57600 bps · lê LDR inicial\nenvia HELLO e TEL", CINZA, tam=9)
    seta(ax, X, 29.5, X, 28.9)

    caixa(ax, X, 25.9, W, 1.9, "Chegou linha\nCMD na serial?", AZUL, forma="losango")
    seta(ax, X, 27.5, X, 26.85)
    caixa(ax, XD, 25.9, 5.6, 1.5, "Executa o comando\n(ALARME/LED/BUZZER ON/OFF)\ne só então envia ACK", LARANJA, tam=9)
    seta(ax, X + W / 2, 25.9, XD - 2.8, 25.9, "sim")

    caixa(ax, X, 22.9, W, 1.9, "Passaram 20 ms\ndesde a última leitura?", AZUL, forma="losango")
    seta(ax, X, 24.95, X, 23.85, "não")
    poli(ax, [(XD, 25.15), (XD, 24.4), (X + 0.15, 24.4), (X + 0.15, 23.9)])

    caixa(ax, X, 20.6, W, 1.0, "Lê o LDR em A0 (0–1023)", CINZA)
    seta(ax, X, 21.95, X, 21.1, "sim")

    caixa(ax, X, 18.4, W, 1.9, "adc > LIMIAR_ABRE e\ntampa estava fechada?", AZUL, forma="losango")
    seta(ax, X, 20.1, X, 19.35)
    caixa(ax, XD, 18.4, 5.6, 1.3, "tampa = aberta\npublica EVT,TAMPA,ABERTA", LARANJA, tam=9)
    seta(ax, X + W / 2, 18.4, XD - 2.8, 18.4, "sim")
    caixa(ax, XD, 15.9, 5.0, 1.7, "Alarme\nativo?", AZUL, forma="losango")
    seta(ax, XD, 17.75, XD, 16.75)
    caixa(ax, XD, 13.4, 5.6, 1.4, "Dose tomada: desliga LED e\nbuzzer, envia EVT,DOSE,TOMADA", LARANJA, tam=9)
    seta(ax, XD, 15.05, XD, 14.1, "sim")

    caixa(ax, X, 15.6, W, 1.9, "adc < LIMIAR_FECHA e\ntampa estava aberta?", AZUL, forma="losango")
    seta(ax, X, 17.45, X, 16.55, "não")
    ax.text(X - W / 2 - 0.15, 15.6, "sim → tampa = fechada,\nenvia EVT,TAMPA,\nFECHADA", fontsize=8, color=TINTA2,
            va="center", ha="right")

    caixa(ax, X, 11.2, W, 1.9, "Alarme ativo?", AZUL, forma="losango")
    seta(ax, X, 14.65, X, 12.15, "não")
    poli(ax, [(XD, 12.7), (XD, 12.4), (X + 0.15, 12.4), (X + 0.15, 12.15)])
    poli(ax, [(XD + 2.5, 15.9), (XD + 3.6, 15.9), (XD + 3.6, 12.4), (XD, 12.4)])
    ax.text(XD + 2.7, 16.2, "não", fontsize=8.5, color=TINTA2)

    caixa(ax, XD, 9.2, 5.6, 1.9, "Passaram 10 min\nsem abrir?", AZUL, forma="losango")
    poli(ax, [(X + W / 2, 11.2), (XD, 11.2), (XD, 10.15)])
    ax.text(X + W / 2 + 0.3, 11.35, "sim", fontsize=8.5, color=TINTA2)
    caixa(ax, XD, 6.9, 5.6, 1.3, "envia EVT,DOSE,ESQUECIDA\ne desliga o alarme", LARANJA, tam=9)
    seta(ax, XD, 8.25, XD, 7.55, "sim")
    ax.text(XD - 2.9, 8.6, "não → pisca LED e buzzer\na cada 500 ms", fontsize=8.3, color=TINTA2, ha="right")

    caixa(ax, X, 5.0, W, 1.9, "Passaram 5 s desde\na última telemetria?", AZUL, forma="losango")
    seta(ax, X, 10.25, X, 5.95, "não")
    poli(ax, [(XD, 6.25), (XD, 6.3), (X + 0.15, 6.3), (X + 0.15, 5.95)])
    caixa(ax, XD, 2.6, 5.6, 1.2, "envia TEL,adc,tampa,\nalarme,led,buzzer", LARANJA, tam=9)
    poli(ax, [(X + W / 2, 5.0), (XD, 5.0), (XD, 3.2)])
    ax.text(X + W / 2 + 0.3, 5.25, "sim", fontsize=8.5, color=TINTA2)

    # volta ao início do laço
    poli(ax, [(X, 4.05), (X, 1.2), (1.2, 1.2), (1.2, 25.9), (X - W / 2, 25.9)])
    poli(ax, [(XD, 2.0), (XD, 1.2), (X, 1.2)], estilo="-")
    ax.text(1.4, 14, "repete (loop)", rotation=90, fontsize=9, color=TINTA2, va="center")
    ax.text(10, 30.9, "Fluxograma do firmware (Arduino Uno)", ha="center", fontsize=13, color=TINTA)
    fig.tight_layout()
    fig.savefig(SAIDA / "fluxograma.png", dpi=170, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- protoboard (mini 170 furos)
def protoboard() -> None:
    """Desenho de montagem: colunas 1–17, linhas a–e (metade de cima) e f–j (metade de baixo).

    Na protoboard, os 5 furos de uma mesma coluna numerada (a–e, ou f–j) são ligados entre si.
    """
    fig, ax = plt.subplots(figsize=(13, 8.2))
    ax.set_xlim(-6.5, 19.5)
    ax.set_ylim(-3.2, 13.6)
    ax.set_aspect("equal")
    ax.axis("off")

    letras = "abcdefghij"
    def pos(coluna: int, letra: str) -> tuple[float, float]:
        i = letras.index(letra)
        y = 10 - i - (1.0 if i >= 5 else 0)  # sulco central entre e e f
        return float(coluna), float(y)

    ax.add_patch(FancyBboxPatch((0.2, -0.6), 17.6, 11.2, boxstyle="round,pad=0,rounding_size=0.4",
                                facecolor="#f4f2ec", edgecolor="#bdbab0", lw=1.5))
    ax.add_patch(plt.Rectangle((0.4, 4.75), 17.2, 0.5, facecolor="#e3e0d6", edgecolor="none"))
    for c in range(1, 18):
        ax.text(c, 10.75, str(c), ha="center", va="bottom", fontsize=9, color=TINTA2)
        ax.text(c, -0.75, str(c), ha="center", va="top", fontsize=9, color=TINTA2)
        for l in letras:
            x, y = pos(c, l)
            ax.add_patch(plt.Rectangle((x - 0.16, y - 0.16), 0.32, 0.32, facecolor="#5d5b55", edgecolor="none"))
    for l in letras:
        _, y = pos(0, l)
        ax.text(0.55, y, l, ha="center", va="center", fontsize=9, color=TINTA2)
        ax.text(17.45, y, l, ha="center", va="center", fontsize=9, color=TINTA2)
    # destaca as colunas usadas (furos conectados)
    for c, cor in ((6, "#e0473f"), (8, "#e08a00"), (10, "#333333"), (11, "#7a4fd1"), (14, "#2a78d6")):
        ax.add_patch(FancyBboxPatch((c - 0.38, 5.55), 0.76, 4.9, boxstyle="round,pad=0,rounding_size=0.3",
                                    facecolor="none", edgecolor=cor, lw=1.4, linestyle=(0, (3, 2)), alpha=0.8))
    for c, cor in ((13, "#333333"), (16, "#1baf7a")):
        ax.add_patch(FancyBboxPatch((c - 0.38, -0.45), 0.76, 4.9, boxstyle="round,pad=0,rounding_size=0.3",
                                    facecolor="none", edgecolor=cor, lw=1.4, linestyle=(0, (3, 2)), alpha=0.8))

    def fio(furo, rotulo, cor, lado="cima"):
        x, y = pos(*furo)
        if lado == "cima":
            pontos = [(x, y), (x, 12.2), (x - 0.0, 12.2)]
            ax.plot([x, x], [y, 12.3], color=cor, lw=3.2, solid_capstyle="round")
            ax.text(x, 12.45, rotulo, ha="center", va="bottom", fontsize=10, color=TINTA, fontweight="bold")
        else:
            ax.plot([x, x], [y, -2.3], color=cor, lw=3.2, solid_capstyle="round")
            ax.text(x, -2.45, rotulo, ha="center", va="top", fontsize=10, color=TINTA, fontweight="bold")
        ax.add_patch(plt.Circle((x, y), 0.2, color=cor))

    def resistor(f1, f2, faixas, rotulo, dy=0.0):
        (x1, y1), (x2, y2) = pos(*f1), pos(*f2)
        xm, ym = (x1 + x2) / 2, (y1 + y2) / 2 + dy
        ax.plot([x1, xm - 0.55], [y1, ym], color="#8c8c8c", lw=1.6)
        ax.plot([xm + 0.55, x2], [ym, y2], color="#8c8c8c", lw=1.6)
        ax.add_patch(FancyBboxPatch((xm - 0.55, ym - 0.2), 1.1, 0.4, boxstyle="round,pad=0,rounding_size=0.18",
                                    facecolor="#e8d3a6", edgecolor="#a88c55", lw=1))
        for k, cor in enumerate(faixas):
            ax.add_patch(plt.Rectangle((xm - 0.4 + k * 0.22, ym - 0.2), 0.1, 0.4, facecolor=cor, edgecolor="none"))
        ax.text(xm, ym + 0.32, rotulo, ha="center", va="bottom", fontsize=9, color=TINTA, fontweight="bold")
        for x, y in ((x1, y1), (x2, y2)):
            ax.add_patch(plt.Circle((x, y), 0.12, color="#8c8c8c"))

    # Fios vindos do Arduino
    fio((6, "a"), "5V", "#e0473f")
    fio((8, "a"), "A0", "#e08a00")
    fio((10, "a"), "GND", "#333333")
    fio((14, "a"), "D7", "#2a78d6")
    fio((13, "j"), "GND\n(outro pino)", "#333333", lado="baixo")
    fio((16, "j"), "D8", "#1baf7a", lado="baixo")

    # LDR entre 6c e 8c
    (x1, y1), (x2, y2) = pos(6, "c"), pos(8, "c")
    ax.plot([x1, 6.6], [y1, y1 + 0.5], color="#8c8c8c", lw=1.6)
    ax.plot([x2, 7.4], [y2, y2 + 0.5], color="#8c8c8c", lw=1.6)
    ax.add_patch(plt.Circle((7, y1 + 0.55), 0.48, facecolor="#d9895c", edgecolor="#9a5530", lw=1.2))
    ax.plot([6.7, 7.3], [y1 + 0.55, y1 + 0.55], color="#7a3a18", lw=1.2)
    ax.text(7, y1 + 1.15, "LDR", ha="center", fontsize=9.5, fontweight="bold", color=TINTA)

    # Resistores
    resistor((8, "e"), (10, "e"), ["#7a4a1e", "#111111", "#e0782a", "#c9a227"], "10 kΩ", dy=-0.55)
    resistor((11, "e"), (14, "e"), ["#d23a2f", "#d23a2f", "#7a4a1e", "#c9a227"], "220 Ω", dy=-0.55)

    # LED: perna curta (cátodo) em 10c, perna longa (ânodo) em 11c
    (xc, yc), (xa, ya) = pos(10, "c"), pos(11, "c")
    ax.plot([xc, 10.3], [yc, yc + 0.6], color="#8c8c8c", lw=1.6)
    ax.plot([xa, 10.7], [ya, ya + 0.6], color="#8c8c8c", lw=1.6)
    ax.add_patch(plt.Circle((10.5, yc + 0.95), 0.45, facecolor="#ef4a42", edgecolor="#a3221c", lw=1.2))
    ax.text(11.5, yc + 1.25, "LED", ha="left", fontsize=9.5, fontweight="bold", color=TINTA)
    ax.text(11.5, yc + 0.55, "perna longa (+) → 11c\nperna curta (−) → 10c", ha="left", va="center",
            fontsize=7.8, color=TINTA2, bbox=dict(facecolor="#f4f2ec", edgecolor="none", pad=1))

    # Buzzer: − em 13h, + em 16h
    (xm, ym), (xp, yp) = pos(13, "h"), pos(16, "h")
    ax.add_patch(plt.Circle(((xm + xp) / 2, ym), 1.55, facecolor="#2b2b2b", edgecolor="#000000", lw=1.2, alpha=0.92))
    ax.add_patch(plt.Circle(((xm + xp) / 2, ym), 0.25, facecolor="#555555"))
    ax.text((xm + xp) / 2, ym + 0.75, "BUZZER", ha="center", fontsize=8.5, color="white", fontweight="bold")
    ax.text(xp - 0.05, ym - 0.6, "+", ha="center", fontsize=14, color="white", fontweight="bold")
    ax.text(xm + 0.05, ym - 0.6, "−", ha="center", fontsize=14, color="white", fontweight="bold")
    for x in (xm, xp):
        ax.add_patch(plt.Circle((x, ym), 0.13, color="#bbbbbb"))

    # Legenda de leitura
    ax.text(-6.3, 9.6, "Como ler:", fontsize=10.5, fontweight="bold", color=TINTA)
    ax.text(-6.3, 9.1, "• os 5 furos de uma mesma\n  coluna numerada (a–e)\n  são ligados entre si;\n"
                       "• o mesmo vale para f–j;\n• o sulco do meio separa\n  as duas metades;\n"
                       "• contornos tracejados =\n  colunas usadas.", fontsize=9, color=TINTA2, va="top")
    ax.text(-6.3, 3.6, "Ligações:", fontsize=10.5, fontweight="bold", color=TINTA)
    ax.text(-6.3, 3.1, "col. 6:  5V + LDR\ncol. 8:  A0 + LDR + 10 kΩ\ncol. 10: GND + 10 kΩ + LED(−)\n"
                       "col. 11: LED(+) + 220 Ω\ncol. 14: 220 Ω + D7\ncol. 13 (f–j): GND + buzzer(−)\n"
                       "col. 16 (f–j): D8 + buzzer(+)", fontsize=8.6, color=TINTA2, va="top", family="DejaVu Sans Mono")
    ax.text(6.5, 13.35, "Montagem na protoboard (mini 170 furos) — fios vão até o Arduino Uno",
            ha="center", fontsize=12, color=TINTA)
    fig.tight_layout()
    fig.savefig(SAIDA / "montagem_protoboard.png", dpi=200, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    protoboard()
    esquema()
    arquitetura()
    fluxograma()
    print(f"Figuras salvas em {SAIDA}")
