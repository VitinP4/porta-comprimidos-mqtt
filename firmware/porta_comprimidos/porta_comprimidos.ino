/*
 * Porta-comprimidos inteligente com lembrete de medicação (IoT + MQTT)
 * Placa: Arduino Uno (ATmega328P) — comunicação serial-USB com a ponte MQTT (ponte/ponte_mqtt.py)
 *
 * Ligações:
 *   LDR    : 5V -> LDR -> A0 ; A0 -> resistor 10 kΩ -> GND   (divisor de tensão)
 *   LED    : D7 -> resistor 220 Ω -> ânodo do LED ; cátodo -> GND
 *   Buzzer : D8 -> (+) buzzer ativo 5 V ; (-) -> GND
 *
 * Funcionamento:
 *   - O LDR fica dentro da caixinha. Tampa fechada = escuro (leitura baixa);
 *     tampa aberta = entra luz (leitura alta). A decisão usa histerese.
 *   - Quando chega a hora do remédio (comando ALARME_ON vindo do MQTT), o LED e o
 *     buzzer piscam/bipam. Ao abrir a tampa com o alarme ativo, a dose é
 *     considerada tomada: o alarme para e o evento DOSE,TOMADA é enviado.
 *   - Se ninguém abrir a caixa em TEMPO_MAX_ALARME_MS, envia DOSE,ESQUECIDA.
 *
 * Protocolo serial (57600 bps, linhas de texto terminadas em \n, campos separados por vírgula):
 *   Arduino -> PC
 *     HELLO,PORTA_COMPRIMIDOS,<versao>
 *     EVT,TAMPA,<ABERTA|FECHADA>,<adc>,<millis>
 *     EVT,DOSE,<TOMADA|ESQUECIDA>,<adc>,<millis>
 *     TEL,<adc>,<tampa 0|1>,<alarme 0|1>,<led 0|1>,<buzzer 0|1>
 *     ACK,<id>,<comando>,<OK|ERRO>
 *   PC -> Arduino
 *     CMD,<id>,<ALARME_ON|ALARME_OFF|LED_ON|LED_OFF|BUZZER_ON|BUZZER_OFF|STATUS>
 *   O ACK só é enviado DEPOIS que o pino do atuador já foi alterado, por isso o
 *   instante em que ele chega ao PC marca a ação do atuador.
 */

const char VERSAO[] = "1.0";

// ---- Pinos ----
const uint8_t PINO_LDR = A0;
const uint8_t PINO_LED = 7;
const uint8_t PINO_BUZZER = 8;

// ---- Calibração do LDR (valores brutos do ADC 0..1023) ----
// Ajuste com o monitor serial: veja o campo <adc> das linhas TEL com a tampa
// aberta e fechada e coloque os limites entre os dois valores.
// Calibração medida (29/11/2026): luz do dia ≈ 594, fim de tarde ≈ 275; tampado/escuro ≈ 20–35.
// Limites baixos para funcionar também com pouca luz.
const int LIMIAR_ABRE = 150;   // acima disso -> tampa aberta
const int LIMIAR_FECHA = 80;   // abaixo disso -> tampa fechada (histerese)

// ---- Tempos ----
const unsigned long PERIODO_LEITURA_MS = 20;      // amostragem do LDR
const unsigned long PERIODO_TELEMETRIA_MS = 5000; // telemetria periódica
const unsigned long PERIODO_PISCA_MS = 500;       // ritmo do alarme
const unsigned long TEMPO_MAX_ALARME_MS = 600000; // 10 min sem abrir = dose esquecida

// ---- Estado ----
bool tampaAberta = false;
bool alarmeAtivo = false;
bool estadoLed = false;
bool estadoBuzzer = false;
bool faseAlarme = false;
int ultimaLeitura = 0;
unsigned long tUltimaLeitura = 0;
unsigned long tUltimaTelemetria = 0;
unsigned long tUltimoPisca = 0;
unsigned long tInicioAlarme = 0;

char bufferSerial[64];
uint8_t tamBuffer = 0;

void escreverLed(bool ligado) {
  estadoLed = ligado;
  digitalWrite(PINO_LED, ligado ? HIGH : LOW);
}

void escreverBuzzer(bool ligado) {
  estadoBuzzer = ligado;
  digitalWrite(PINO_BUZZER, ligado ? HIGH : LOW);
}

void iniciarAlarme() {
  alarmeAtivo = true;
  faseAlarme = true;
  tInicioAlarme = millis();
  tUltimoPisca = tInicioAlarme;
  escreverLed(true);
  escreverBuzzer(true);
}

void pararAlarme() {
  alarmeAtivo = false;
  escreverLed(false);
  escreverBuzzer(false);
}

void enviarTelemetria() {
  Serial.print(F("TEL,"));
  Serial.print(ultimaLeitura);
  Serial.print(',');
  Serial.print(tampaAberta ? 1 : 0);
  Serial.print(',');
  Serial.print(alarmeAtivo ? 1 : 0);
  Serial.print(',');
  Serial.print(estadoLed ? 1 : 0);
  Serial.print(',');
  Serial.println(estadoBuzzer ? 1 : 0);
}

void enviarEvento(const __FlashStringHelper *tipo, const __FlashStringHelper *valor) {
  Serial.print(F("EVT,"));
  Serial.print(tipo);
  Serial.print(',');
  Serial.print(valor);
  Serial.print(',');
  Serial.print(ultimaLeitura);
  Serial.print(',');
  Serial.println(millis());
}

// Executa um comando recebido do PC: "CMD,<id>,<comando>"
void tratarComando(char *linha) {
  char *prefixo = strtok(linha, ",");
  char *id = strtok(NULL, ",");
  char *cmd = strtok(NULL, ",");
  if (prefixo == NULL || id == NULL || cmd == NULL || strcmp(prefixo, "CMD") != 0) {
    return; // linha fora do protocolo: ignora
  }

  bool ok = true;
  if (strcmp(cmd, "ALARME_ON") == 0)       iniciarAlarme();
  else if (strcmp(cmd, "ALARME_OFF") == 0) pararAlarme();
  else if (strcmp(cmd, "LED_ON") == 0)     escreverLed(true);
  else if (strcmp(cmd, "LED_OFF") == 0)    escreverLed(false);
  else if (strcmp(cmd, "BUZZER_ON") == 0)  escreverBuzzer(true);
  else if (strcmp(cmd, "BUZZER_OFF") == 0) escreverBuzzer(false);
  else if (strcmp(cmd, "STATUS") == 0)     enviarTelemetria();
  else ok = false;

  // O atuador já foi acionado acima; o ACK confirma a ação.
  Serial.print(F("ACK,"));
  Serial.print(id);
  Serial.print(',');
  Serial.print(cmd);
  Serial.println(ok ? F(",OK") : F(",ERRO"));
}

void lerSerial() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      bufferSerial[tamBuffer] = '\0';
      if (tamBuffer > 0) tratarComando(bufferSerial);
      tamBuffer = 0;
    } else if (tamBuffer < sizeof(bufferSerial) - 1) {
      bufferSerial[tamBuffer++] = c;
    } else {
      tamBuffer = 0; // linha longa demais: descarta
    }
  }
}

void lerSensor() {
  ultimaLeitura = analogRead(PINO_LDR);

  if (!tampaAberta && ultimaLeitura > LIMIAR_ABRE) {
    tampaAberta = true;
    enviarEvento(F("TAMPA"), F("ABERTA"));
    if (alarmeAtivo) {           // abriu durante o alarme = dose tomada
      pararAlarme();
      enviarEvento(F("DOSE"), F("TOMADA"));
    }
  } else if (tampaAberta && ultimaLeitura < LIMIAR_FECHA) {
    tampaAberta = false;
    enviarEvento(F("TAMPA"), F("FECHADA"));
  }
}

void atualizarAlarme(unsigned long agora) {
  if (!alarmeAtivo) return;

  if (agora - tInicioAlarme >= TEMPO_MAX_ALARME_MS) {
    pararAlarme();
    enviarEvento(F("DOSE"), F("ESQUECIDA"));
    return;
  }
  if (agora - tUltimoPisca >= PERIODO_PISCA_MS) {
    tUltimoPisca = agora;
    faseAlarme = !faseAlarme;
    escreverLed(faseAlarme);
    escreverBuzzer(faseAlarme);
  }
}

void setup() {
  pinMode(PINO_LED, OUTPUT);
  pinMode(PINO_BUZZER, OUTPUT);
  escreverLed(false);
  escreverBuzzer(false);
  Serial.begin(57600);

  ultimaLeitura = analogRead(PINO_LDR);
  tampaAberta = ultimaLeitura > LIMIAR_ABRE;

  Serial.print(F("HELLO,PORTA_COMPRIMIDOS,"));
  Serial.println(VERSAO);
  enviarTelemetria();
}

void loop() {
  unsigned long agora = millis();

  lerSerial();

  if (agora - tUltimaLeitura >= PERIODO_LEITURA_MS) {
    tUltimaLeitura = agora;
    lerSensor();
  }

  atualizarAlarme(agora);

  if (agora - tUltimaTelemetria >= PERIODO_TELEMETRIA_MS) {
    tUltimaTelemetria = agora;
    enviarTelemetria();
  }
}
