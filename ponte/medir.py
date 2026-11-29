"""Mede os tempos de resposta pedidos no item 7 do trabalho (4 medições por sensor/atuador).

Rode NO MESMO PC da ponte (os dois usam o mesmo relógio), com a ponte já ligada ao Arduino real:

    python medir.py atuadores      # envia 4x LED_ON e 4x BUZZER_ON pelo MQTT
    python medir.py sensor         # você abre a tampa 4 vezes (o script avisa quando)

Definições:
  * Atuador: t(ACK chegou na ponte) - t(comando publicado no broker).
    O Arduino só envia o ACK depois de mudar o pino, então isso cobre
    publicação -> broker -> ponte -> serial -> acionamento do pino -> ACK pela serial.
  * Sensor: t(mensagem recebida do broker por este cliente) - t(linha da detecção chegou na ponte).
    Cobre ponte -> broker na internet -> cliente assinante.

Os resultados são acrescentados em ../resultados/medicoes.csv.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import threading
import time
import uuid
from pathlib import Path

import paho.mqtt.client as mqtt

ARQUIVO = Path(__file__).resolve().parent.parent / "resultados" / "medicoes.csv"
ATUADORES = {"LED": ("LED_ON", "LED_OFF"), "Buzzer": ("BUZZER_ON", "BUZZER_OFF")}


class Medidor:
    def __init__(self, args: argparse.Namespace) -> None:
        self.base = f"{args.prefixo}/{args.id}"
        self.acks: dict[str, dict] = {}
        self.eventos_tampa: list[tuple[float, dict]] = []
        self.simulado = False
        self.cond = threading.Condition()
        self.conectado = threading.Event()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"medidor-{uuid.uuid4().hex[:6]}")
        self.c.on_connect = self._conectou
        self.c.on_message = self._mensagem
        self.c.connect(args.broker, args.porta_mqtt, keepalive=30)
        self.c.loop_start()
        if not self.conectado.wait(30):
            raise SystemExit("Não conectou ao broker em 30 s. Verifique a internet e tente de novo.")
        time.sleep(1)  # recebe mensagens retidas (info)

    def _conectou(self, c, *_):
        c.subscribe([(f"{self.base}/ack", 1), (f"{self.base}/sensor/tampa", 1), (f"{self.base}/info", 1)])
        self.conectado.set()

    def _mensagem(self, _c, _u, msg):
        t_recebido = time.time()
        try:
            dados = json.loads(msg.payload)
        except json.JSONDecodeError:
            return
        with self.cond:
            if msg.topic.endswith("/ack"):
                self.acks[dados.get("id", "")] = dados
            elif msg.topic.endswith("/sensor/tampa"):
                self.eventos_tampa.append((t_recebido, dados))
            elif msg.topic.endswith("/info"):
                self.simulado = str(dados.get("versao", "")).endswith("-sim")
            self.cond.notify_all()

    def comando(self, cmd: str) -> tuple[float, float, float]:
        """Publica um comando e espera o ACK. Retorna (atuador_ms, ida_e_volta_ms, t0)."""
        id_cmd = uuid.uuid4().hex[:8]
        t0 = time.time()
        self.c.publish(f"{self.base}/cmd", json.dumps({"id": id_cmd, "comando": cmd}), qos=1)
        with self.cond:
            if not self.cond.wait_for(lambda: id_cmd in self.acks, timeout=10):
                raise SystemExit(f"Sem ACK para {cmd} em 10 s. A ponte está rodando?")
            ack = self.acks[id_cmd]
        t_volta = time.time()
        return (ack["t_ponte"] - t0) * 1000, (t_volta - t0) * 1000, t0


def salvar(linhas: list[dict]) -> None:
    ARQUIVO.parent.mkdir(exist_ok=True)
    novo = not ARQUIVO.exists()
    with ARQUIVO.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["num", "sensor_atuador", "tempo_ms", "ida_e_volta_ms", "data_hora", "modo"])
        if novo:
            w.writeheader()
        w.writerows(linhas)
    print(f"\nSalvo em {ARQUIVO}")


def medir_atuadores(m: Medidor, n: int) -> list[dict]:
    linhas = []
    for nome, (ligar, desligar) in ATUADORES.items():
        print(f"\n== {nome} ==")
        tempos = []
        for i in range(1, n + 1):
            ms, ida_volta, t0 = m.comando(ligar)
            tempos.append(ms)
            print(f"  medida {i}: {ms:7.1f} ms até o acionamento (ida e volta {ida_volta:.1f} ms)")
            linhas.append({
                "num": i, "sensor_atuador": f"{nome} (atuador)", "tempo_ms": f"{ms:.1f}",
                "ida_e_volta_ms": f"{ida_volta:.1f}",
                "data_hora": dt.datetime.fromtimestamp(t0).isoformat(timespec="seconds"),
                "modo": "simulado" if m.simulado else "real",
            })
            time.sleep(1.5)
            m.comando(desligar)
            time.sleep(1.5)
        print(f"  média {nome}: {sum(tempos) / len(tempos):.1f} ms")
    return linhas


def medir_sensor(m: Medidor, n: int) -> list[dict]:
    linhas, tempos = [], []
    print("\n== LDR (sensor da tampa) ==")
    for i in range(1, n + 1):
        with m.cond:
            m.eventos_tampa.clear()
        print(f"  medida {i}: ABRA a tampa agora (espera até 60 s)...")
        with m.cond:
            ok = m.cond.wait_for(
                lambda: any(d.get("estado") == "aberta" for _, d in m.eventos_tampa), timeout=60
            )
            if not ok:
                raise SystemExit("Nenhuma abertura detectada em 60 s")
            t_rec, dados = next((t, d) for t, d in m.eventos_tampa if d.get("estado") == "aberta")
        ms = (t_rec - dados["t_ponte"]) * 1000
        tempos.append(ms)
        print(f"           {ms:7.1f} ms da detecção até chegar no cliente MQTT (adc={dados['adc']})")
        linhas.append({
            "num": i, "sensor_atuador": "LDR (sensor)", "tempo_ms": f"{ms:.1f}", "ida_e_volta_ms": "",
            "data_hora": dt.datetime.fromtimestamp(t_rec).isoformat(timespec="seconds"),
            "modo": "simulado" if m.simulado else "real",
        })
        print("           agora FECHE a tampa.")
        time.sleep(4)
    print(f"  média LDR: {sum(tempos) / len(tempos):.1f} ms")
    return linhas


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("o_que", choices=["atuadores", "sensor"])
    p.add_argument("-n", type=int, default=4, help="medições por item (padrão 4)")
    p.add_argument("--broker", default="broker.hivemq.com")
    p.add_argument("--porta-mqtt", dest="porta_mqtt", type=int, default=1883)
    p.add_argument("--prefixo", default="mackenzie/portacomprimidos")
    p.add_argument("--id", default="caixa01")
    args = p.parse_args()

    m = Medidor(args)
    if m.simulado:
        print("ATENÇÃO: a ponte está em MODO SIMULADO. Estes números NÃO valem para o artigo.")
    linhas = medir_atuadores(m, args.n) if args.o_que == "atuadores" else medir_sensor(m, args.n)
    salvar(linhas)
    m.c.loop_stop()
    m.c.disconnect()


if __name__ == "__main__":
    main()
