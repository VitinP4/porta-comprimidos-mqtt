# ROTEIRO DO VÍDEO — Porta-comprimidos inteligente (passo a passo, com as falas)

Duração alvo: 7 a 9 minutos. Leia as falas com naturalidade; não precisa decorar palavra por palavra.
Regras do professor: rosto visível, se identificar, falar (vídeo não pode ser mudo), mostrar o MQTT em detalhes.
Publicar no YouTube como **NÃO LISTADO**.

---------------------------------------------------------------------------------------------------

## PARTE 0 — PREPARAÇÃO (antes de apertar "gravar")

1. Arduino ligado na USB. Feche Arduino IDE / Monitor Serial.
2. Pasta `Desktop\ENTREGA_FINAL_IOT` → dois cliques em **1 - INICIAR PONTE MQTT.bat**.
   Espere aparecer "Conectado ao broker broker.hivemq.com:1883". Deixe a janela aberta.
3. Dois cliques em **2 - Painel MQTT (HiveMQ).url**:
   - Host `broker.hivemq.com` · Port `8884` · SSL marcado → **Connect**
   - Add New Topic Subscription → `mackenzie/portacomprimidos/caixa01/#` → **Subscribe**
   - Publish → Topic: `mackenzie/portacomprimidos/caixa01/cmd`
4. Deixe abertos (para mostrar depois):
   - o código `Desktop\porta-comprimidos-mqtt\firmware\porta_comprimidos\porta_comprimidos.ino` (Bloco de Notas ou Arduino IDE)
   - o código `Desktop\porta-comprimidos-mqtt\ponte\ponte_mqtt.py`
   - as imagens `Desktop\porta-comprimidos-mqtt\docs\img\arquitetura.png` e `esquema_eletrico.png`
   - o gráfico `Desktop\porta-comprimidos-mqtt\resultados\tempos_resposta.png`
   - o GitHub: https://github.com/VitinP4/porta-comprimidos-mqtt
5. Gravação: OBS Studio ou Xbox Game Bar (**Win + Alt + R** começa/para) com a webcam ligada,
   OU celular filmando a tela e a protoboard. Teste o áudio antes.
6. Deixe o LDR descoberto (sem sombra) no início.

---------------------------------------------------------------------------------------------------

## PARTE 1 — APRESENTAÇÃO (≈ 30 s) · mostrar: SEU ROSTO

> "Olá, professor Wallace. Meu nome é Victor Nascimento Arruda, TIA 10441622, do curso de Análise e
> Desenvolvimento de Sistemas, disciplina Objetos Inteligentes Conectados. Este é o meu projeto final,
> feito individualmente: um porta-comprimidos inteligente com lembrete de medicação e monitoramento
> remoto usando o protocolo MQTT."

---------------------------------------------------------------------------------------------------

## PARTE 2 — O PROBLEMA E A ODS 3 (≈ 40 s) · mostrar: seu rosto ou o artigo aberto

> "O projeto está alinhado à ODS 3, Saúde e Bem-estar. Um problema muito comum é a pessoa esquecer de
> tomar o remédio, principalmente idosos e quem tem doença crônica. A Organização Mundial da Saúde aponta
> que só cerca de metade dos pacientes com tratamento de longo prazo segue o tratamento corretamente.
> A ideia é: na hora do remédio a caixinha avisa com luz e som, detecta quando a pessoa abriu a caixa
> e avisa um familiar ou cuidador pela internet se a dose foi tomada ou esquecida."

---------------------------------------------------------------------------------------------------

## PARTE 3 — HARDWARE (≈ 1 min 30 s) · mostrar: A PROTOBOARD DE PERTO (aponte cada peça)

> "Agora o hardware. Esta é a placa Arduino Uno, que faz o controle local."

(aponte o LDR)
> "Este é o sensor, um LDR, que é um resistor que muda com a luz. Ele fica dentro da caixa de remédio:
> com a tampa fechada fica escuro; quando a pessoa abre a tampa, entra luz. Ele está ligado num divisor
> de tensão com este resistor de 10 quilo-ohms, entre o 5 volts e a entrada analógica A0. O Arduino lê
> um valor de 0 a 1023: no claro deu entre uns 270 e 600, dependendo da luz, e tapado fica entre 20 e 35."

(aponte o LED)
> "Este é o primeiro atuador, um LED, ligado no pino digital 7 com um resistor de 220 ohms para limitar
> a corrente."

(aponte o buzzer)
> "E este é o segundo atuador, um buzzer ativo, ligado no pino 8. Ele apita quando o pino fica em nível
> alto."

(aponte o cabo USB)
> "O Arduino Uno não tem Wi-Fi. Por isso ele fica ligado por este cabo USB ao computador, e um programa
> em Python que eu desenvolvi faz a ponte entre a porta serial e a internet."

---------------------------------------------------------------------------------------------------

## PARTE 4 — ARQUITETURA E MQTT (≈ 1 min 15 s) · mostrar: arquitetura.png

> "Esta é a arquitetura. O sensor e os atuadores estão ligados no Arduino. O Arduino conversa com o
> computador pela USB, a 57600 bps, mandando linhas de texto, por exemplo 'EVT,TAMPA,ABERTA'.
> O programa ponte_mqtt.py converte essas linhas em mensagens JSON e publica no broker MQTT público da
> HiveMQ, o broker.hivemq.com, na porta 1883, pela internet via TCP/IP."

> "O MQTT funciona no modelo publicação e assinatura: quem envia publica num tópico, o broker recebe e
> entrega para todo mundo que assinou aquele tópico. O cuidador assina os tópicos do dispositivo e
> recebe tudo em tempo real; e para mandar uma ordem, ele publica no tópico 'cmd', que a ponte assina e
> repassa para o Arduino."

> "Os tópicos são: sensor/tampa, com a tampa aberta ou fechada; evento, com dose tomada ou esquecida;
> telemetria a cada 5 segundos; ack, que confirma cada comando; status, que mostra online ou offline;
> e cmd, para os comandos. Uso QoS 1, que garante a entrega, e o Last Will, que avisa 'offline' se a
> ponte cair."

---------------------------------------------------------------------------------------------------

## PARTE 5 — O CÓDIGO (≈ 1 min 15 s) · mostrar: porta_comprimidos.ino e depois ponte_mqtt.py

(no firmware, role até `LIMIAR_ABRE`)
> "No código do Arduino, aqui estão os limites do sensor: acima de 150 a tampa está aberta, abaixo de
> 80 está fechada. Esses dois limites diferentes são uma histerese, para o estado não ficar oscilando."

(role até a função `lerSensor`)
> "A função lerSensor lê o LDR a cada 20 milissegundos. Se a tampa abriu durante o alarme, ele para o
> alarme e envia o evento DOSE,TOMADA."

(role até a função `tratarComando`)
> "A função tratarComando recebe os comandos, como ALARME_ON ou LED_ON, aciona o pino e só depois
> responde com um ACK. Isso confirma que o atuador realmente foi acionado."

(abra o ponte_mqtt.py, mostre `ao_receber` e `laco_serial`)
> "No programa da ponte em Python, a função ao_receber pega o comando que chegou pelo MQTT e manda pela
> serial para o Arduino; e o laço serial faz o contrário: lê o que o Arduino manda, transforma em JSON
> e publica no broker. Também tem uma agenda que dispara o lembrete nos horários configurados."

---------------------------------------------------------------------------------------------------

## PARTE 6 — DEMONSTRAÇÃO AO VIVO (≈ 2 min) · mostrar: painel HiveMQ + janela preta + protoboard

**6.1 — Conexão**
(mostre o painel conectado e a janela preta)
> "Aqui está a ponte rodando, conectada ao broker. E aqui o painel do cuidador, um cliente MQTT no
> navegador, conectado ao mesmo broker e assinando todos os tópicos da caixa. Vejam a telemetria
> chegando a cada 5 segundos, com a leitura do sensor e o estado de cada atuador."

**6.2 — Disparar o lembrete remotamente**
(em Message escreva `ALARME_ON` → Publish; mostre a protoboard)
> "Agora, como cuidador, vou disparar o lembrete pela internet: publico ALARME_ON no tópico cmd.
> Olhem: o LED pisca e o buzzer apita. No painel chegou o ack confirmando, e na janela da ponte aparece
> o comando indo do MQTT para a serial."

**6.3 — A pessoa toma o remédio**
(TAPE o LDR com o dedo, espere 2 s)
> "Agora vou simular a caixa fechada, tapando o sensor. Chegou no painel: sensor/tampa, fechada."

(DESTAPE o LDR)
> "E agora a pessoa abre a caixa para pegar o remédio... o alarme parou sozinho! E no painel chegou a
> tampa aberta e o evento dose_tomada. Ou seja, o cuidador fica sabendo na hora que o remédio foi tomado."

**6.4 — Controle de cada atuador**
(publique `LED_ON`, depois `LED_OFF`, depois `BUZZER_ON`, depois `BUZZER_OFF`)
> "Também consigo controlar cada atuador separado: LED ligado... LED desligado... buzzer ligado...
> buzzer desligado. Cada comando volta com um ack."

**6.5 — (opcional) Queda da conexão**
(feche a janela preta e espere ~1 min olhando o painel)
> "Se o computador da ponte cair, o broker publica automaticamente 'offline' no tópico status, graças
> ao Last Will do MQTT. Assim o cuidador sabe que o dispositivo está fora do ar."
(depois abra o .bat de novo)

---------------------------------------------------------------------------------------------------

## PARTE 7 — RESULTADOS E MEDIÇÕES (≈ 45 s) · mostrar: tempos_resposta.png

> "Medi os tempos de resposta com 4 medições de cada. Do envio do comando até o atuador ligar, a média
> foi de 400 milissegundos para o LED e 389 para o buzzer. Da detecção do sensor até a mensagem chegar
> no cliente MQTT, a média foi de 358 milissegundos. Quase todo esse tempo é o trajeto pela internet até
> o broker público. Para um lembrete de remédio, que trabalha na escala de minutos, menos de meio
> segundo é mais que suficiente."

---------------------------------------------------------------------------------------------------

## PARTE 8 — PROBLEMAS, MELHORIAS E ENCERRAMENTO (≈ 45 s) · mostrar: GitHub e depois SEU ROSTO

> "Alguns problemas que resolvi: o driver do chip USB da placa, o CH340, não funcionava com a versão
> nova do Windows, e precisei instalar a versão 3.5; o limite do sensor estava muito perto da luz do
> ambiente e recalibrei; e houve perda de caracteres na serial a 115200, então baixei para 57600."

> "Como melhorias, dá para trocar o Arduino por um ESP32, que tem Wi-Fi e dispensa o computador, usar
> um broker privado com senha e criptografia, e ter um compartimento para cada horário."

(mostre o GitHub)
> "Todo o código, o esquema, as medições e a documentação estão no meu GitHub, no link que está no
> artigo."

(volte para o rosto)
> "Esse foi o meu projeto. Obrigado, professor!"

---------------------------------------------------------------------------------------------------

## CHECKLIST FINAL

- [ ] Rosto aparece e você disse nome e TIA
- [ ] Mostrou sensor (LDR) e os dois atuadores (LED e buzzer)
- [ ] Mostrou o broker, os tópicos e mensagens chegando no painel MQTT
- [ ] Mandou comando pelo MQTT e o atuador respondeu
- [ ] Mostrou o sensor gerando mensagem no MQTT (tampa / dose_tomada)
- [ ] Explicou o código
- [ ] Subiu no YouTube como NÃO LISTADO e mandou o link para colocar no artigo
