"""Ponte serial-USB <-> MQTT do porta-comprimidos inteligente.

O Arduino Uno não tem Wi-Fi. Este programa roda no PC ligado ao Arduino pela USB e:
  * lê as linhas que o Arduino envia pela serial, converte para JSON e publica no broker MQTT;
  * assina o tópico de comandos, converte cada comando para a linha serial e envia ao Arduino;
  * dispara o lembrete (ALARME_ON) nos horários configurados em --horarios.

Uso:
    python ponte_mqtt.py --porta COM3 --horarios 08:00,20:00
    python ponte_mqtt.py --simulado          # sem Arduino, só para testar o MQTT

Tópicos (BASE = <prefixo>/<id_dispositivo>):
    BASE/status         online/offline (retido; "offline" é a Last Will)
    BASE/sensor/tampa   {"estado": "aberta"|"fechada", "adc", "millis_arduino", "t_ponte"}
    BASE/evento         {"evento": "dose_tomada"|"dose_esquecida"|"lembrete_disparado", ...}
    BASE/telemetria     {"adc", "tampa", "alarme", "led", "buzzer", "t_ponte"}   (a cada 5 s)
    BASE/ack            {"id", "comando", "ok", "t_ponte"}
    BASE/cmd            (assinado) "ALARME_ON" ou {"id": "abc", "comando": "ALARME_ON"}
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import queue
import sys
import threading
import time
import uuid

import paho.mqtt.client as mqtt

from protocolo import COMANDOS_VALIDOS, comando_para_linha, linha_para_mensagem


def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {msg}", flush=True)


class Ponte:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.base = f"{args.prefixo}/{args.id}"
        self.fila_serial: queue.Queue[str] = queue.Queue()
        self.parar = threading.Event()
        self.horarios_disparados: set[str] = set()

        if args.simulado:
            from simulador import ArduinoSimulado

            self.serial = ArduinoSimulado()
            log("MODO SIMULADO: nenhum Arduino real conectado (não use para as medições do artigo)")
        else:
            import serial

            self.serial = serial.Serial(args.porta, 57600, timeout=0.1)
            time.sleep(2)  # o Uno reinicia ao abrir a porta serial
            log(f"Serial aberta em {args.porta} (57600 bps)")

        self.cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"ponte-{args.id}-{uuid.uuid4().hex[:6]}",
        )
        if args.usuario:
            self.cliente.username_pw_set(args.usuario, args.senha)
        if args.tls:
            self.cliente.tls_set()
        self.cliente.will_set(f"{self.base}/status", "offline", qos=1, retain=True)
        self.cliente.on_connect = self.ao_conectar
        self.cliente.on_message = self.ao_receber
        self.cliente.on_disconnect = lambda *a: log("MQTT desconectado; tentando reconectar...")
        self.cliente.reconnect_delay_set(min_delay=1, max_delay=30)

    # ---------- MQTT ----------
    def ao_conectar(self, cliente, _userdata, _flags, reason_code, _props) -> None:
        if reason_code.is_failure:
            log(f"Falha ao conectar no broker: {reason_code}")
            return
        log(f"Conectado ao broker {self.args.broker}:{self.args.porta_mqtt}")
        cliente.subscribe(f"{self.base}/cmd", qos=1)
        cliente.publish(f"{self.base}/status", "online", qos=1, retain=True)
        log(f"Assinando {self.base}/cmd")

    def ao_receber(self, _cliente, _userdata, msg) -> None:
        texto = msg.payload.decode("utf-8", errors="replace").strip()
        id_cmd = uuid.uuid4().hex[:8]
        comando = texto
        if texto.startswith("{"):
            try:
                dados = json.loads(texto)
                comando = str(dados.get("comando", ""))
                id_cmd = str(dados.get("id", id_cmd))
            except json.JSONDecodeError:
                comando = ""
        linha = comando_para_linha(id_cmd, comando)
        if linha is None:
            log(f"Comando inválido ignorado: {texto!r} (válidos: {sorted(COMANDOS_VALIDOS)})")
            return
        self.fila_serial.put(linha)
        log(f"MQTT -> serial: {linha.strip()}")

    def publicar(self, subtopico: str, carga: dict, retido: bool = False) -> None:
        topico = f"{self.base}/{subtopico}"
        self.cliente.publish(topico, json.dumps(carga, ensure_ascii=False), qos=1, retain=retido)
        log(f"serial -> MQTT: {topico} {carga}")

    # ---------- Serial ----------
    def laco_serial(self) -> None:
        pendente = b""
        while not self.parar.is_set():
            try:
                while True:
                    linha_saida = self.fila_serial.get_nowait()
                    self.serial.write(linha_saida.encode("ascii"))
            except queue.Empty:
                pass

            dados = self.serial.read(256)
            if not dados:
                continue
            pendente += dados
            while b"\n" in pendente:
                bruta, pendente = pendente.split(b"\n", 1)
                t_ponte = time.time()  # instante de chegada da linha no PC
                linha = bruta.decode("ascii", errors="replace").strip()
                if not linha:
                    continue
                convertida = linha_para_mensagem(linha, t_ponte)
                if convertida is None:
                    log(f"Linha serial fora do protocolo: {linha!r}")
                    continue
                subtopico, carga = convertida
                self.publicar(subtopico, carga, retido=subtopico in ("telemetria", "info"))

    # ---------- Agenda de lembretes ----------
    def laco_agenda(self) -> None:
        horarios = [h.strip() for h in self.args.horarios.split(",") if h.strip()]
        if horarios:
            log(f"Lembretes agendados: {', '.join(horarios)}")
        while not self.parar.wait(1):
            agora = dt.datetime.now()
            hhmm = agora.strftime("%H:%M")
            chave = f"{agora.date()} {hhmm}"
            if hhmm in horarios and chave not in self.horarios_disparados:
                self.horarios_disparados.add(chave)
                linha = comando_para_linha(uuid.uuid4().hex[:8], "ALARME_ON")
                self.fila_serial.put(linha)
                self.publicar("evento", {"evento": "lembrete_disparado", "horario": hhmm, "t_ponte": time.time()})

    def executar(self) -> None:
        self.cliente.connect_async(self.args.broker, self.args.porta_mqtt, keepalive=30)
        self.cliente.loop_start()
        threading.Thread(target=self.laco_agenda, daemon=True).start()
        log(f"Tópico base: {self.base}  (Ctrl+C para sair)")
        try:
            self.laco_serial()
        except KeyboardInterrupt:
            pass
        finally:
            self.parar.set()
            self.cliente.publish(f"{self.base}/status", "offline", qos=1, retain=True).wait_for_publish(3)
            self.cliente.loop_stop()
            self.cliente.disconnect()
            self.serial.close()
            log("Ponte encerrada")


def desligar_modo_selecao_do_console() -> None:
    """No Windows, clicar na janela do cmd ativa a "Edição Rápida" e PAUSA o programa até apertar Esc.
    Desligamos esse modo para a ponte nunca congelar durante a demonstração."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        k32 = ctypes.windll.kernel32
        h = k32.GetStdHandle(-10)  # STD_INPUT_HANDLE
        modo = ctypes.c_uint32()
        if k32.GetConsoleMode(h, ctypes.byref(modo)):
            k32.SetConsoleMode(h, (modo.value & ~0x0040) | 0x0080)  # tira QUICK_EDIT, mantém EXTENDED_FLAGS
    except Exception:
        pass


def main() -> None:
    desligar_modo_selecao_do_console()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--porta", default="COM3", help="porta serial do Arduino (ex.: COM3)")
    p.add_argument("--simulado", action="store_true", help="usa um Arduino simulado (teste sem hardware)")
    p.add_argument("--broker", default="broker.hivemq.com")
    p.add_argument("--porta-mqtt", dest="porta_mqtt", type=int, default=1883)
    p.add_argument("--usuario", default=None)
    p.add_argument("--senha", default=None)
    p.add_argument("--tls", action="store_true", help="usar TLS (normalmente com --porta-mqtt 8883)")
    p.add_argument("--prefixo", default="mackenzie/portacomprimidos")
    p.add_argument("--id", default="caixa01", help="identificador do dispositivo no tópico")
    p.add_argument("--horarios", default="", help="horários do lembrete, ex.: 08:00,20:00")
    args = p.parse_args()

    try:
        Ponte(args).executar()
    except Exception as erro:  # mensagem amigável para porta errada etc.
        log(f"Erro: {erro}")
        sys.exit(1)


if __name__ == "__main__":
    main()
