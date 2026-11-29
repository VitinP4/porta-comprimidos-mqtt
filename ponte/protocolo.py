"""Conversão entre o protocolo serial do Arduino e as mensagens MQTT (JSON).

Arduino -> PC (linhas de texto, campos separados por vírgula):
    HELLO,PORTA_COMPRIMIDOS,<versao>
    EVT,TAMPA,<ABERTA|FECHADA>,<adc>,<millis>
    EVT,DOSE,<TOMADA|ESQUECIDA>,<adc>,<millis>
    TEL,<adc>,<tampa>,<alarme>,<led>,<buzzer>
    ACK,<id>,<comando>,<OK|ERRO>

PC -> Arduino:
    CMD,<id>,<comando>
"""

from __future__ import annotations

import re

COMANDOS_VALIDOS = {
    "ALARME_ON",
    "ALARME_OFF",
    "LED_ON",
    "LED_OFF",
    "BUZZER_ON",
    "BUZZER_OFF",
    "STATUS",
}

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,16}$")


def linha_para_mensagem(linha: str, t_ponte: float) -> tuple[str, dict] | None:
    """Converte uma linha serial em (subtópico, carga JSON). Retorna None se a linha for inválida.

    t_ponte é o instante (time.time()) em que a ponte recebeu a linha pela serial.
    """
    partes = linha.strip().split(",")
    if not partes or not partes[0]:
        return None
    tipo = partes[0]

    try:
        if tipo == "HELLO" and len(partes) == 3:
            return "info", {"dispositivo": partes[1], "versao": partes[2], "t_ponte": t_ponte}

        if tipo == "EVT" and len(partes) == 5:
            _, categoria, valor, adc, millis = partes
            carga = {"adc": int(adc), "millis_arduino": int(millis), "t_ponte": t_ponte}
            if categoria == "TAMPA" and valor in ("ABERTA", "FECHADA"):
                carga["estado"] = valor.lower()
                return "sensor/tampa", carga
            if categoria == "DOSE" and valor in ("TOMADA", "ESQUECIDA"):
                carga["evento"] = "dose_" + valor.lower()
                return "evento", carga
            return None

        if tipo == "TEL" and len(partes) == 6:
            adc, tampa, alarme, led, buzzer = (int(p) for p in partes[1:])
            return "telemetria", {
                "adc": adc,
                "tampa": "aberta" if tampa else "fechada",
                "alarme": bool(alarme),
                "led": bool(led),
                "buzzer": bool(buzzer),
                "t_ponte": t_ponte,
            }

        if tipo == "ACK" and len(partes) == 4:
            _, id_cmd, comando, resultado = partes
            return "ack", {
                "id": id_cmd,
                "comando": comando,
                "ok": resultado == "OK",
                "t_ponte": t_ponte,
            }
    except ValueError:
        return None
    return None


def comando_para_linha(id_cmd: str, comando: str) -> str | None:
    """Monta a linha serial de um comando. Retorna None se o comando ou id forem inválidos."""
    comando = comando.strip().upper()
    if comando not in COMANDOS_VALIDOS or not _ID_RE.match(id_cmd):
        return None
    return f"CMD,{id_cmd},{comando}\n"
