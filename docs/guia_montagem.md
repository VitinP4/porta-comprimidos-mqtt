# Guia de montagem passo a passo

Figura de referência: `docs/img/montagem_protoboard.png`.

## 0. Antes de começar
- **Arduino desligado** (cabo USB fora) durante toda a montagem.
- Tire da protoboard tudo o que estava nela (botão, LED, resistor e fios antigos).

## 1. Entendendo a protoboard (mini, 170 furos)
- Ela tem **17 colunas numeradas** e furos com **letras a–j**.
- Os **5 furos de uma mesma coluna numerada, de a até e, são ligados entre si** por dentro. O mesmo vale para f–j.
- O **sulco do meio separa** a metade de cima (a–e) da de baixo (f–j): a coluna 10 de cima **não** se liga à coluna 10 de baixo.
- Ou seja: duas pernas na mesma coluna (mesma metade) = ligadas. Em colunas diferentes = separadas.

## 2. Identificando as peças
| Peça | Como reconhecer | Tem lado certo? |
|---|---|---|
| Resistor 220 Ω | pacote "220R"; faixas vermelho-vermelho-marrom-dourado | não |
| Resistor 10 kΩ | pacote "10K"; faixas marrom-preto-laranja-dourado | não |
| LDR | bolinha com "zigue-zague" laranja | não |
| LED | **perna longa = (+)**; perna curta e lado chanfrado da borda = (−) | **sim** |
| Buzzer ativo | "**+**" marcado no topo; perna do + costuma ser mais longa | **sim** |

O adesivo em cima do buzzer é só uma proteção; pode tirar para o som ficar mais alto.

## 3. Pinos do Arduino Uno que vamos usar
- **Fileira de baixo (POWER):** `5V` e `GND` (tem dois GND lado a lado).
- **Fileira de baixo (ANALOG IN):** `A0`.
- **Fileira de cima (DIGITAL):** `7`, `8` e o `GND` que fica ao lado do pino 13.

## 4. Montando os componentes (sem os fios ainda)
1. **LDR:** uma perna em **6c**, outra em **8c**.
2. **Resistor 10 kΩ:** uma perna em **8e**, outra em **10e** (dobre as pernas).
3. **LED:** perna **curta (−) em 10c**, perna **longa (+) em 11c**.
4. **Resistor 220 Ω:** uma perna em **11e**, outra em **14e**.
5. **Buzzer:** na metade de baixo, perna **(−) em 13h** e perna **(+) em 16h**.
   Se as pernas não alcançarem, use colunas mais próximas (ex.: 14h e 16h) e mude os fios da etapa 5 para as mesmas colunas.

## 5. Ligando os fios ao Arduino
| Fio (cor sugerida) | Do Arduino | Para a protoboard |
|---|---|---|
| vermelho | 5V | 6a |
| laranja | A0 | 8a |
| preto | GND (fileira de baixo) | 10a |
| azul | pino 7 | 14a |
| preto | GND (ao lado do 13) | 13j |
| verde/outra | pino 8 | 16j |

## 6. Conferência antes de ligar
- [ ] O fio do 5V e o do GND **não** estão na mesma coluna.
- [ ] Perna longa do LED na coluna 11, perna curta na coluna 10.
- [ ] O "+" do buzzer na coluna do fio do pino 8.
- [ ] Nenhuma perna de componente encostando na de outro fora da protoboard.

## 7. Primeiro teste (sem MQTT)
1. Ligue o USB e carregue `firmware/porta_comprimidos/porta_comprimidos.ino` na Arduino IDE (placa *Arduino Uno*).
2. Abra o **Monitor Serial**, escolha **57600** e, no canto, **"Nova linha"** (Newline).
3. A cada 5 s aparece `TEL,<adc>,...`. **Tape o LDR com o dedo** e veja o primeiro número cair; destampe e veja subir.
4. Digite `CMD,1,LED_ON` e Enter → LED acende. `CMD,2,LED_OFF` → apaga.
5. Digite `CMD,3,BUZZER_ON` → buzzer apita. `CMD,4,BUZZER_OFF` → para.
6. Digite `CMD,5,ALARME_ON` → LED e buzzer piscam; tire o dedo do LDR (luz) → alarme para e aparece `EVT,DOSE,TOMADA`.

## 8. Calibrar e colocar na caixa
1. Anote o `adc` com a caixa **fechada** (LDR no escuro) e **aberta**.
2. No código, ajuste `LIMIAR_ABRE` (um pouco abaixo do valor aberto) e `LIMIAR_FECHA` (um pouco acima do valor fechado), e carregue de novo.
3. Para levar o LDR para dentro da caixa: enrole cada perna do LDR na ponta metálica de um jumper, cubra com fita isolante e ligue as outras pontas em **6c** e **8c**. Passe o LDR por um furinho na caixa e vede com fita.
4. **Feche o Monitor Serial** antes de rodar a ponte MQTT.

## Problemas comuns
| Sintoma | Causa provável |
|---|---|
| LED não acende | LED invertido; resistor fora da coluna 11/14 |
| Buzzer mudo | + e − invertidos; buzzer passivo (fundo com placa verde aparente) |
| `adc` não muda | LDR fora das colunas 6 e 8; 10 kΩ fora da 8/10 |
| `adc` fica sempre 0 ou 1023 | fio do 5V ou GND solto |
| Monitor Serial com caracteres estranhos | velocidade diferente de 57600 |
| Ponte diz que a porta está ocupada | o Monitor Serial ainda está aberto |
