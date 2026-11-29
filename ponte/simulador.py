"""Arduino simulado: imita o firmware para testar a ponte e o MQTT sem hardware.

Serve só para desenvolvimento. As medições do artigo devem ser feitas com o Arduino real.
A tampa "abre" e "fecha" sozinha a cada 15 s.
"""

from __future__ import annotations

import threading
import time


class ArduinoSimulado:
    def __init__(self) -> None:
        self._saida = bytearray()
        self._trava = threading.Lock()
        self._entrada = b""
        self.inicio = time.monotonic()
        self.tampa_aberta = False
        self.alarme = False
        self.led = False
        self.buzzer = False
        self.adc = 120
        self._ultima_tel = 0.0
        self._ultima_tampa = time.monotonic()
        self._emitir("HELLO,PORTA_COMPRIMIDOS,1.0-sim")

    def _millis(self) -> int:
        return int((time.monotonic() - self.inicio) * 1000)

    def _emitir(self, linha: str) -> None:
        with self._trava:
            self._saida += (linha + "\n").encode("ascii")

    def _tel(self) -> None:
        self._emitir(
            f"TEL,{self.adc},{int(self.tampa_aberta)},{int(self.alarme)},{int(self.led)},{int(self.buzzer)}"
        )

    def _tick(self) -> None:
        agora = time.monotonic()
        if agora - self._ultima_tampa >= 15:
            self._ultima_tampa = agora
            self.tampa_aberta = not self.tampa_aberta
            self.adc = 780 if self.tampa_aberta else 120
            estado = "ABERTA" if self.tampa_aberta else "FECHADA"
            self._emitir(f"EVT,TAMPA,{estado},{self.adc},{self._millis()}")
            if self.tampa_aberta and self.alarme:
                self.alarme = self.led = self.buzzer = False
                self._emitir(f"EVT,DOSE,TOMADA,{self.adc},{self._millis()}")
        if agora - self._ultima_tel >= 5:
            self._ultima_tel = agora
            self._tel()

    def write(self, dados: bytes) -> int:
        self._entrada += dados
        while b"\n" in self._entrada:
            linha, self._entrada = self._entrada.split(b"\n", 1)
            partes = linha.decode().strip().split(",")
            if len(partes) != 3 or partes[0] != "CMD":
                continue
            _, id_cmd, cmd = partes
            ok = True
            if cmd == "ALARME_ON":
                self.alarme = self.led = self.buzzer = True
            elif cmd == "ALARME_OFF":
                self.alarme = self.led = self.buzzer = False
            elif cmd in ("LED_ON", "LED_OFF"):
                self.led = cmd == "LED_ON"
            elif cmd in ("BUZZER_ON", "BUZZER_OFF"):
                self.buzzer = cmd == "BUZZER_ON"
            elif cmd == "STATUS":
                self._tel()
            else:
                ok = False
            self._emitir(f"ACK,{id_cmd},{cmd},{'OK' if ok else 'ERRO'}")
        return len(dados)

    def read(self, n: int) -> bytes:
        self._tick()
        with self._trava:
            if self._saida:
                dados = bytes(self._saida[:n])
                del self._saida[:n]
                return dados
        time.sleep(0.01)
        return b""

    def close(self) -> None:
        pass
