# Roteiro do vídeo-demonstração (≈ 6–8 min)

## Preparar o teste (antes de gravar)

1. Arduino ligado na USB (porta COM4). Feche a Arduino IDE / Monitor Serial.
2. Dê dois cliques em **`iniciar_ponte.bat`** (pasta do projeto). Deve aparecer `Conectado ao broker broker.hivemq.com:1883`.
3. Abra o cliente web da HiveMQ: https://www.hivemq.com/demos/websocket-client/
   - **Host:** `broker.hivemq.com` · **Port:** `8884` · **SSL** marcado → **Connect**
   - **Subscriptions → Add New Topic Subscription:** `mackenzie/portacomprimidos/caixa01/#` → **Subscribe**
   - **Publish → Topic:** `mackenzie/portacomprimidos/caixa01/cmd`
4. Teste: em **Message** escreva `ALARME_ON` e clique **Publish** → LED e buzzer piscam; tape e destape o LDR → o alarme para
   e aparece `dose_tomada` em Messages. Outros comandos: `ALARME_OFF`, `LED_ON`, `LED_OFF`, `BUZZER_ON`, `BUZZER_OFF`, `STATUS`.

Regras do professor: **rosto visível**, **se identificar**, **falar** (não pode ser mudo), mostrar o **MQTT em detalhes**,
sem Blynk. Subir no YouTube como **Não listado**.

## Gravação

Preparação: Arduino montado, ponte rodando (`iniciar_ponte.bat`) e cliente web da HiveMQ conectado assinando
`mackenzie/portacomprimidos/caixa01/#` (ver acima). Onde o roteiro diz "MQTT Explorer", use o cliente web.
Grave a tela (OBS Studio ou Xbox Game Bar `Win+Alt+R`) com a webcam no canto, ou filme com o celular.

| Tempo | O que mostrar | O que falar (sugestão) |
|---|---|---|
| 0:00 | Seu rosto | "Olá, sou Victor Nascimento Arruda, TIA ___, do curso de ADS. Este é meu projeto final: um porta-comprimidos inteligente com lembrete de medicação, ligado à ODS 3." |
| 0:30 | Problema | "Esquecer o remédio é comum, principalmente entre idosos. A OMS aponta que cerca de metade dos pacientes com doenças crônicas não segue o tratamento corretamente." |
| 1:00 | Hardware de perto | Mostre Arduino Uno, LDR dentro da caixa, divisor com 10 kΩ, LED com 220 Ω em D7, buzzer em D8. Aponte cada fio. |
| 2:00 | Arquitetura (figura) | "O Uno não tem Wi-Fi; ele fala pela USB com um programa em Python que faz a ponte com o broker MQTT na internet, pela porta 1883." |
| 2:45 | Código | Mostre no firmware `lerSensor()` (histerese), `tratarComando()` (ACK depois de acionar) e na ponte `ao_receber()` e `laco_serial()`. |
| 4:00 | **Demonstração MQTT 1** | No MQTT Explorer publique `ALARME_ON` em `…/cmd`. Mostre o LED piscando e o buzzer, e o `ack` chegando. |
| 4:40 | **Demonstração MQTT 2** | Abra a tampa: alarme para; mostre `sensor/tampa` = aberta e `evento` = `dose_tomada` no MQTT Explorer. Feche a tampa: `fechada`. |
| 5:20 | **Demonstração MQTT 3** | Mostre `telemetria` atualizando a cada 5 s e o `status` (online). Opcional: pare a ponte e mostre `offline` (Last Will). |
| 5:50 | Comando remoto pelo celular | (opcional, fica ótimo) publique `LED_ON` pelo app *IoT MQTT Panel* no 4G. |
| 6:20 | Medições | Rode `python medir.py atuadores` e mostre os números; mostre a tabela/gráfico gerados. |
| 7:00 | Encerramento | Resultados, dificuldades, melhorias (ESP32, app próprio, TLS). "Obrigado." |
