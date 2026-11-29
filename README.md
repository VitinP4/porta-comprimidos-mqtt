# Porta-comprimidos inteligente com lembrete de medicação (IoT + MQTT)

Projeto final da disciplina de IoT — Universidade Presbiteriana Mackenzie (EaD), Análise e Desenvolvimento de Sistemas.
Tema alinhado à **ODS 3 – Saúde e bem-estar**: ajudar pessoas (principalmente idosos e pacientes crônicos) a tomar
o remédio na hora certa e avisar um cuidador, pela internet, se a dose foi tomada ou esquecida.

> **Vídeo-demonstração:** https://youtu.be/zUB_uNMML2w
> **Autor:** Victor Nascimento Arruda (TIA 10441622) · **Disciplina:** Objetos Inteligentes Conectados · **Professor:** Wallace Rodrigues de Santana

## Como funciona

1. Um **LDR** fica dentro da caixinha de comprimidos. Com a tampa fechada está escuro; ao abrir, entra luz.
2. Na hora do remédio (horário agendado ou comando remoto), o **LED** e o **buzzer** piscam/bipam.
3. Quando a pessoa abre a caixa, o Arduino detecta a luz, **desliga o alarme** e publica `dose_tomada`.
   Se ninguém abrir em 10 minutos, publica `dose_esquecida`.
4. Tudo passa por um **broker MQTT na internet** (TCP/IP). O cuidador acompanha os eventos e pode enviar comandos
   (ligar/desligar alarme, LED ou buzzer) de qualquer lugar, com um cliente MQTT (MQTT Explorer, app *IoT MQTT Panel*
   ou o cliente web da HiveMQ).

![Arquitetura](docs/img/arquitetura.png)

O Arduino Uno não tem Wi-Fi. Por isso, um programa em Python no PC (`ponte/ponte_mqtt.py`) faz a **ponte serial-USB ⇄ MQTT**:
lê as linhas do Arduino, converte para JSON e publica; assina o tópico de comandos e repassa ao Arduino.

## Hardware

| Componente | Qtd | Função | Ligação |
|---|---|---|---|
| Arduino Uno R3 (compatível, ATmega328P) | 1 | Microcontrolador | USB ao PC |
| LDR 5 mm (GL5528) | 1 | **Sensor**: tampa aberta/fechada | 5V → LDR → A0 |
| Resistor 10 kΩ 1/4 W | 1 | Divisor de tensão do LDR | A0 → 10 kΩ → GND |
| LED vermelho 5 mm | 1 | **Atuador** visual | D7 → 220 Ω → LED → GND |
| Resistor 220 Ω 1/4 W | 1 | Limita a corrente do LED (~14 mA) | em série com o LED |
| Buzzer ativo 5 V | 1 | **Atuador** sonoro | D8 → (+) buzzer (−) → GND |
| Protoboard + jumpers | 1 | Montagem sem solda | — |
| Caixinha de comprimidos opaca | 1 | Recebe o LDR (furo/ fita no fundo) | — |
| PC com Windows/Linux e internet | 1 | Roda a ponte MQTT | — |

![Esquema elétrico](docs/img/esquema_eletrico.png)

![Montagem na protoboard](docs/img/montagem_protoboard.png)

Passo a passo da montagem: [docs/guia_montagem.md](docs/guia_montagem.md).

**Divisor do LDR:** `V(A0) = 5 V × 10 kΩ / (R_LDR + 10 kΩ)`. No escuro o LDR passa de centenas de kΩ (V(A0) baixo);
com luz cai para poucos kΩ (V(A0) alto). O firmware usa **histerese**: abre acima de `LIMIAR_ABRE` e fecha abaixo de
`LIMIAR_FECHA`, evitando oscilação.

**Montagem na caixa:** faça um furo pequeno na lateral/fundo da caixinha, passe o LDR de dentro para fora e
prenda com fita isolante; os fios vão até a protoboard. Vede frestas para a tampa fechada ficar realmente escura.

## Software

```
firmware/porta_comprimidos/porta_comprimidos.ino   firmware do Arduino Uno (Arduino IDE 2)
ponte/protocolo.py      conversão serial ⇄ JSON (funções puras)
ponte/ponte_mqtt.py     ponte serial-USB ⇄ MQTT + agenda de lembretes
ponte/simulador.py      Arduino simulado (só para testar sem hardware)
ponte/medir.py          mede os tempos de resposta (sensor e atuadores)
ponte/grafico.py        gera tabela e gráfico das medições
docs/gerar_diagramas.py gera esquema elétrico, arquitetura e fluxograma
resultados/             medicoes.csv, tabela_tempos.md, tempos_resposta.png
```

![Fluxograma](docs/img/fluxograma.png)

### Passo a passo para reproduzir

1. **Firmware:** abra `firmware/porta_comprimidos/porta_comprimidos.ino` na Arduino IDE 2, selecione
   *Arduino Uno* e a porta COM, e clique em *Carregar*.
2. **Calibrar o LDR:** abra o Monitor Serial (57600 bps). As linhas `TEL,<adc>,...` aparecem a cada 5 s.
   Anote o `adc` com a tampa fechada e aberta e ajuste `LIMIAR_ABRE`/`LIMIAR_FECHA` entre os dois valores.
   **Feche o Monitor Serial** antes do passo 4 (a porta só pode ser usada por um programa).
3. **Python 3.10+:** `pip install -r requirements.txt`
4. **Ponte:** `cd ponte` e `python ponte_mqtt.py --porta COM3 --horarios 08:00,20:00`
   (troque `COM3` pela porta do Arduino; veja no Gerenciador de Dispositivos).
5. **Acompanhar/comandar:** em um cliente MQTT, conecte em `broker.hivemq.com:1883`, assine
   `mackenzie/portacomprimidos/caixa01/#` e publique `ALARME_ON` em `mackenzie/portacomprimidos/caixa01/cmd`.
6. **Medir tempos:** com a ponte rodando, em outro terminal: `python medir.py atuadores` e `python medir.py sensor`;
   depois `python grafico.py`.

Teste sem hardware: `python ponte_mqtt.py --simulado` (as medições ficam marcadas como simuladas e não valem como resultado).

## Interfaces e protocolos

### Serial USB (Arduino ⇄ PC) — 57600 bps, 8N1, texto, uma mensagem por linha

| Direção | Linha | Significado |
|---|---|---|
| Arduino → PC | `HELLO,PORTA_COMPRIMIDOS,1.0` | Inicialização |
| Arduino → PC | `EVT,TAMPA,ABERTA\|FECHADA,<adc>,<millis>` | Mudança da tampa (sensor) |
| Arduino → PC | `EVT,DOSE,TOMADA\|ESQUECIDA,<adc>,<millis>` | Resultado do lembrete |
| Arduino → PC | `TEL,<adc>,<tampa>,<alarme>,<led>,<buzzer>` | Telemetria a cada 5 s |
| Arduino → PC | `ACK,<id>,<comando>,OK\|ERRO` | Confirmação **após** acionar o atuador |
| PC → Arduino | `CMD,<id>,<comando>` | Comando (`ALARME_ON/OFF`, `LED_ON/OFF`, `BUZZER_ON/OFF`, `STATUS`) |

### MQTT (PC ⇄ broker ⇄ clientes) — MQTT 3.1.1 sobre TCP/IP

Broker padrão: `broker.hivemq.com`, porta `1883` (público, sem senha — use só para testes; para uso real,
use um broker com usuário/senha e TLS: `--usuario --senha --tls --porta-mqtt 8883`).
Base dos tópicos: `mackenzie/portacomprimidos/<id>` (padrão `caixa01`).

| Tópico | Sentido | QoS | Retido | Exemplo de carga |
|---|---|---|---|---|
| `…/status` | ponte → clientes | 1 | sim | `online` / `offline` (Last Will) |
| `…/sensor/tampa` | ponte → clientes | 1 | não | `{"estado":"aberta","adc":812,"millis_arduino":53120,"t_ponte":1764420000.12}` |
| `…/evento` | ponte → clientes | 1 | não | `{"evento":"dose_tomada","adc":790,...}` / `lembrete_disparado` / `dose_esquecida` |
| `…/telemetria` | ponte → clientes | 1 | sim | `{"adc":95,"tampa":"fechada","alarme":false,"led":false,"buzzer":false,...}` |
| `…/ack` | ponte → clientes | 1 | não | `{"id":"a1b2c3d4","comando":"LED_ON","ok":true,"t_ponte":...}` |
| `…/cmd` | clientes → ponte | 1 | não | `ALARME_ON` ou `{"id":"a1b2c3d4","comando":"ALARME_ON"}` |

### Como os tempos são medidos (`ponte/medir.py`)

`medir.py` roda no mesmo PC da ponte, então os dois usam o mesmo relógio.
- **Atuador:** `t(ACK chegou na ponte) − t(comando publicado)`. Como o Arduino só envia o ACK depois de mudar o pino,
  o valor cobre publicação → broker na internet → ponte → serial → acionamento.
- **Sensor:** `t(mensagem recebida do broker pelo cliente) − t(linha da detecção chegou na ponte)`, isto é,
  ponte → broker na internet → cliente assinante.

## Resultados

Medições feitas em 29/11/2026 com o protótipo real, broker público `broker.hivemq.com` e 4 medições por item
(dados brutos em [`resultados/medicoes.csv`](resultados/medicoes.csv)):

| Sensor/atuador | Medida 1 | Medida 2 | Medida 3 | Medida 4 | **Média** |
|---|---|---|---|---|---|
| LDR (sensor → cliente MQTT) | 200,5 ms | 268,1 ms | 503,3 ms | 460,5 ms | **358,1 ms** |
| LED (comando → acionamento) | 448,6 ms | 340,9 ms | 387,5 ms | 423,7 ms | **400,2 ms** |
| Buzzer (comando → acionamento) | 341,0 ms | 416,5 ms | 378,0 ms | 418,6 ms | **388,5 ms** |

![Tempos de resposta](resultados/tempos_resposta.png)

Calibração do LDR no protótipo: luz ambiente ≈ 594 (dia) a 275 (fim de tarde), coberto 20–35 →
`LIMIAR_ABRE = 150`, `LIMIAR_FECHA = 80`.

Registros reais: [`resultados/log_ponte.txt`](resultados/log_ponte.txt) e
[`resultados/log_cliente_mqtt.txt`](resultados/log_cliente_mqtt.txt).

![Protótipo montado](docs/img/fotos/prototipo_montado.jpg)

## Problemas conhecidos

- **Placa compatível com chip CH340 não grava** ("dispositivo conectado ao sistema não está funcionando" /
  `cannot set com-state`): os drivers CH340 3.9 e 4.0 do Windows não funcionam com alguns chips de placas compatíveis.
  Instale o driver **3.5.2019.1** (Catálogo do Microsoft Update) pelo Gerenciador de Dispositivos →
  Atualizar driver → Procurar no computador → Com Disco.
- **Caracteres perdidos na serial a 115200 bps:** por isso o projeto usa **57600 bps**.

## Licença

MIT.
