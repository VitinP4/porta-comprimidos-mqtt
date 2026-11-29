"""Gera o artigo final (docs/Artigo_Final_Porta_Comprimidos_MQTT.docx).

Trechos em AMARELO são campos que o aluno precisa preencher/substituir (fotos, links, medições).
Se existir resultados/medicoes.csv com dados reais, a tabela de tempos é preenchida automaticamente.

    python docs/gerar_artigo.py
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parent.parent
IMG = RAIZ / "docs" / "img"
SAIDA = RAIZ / "docs" / "Artigo_Final_Porta_Comprimidos_MQTT.docx"

doc = Document()
contador = {"fig": 0, "tab": 0}

# ------------------------------------------------------------------ estilo base (ABNT)
for secao in doc.sections:
    secao.page_height, secao.page_width = Cm(29.7), Cm(21.0)
    secao.top_margin, secao.left_margin = Cm(3), Cm(3)
    secao.bottom_margin, secao.right_margin = Cm(2), Cm(2)

normal = doc.styles["Normal"]
normal.font.name = "Arial"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(6)

for nome, tam in (("Heading 1", 12), ("Heading 2", 12), ("Heading 3", 12)):
    st = doc.styles[nome]
    st.font.name = "Arial"
    st.font.size = Pt(tam)
    st.font.bold = True
    st.font.italic = False
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.paragraph_format.space_before = Pt(18 if nome == "Heading 1" else 12)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.line_spacing = 1.5


# ------------------------------------------------------------------ utilitários
def texto(par, conteudo: str, negrito=False, italico=False, preencher=False, mono=False, tam=None):
    run = par.add_run(conteudo)
    run.bold, run.italic = negrito, italico
    if preencher:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    if mono:
        run.font.name = "Consolas"
        run.font.size = Pt(9.5)
    if tam:
        run.font.size = Pt(tam)
    return run


def p(*partes, alinhamento=WD_ALIGN_PARAGRAPH.JUSTIFY, recuo=True, **kw):
    """Parágrafo. Partes: str (normal) ou tupla (str, dict de formatação)."""
    par = doc.add_paragraph()
    par.alignment = alinhamento
    if recuo:
        par.paragraph_format.first_line_indent = Cm(1.25)
    for parte in partes:
        if isinstance(parte, tuple):
            texto(par, parte[0], **parte[1])
        else:
            texto(par, parte, **kw)
    return par


def F(t):  # trecho a preencher
    return (t, {"preencher": True})


def B(t):
    return (t, {"negrito": True})


def I(t):
    return (t, {"italico": True})


def h1(t):
    doc.add_heading(t.upper(), level=1)


def h2(t):
    doc.add_heading(t, level=2)


def marcador(*partes):
    par = doc.add_paragraph(style="List Bullet")
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for parte in partes:
        if isinstance(parte, tuple):
            texto(par, parte[0], **parte[1])
        else:
            texto(par, parte)
    return par


def legenda(tipo: str, titulo: str):
    contador["fig" if tipo == "Figura" else "tab"] += 1
    n = contador["fig" if tipo == "Figura" else "tab"]
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True
    par.paragraph_format.line_spacing = 1.0
    texto(par, f"{tipo} {n} – ", negrito=True, tam=10)
    texto(par, titulo, tam=10)
    return n


def fonte(t="Elaborado pelo autor (2026).", preencher=False):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.space_after = Pt(12)
    texto(par, "Fonte: ", negrito=True, tam=10)
    texto(par, t, tam=10, preencher=preencher)


def figura(arquivo: str | None, titulo: str, largura_cm=15.0, fonte_txt="Elaborado pelo autor (2026).",
           pendente: str | None = None):
    n = legenda("Figura", titulo)
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True
    caminho = IMG / arquivo if arquivo else None
    if caminho and caminho.exists():
        par.add_run().add_picture(str(caminho), width=Cm(largura_cm))
    else:
        texto(par, f"[INSERIR AQUI: {pendente or titulo}]", preencher=True)
    fonte(fonte_txt, preencher=bool(pendente) and "foto" in (pendente or "").lower() and False)
    return n


def sombrear(celula, cor="D9D9D9"):
    tcPr = celula._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor)
    tcPr.append(shd)


def tabela(titulo: str, cabecalho: list[str], linhas: list[list], larguras: list[float], fonte_txt=None):
    legenda("Tabela" if fonte_txt is None or True else "Quadro", titulo)
    t = doc.add_table(rows=1, cols=len(cabecalho))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, c in enumerate(cabecalho):
        cel = t.rows[0].cells[i]
        cel.text = ""
        texto(cel.paragraphs[0], c, negrito=True, tam=10)
        sombrear(cel)
    for linha in linhas:
        cels = t.add_row().cells
        for i, valor in enumerate(linha):
            cels[i].text = ""
            par = cels[i].paragraphs[0]
            par.paragraph_format.line_spacing = 1.0
            if isinstance(valor, tuple):
                texto(par, valor[0], tam=10, **valor[1])
            else:
                texto(par, str(valor), tam=10)
    for linha in t.rows:
        for i, w in enumerate(larguras):
            linha.cells[i].width = Cm(w)
            for par in linha.cells[i].paragraphs:
                par.paragraph_format.line_spacing = 1.0
                par.paragraph_format.space_after = Pt(2)
    fonte(fonte_txt or "Elaborado pelo autor (2026).")
    return t


def codigo(linhas: str):
    for linha in linhas.strip("\n").split("\n"):
        par = doc.add_paragraph()
        par.paragraph_format.line_spacing = 1.0
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.left_indent = Cm(1)
        texto(par, linha if linha else " ", mono=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


# ------------------------------------------------------------------ dados de medição (se houver)
def carregar_medicoes():
    arq = RAIZ / "resultados" / "medicoes.csv"
    if not arq.exists():
        return None
    dados = defaultdict(list)
    with arq.open(encoding="utf-8") as f:
        for l in csv.DictReader(f):
            if l["modo"] != "real":
                return None  # nunca usar dados simulados no artigo
            dados[l["sensor_atuador"]].append(float(l["tempo_ms"]))
    return {k: v[-4:] for k, v in dados.items()}


MED = carregar_medicoes()
LINK_GITHUB = "https://github.com/VitinP4/porta-comprimidos-mqtt"
LINK_VIDEO = ""   # preencher com o link não listado do YouTube


def media(item: str) -> float | None:
    v = (MED or {}).get(item)
    return sum(v) / len(v) if v else None


M_LDR, M_LED, M_BUZ = media("LDR (sensor)"), media("LED (atuador)"), media("Buzzer (atuador)")
M_ATU = (M_LED + M_BUZ) / 2 if M_LED and M_BUZ else None


def ms(valor: float | None):
    """Número medido formatado, ou campo amarelo se ainda não houver medição real."""
    return f"{valor:.0f} ms".replace(".", ",") if valor is not None else ("[___] ms", {"preencher": True})

# ================================================================== CAPA
cab = doc.add_table(rows=7, cols=1)
cab.style = "Table Grid"
itens_capa = [
    ("CURSO: ", "Análise e Desenvolvimento de Sistemas", False),
    ("POLO DE APOIO PRESENCIAL: ", "Osasco", False),
    ("SEMESTRE: ", "4", False),
    ("COMPONENTE CURRICULAR/TEMA: ", "Objetos Inteligentes Conectados", False),
    ("NOME COMPLETO DO ALUNO: ", "Victor Nascimento Arruda", False),
    ("TIA: ", "10441622", False),
    ("NOME DO PROFESSOR: ", "Wallace Rodrigues de Santana", False),
]
for linha, (rotulo, valor, pend) in zip(cab.rows, itens_capa):
    cel = linha.cells[0]
    cel.text = ""
    texto(cel.paragraphs[0], rotulo)
    texto(cel.paragraphs[0], valor, preencher=pend)

for _ in range(3):
    doc.add_paragraph()
p(B("PORTA-COMPRIMIDOS INTELIGENTE COM LEMBRETE DE MEDICAÇÃO E MONITORAMENTO REMOTO VIA MQTT"),
  alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
p(I("Smart pill box with medication reminder and remote monitoring via MQTT"),
  alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
doc.add_paragraph()
p("Victor Nascimento Arruda", alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
p("Universidade Presbiteriana Mackenzie – EaD", alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
for _ in range(6):
    doc.add_paragraph()
p("São Paulo", alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
p("2026", alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ================================================================== RESUMO / ABSTRACT
p(B("RESUMO"), alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
par_resumo = p(
    "A baixa adesão ao tratamento medicamentoso é um problema de saúde pública, sobretudo entre idosos e "
    "portadores de doenças crônicas. Alinhado ao Objetivo de Desenvolvimento Sustentável 3 (Saúde e bem-estar), "
    "este trabalho apresenta o desenvolvimento de um porta-comprimidos inteligente baseado em Internet das Coisas. "
    "Um sensor de luminosidade (LDR) instalado no interior da caixa detecta a abertura da tampa, e dois atuadores, "
    "um LED e um buzzer, emitem o lembrete no horário da dose. Um Arduino Uno executa o controle local e se comunica "
    "por serial-USB com uma ponte desenvolvida em Python, que publica eventos e telemetria em um broker MQTT público "
    "pela internet (TCP/IP) e recebe comandos remotos de um cuidador. O sistema registra se a dose foi tomada ou "
    "esquecida e permite acionar os atuadores a distância. Foram medidos os tempos de resposta entre o envio de "
    "comandos e a ação dos atuadores e entre a detecção do sensor e a chegada dos dados ao cliente MQTT, com médias de ",
    ms(M_ATU), " e ", ms(M_LDR), ", respectivamente. Os resultados indicam que a solução é viável, de baixo custo "
    "e adequada ao acompanhamento remoto da medicação.", recuo=False)
p(B("Palavras-chave: "), "Internet das Coisas; MQTT; Arduino; adesão medicamentosa; saúde.", recuo=False)
doc.add_paragraph()
p(B("ABSTRACT"), alinhamento=WD_ALIGN_PARAGRAPH.CENTER, recuo=False)
p(I(
    "Poor medication adherence is a public health problem, especially among older adults and people with chronic "
    "diseases. Aligned with Sustainable Development Goal 3 (Good health and well-being), this work presents an "
    "Internet of Things smart pill box. A light-dependent resistor (LDR) inside the box detects when the lid is "
    "opened, and two actuators, an LED and a buzzer, issue the reminder at dose time. An Arduino Uno performs local "
    "control and communicates over serial-USB with a Python bridge that publishes events and telemetry to a public "
    "MQTT broker over the internet (TCP/IP) and receives remote commands from a caregiver. The system records whether "
    "the dose was taken or missed and allows the actuators to be triggered remotely. Response times between command "
    "and actuator action and between sensor detection and data arrival at the MQTT client averaged "),
  ms(M_ATU), I(" and "), ms(M_LDR), I(", respectively. The results show that the solution is feasible, "
  "low-cost and suitable for remote medication follow-up."), recuo=False)
p(B("Keywords: "), I("Internet of Things; MQTT; Arduino; medication adherence; health."), recuo=False)
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ================================================================== 1 INTRODUÇÃO
h1("1 Introdução")
h2("1.1 Contexto")
p("A adesão ao tratamento, isto é, tomar o medicamento na dose e no horário prescritos, é determinante para o "
  "controle de doenças crônicas como hipertensão, diabetes e insuficiência cardíaca. Segundo a Organização Mundial "
  "da Saúde, a adesão média a terapias de longo prazo em países desenvolvidos é de apenas cerca de 50%, sendo ainda "
  "menor em países em desenvolvimento (SABATÉ, 2003). O esquecimento é uma das causas mais frequentes, agravada em "
  "idosos que utilizam vários medicamentos e moram sozinhos, situação em que familiares ou cuidadores não conseguem "
  "acompanhar diariamente se as doses foram tomadas.")
p("O problema relaciona-se diretamente ao Objetivo de Desenvolvimento Sustentável 3 da Organização das Nações Unidas, "
  "que visa assegurar uma vida saudável e promover o bem-estar para todos, em todas as idades, incluindo a redução "
  "da mortalidade prematura por doenças não transmissíveis (NAÇÕES UNIDAS BRASIL, 2026). A Internet das Coisas (IoT) "
  "permite conectar objetos simples do cotidiano, como uma caixa de remédios, a serviços na internet, viabilizando "
  "lembretes automáticos e acompanhamento remoto com baixo custo.")
h2("1.2 Descrição do projeto")
p("Este trabalho desenvolve um porta-comprimidos inteligente. Um sensor de luminosidade (LDR) posicionado dentro "
  "da caixa identifica quando a tampa é aberta, pois a luz ambiente passa a incidir sobre ele. No horário da dose, "
  "definido por agenda ou por comando remoto, dois atuadores, um LED e um buzzer, sinalizam o lembrete de forma "
  "visual e sonora. Ao detectar a abertura da caixa durante o alarme, o sistema considera a dose tomada, desliga os "
  "atuadores e informa o evento; caso a caixa não seja aberta em 10 minutos, registra a dose como esquecida.")
p("O controle local é feito por um Arduino Uno. Como essa placa não possui interface de rede, foi desenvolvida uma "
  "ponte em Python, executada em um computador conectado por USB, que converte as mensagens seriais do Arduino em "
  "mensagens do protocolo MQTT e vice-versa. O MQTT, padrão de mensageria leve baseado em publicação e assinatura "
  "(MQTT.ORG, 2026), permite que um cuidador acompanhe os eventos e envie comandos de qualquer lugar com acesso à "
  "internet, usando clientes MQTT gratuitos no computador ou no celular.")
h2("1.3 Trabalhos e problemas similares")
p("Hayes et al. (2009) estudaram o uso de caixas de medicamentos instrumentadas e lembretes inteligentes em idosos, "
  "comparando um período sem lembretes, lembretes em horário fixo e lembretes contextuais, emitidos apenas quando a "
  "pessoa esquecia a dose. O estudo reforça que detectar a abertura da caixa e lembrar no momento certo melhora a "
  "adesão, princípio adotado neste projeto.")
p("Jabbar et al. (2019) propuseram o IoT-BBMS, um berço inteligente que monitora sinais do bebê com sensores, aciona "
  "atuadores e notifica os pais remotamente pela internet, um exemplo de IoT aplicada ao cuidado e à saúde com a "
  "mesma lógica de sensor, atuador e notificação remota empregada aqui. Kashyap, Sharma e Gupta (2018) compararam dois "
  "modelos de comunicação para IoT, um baseado em transmissão serial-USB e outro baseado em MQTT com módulo Wi-Fi "
  "ESP8266, discutindo publicação, assinatura e atrasos de entrega; a arquitetura deste trabalho combina os dois "
  "modelos, usando a serial-USB entre o Arduino e o computador e o MQTT entre o computador e a internet. Já "
  "Alvarez-Campana et al. (2017) descrevem uma plataforma IoT de monitoramento em um campus universitário que usa "
  "MQTT para coletar dados de sensores distribuídos, evidenciando a adequação do protocolo para telemetria.")

# ================================================================== 2 OBJETIVOS
h1("2 Objetivos")
h2("2.1 Objetivo geral")
p("Desenvolver um protótipo de porta-comprimidos inteligente que lembre o usuário do horário da medicação, detecte "
  "a retirada da dose e permita o acompanhamento e o controle remoto por um cuidador por meio do protocolo MQTT.")
h2("2.2 Objetivos específicos")
for item in (
    "montar o circuito de detecção de abertura da tampa com LDR em divisor de tensão;",
    "acionar LED e buzzer como atuadores do lembrete, de forma local e remota;",
    "desenvolver o firmware do Arduino Uno com controle por histerese e protocolo serial próprio;",
    "desenvolver a ponte serial-USB ⇄ MQTT em Python, com tópicos, mensagens JSON e agenda de lembretes;",
    "medir os tempos de resposta do sensor e dos atuadores através do broker MQTT;",
    "documentar o projeto em repositório público no GitHub e em vídeo-demonstração.",
):
    marcador(item)

# ================================================================== 3 MATERIAIS E MÉTODOS
h1("3 Materiais e métodos")
p("Trata-se de um projeto aplicado e experimental, desenvolvido individualmente em etapas: definição do problema, "
  "especificação do hardware, montagem em protoboard, desenvolvimento do firmware e da ponte MQTT, testes funcionais "
  "e medição dos tempos de resposta. As figuras e citações seguem as orientações do Guia Mackenzie de trabalhos "
  "acadêmicos (UNIVERSIDADE PRESBITERIANA MACKENZIE, 2015).")

h2("3.1 Hardware empregado")
tabela("Materiais utilizados no protótipo",
       ["Componente", "Qtd.", "Função no projeto"],
       [
           ["Arduino Uno R3 compatível (ATmega328P, USB-serial CH340)", "1", "Controle local: leitura analógica do LDR, acionamento dos atuadores e comunicação serial"],
           ["LDR 5 mm (fotorresistor GL5528)", "1", "Sensor: detecta a abertura da tampa pela luz"],
           ["Resistor 10 kΩ, 1/4 W", "1", "Divisor de tensão com o LDR"],
           ["LED vermelho 5 mm", "1", "Atuador visual do lembrete"],
           ["Resistor 220 Ω, 1/4 W", "1", "Limita a corrente do LED"],
           ["Buzzer ativo 5 V", "1", "Atuador sonoro do lembrete"],
           ["Protoboard e jumpers", "1 conj.", "Montagem sem solda"],
           ["Caixa de comprimidos opaca", "1", "Invólucro onde o LDR é instalado"],
           ["Cabo USB A-B e computador com internet", "1", "Alimentação, gravação e ponte MQTT"],
       ], [6.0, 1.5, 8.5])
p("O ", B("Arduino Uno"), " é uma placa de prototipagem baseada no microcontrolador ATmega328P, com 14 pinos digitais, "
  "6 entradas analógicas com conversor A/D de 10 bits (valores de 0 a 1023), operação em 5 V e interface USB-serial "
  "integrada (ARDUINO, 2026). O ", B("LDR"), " é um resistor cuja resistência diminui com o aumento da luz incidente: "
  "no escuro chega a centenas de quilo-ohms e, sob iluminação ambiente, cai para poucos quilo-ohms. O ", B("buzzer ativo"),
  " possui oscilador interno e emite som contínuo apenas com nível lógico alto no pino, dispensando geração de "
  "frequência pelo microcontrolador. O ", B("LED"), " é acionado por pino digital com resistor em série. A Figura 1 "
  "apresenta os componentes utilizados: Arduino Uno, pacotes de resistores de 220 Ω e 10 kΩ, LDRs, buzzer ativo, LED, "
  "protoboard e jumpers.")
figura("fotos/componentes.jpg", "Componentes utilizados no protótipo", 9.5, fonte_txt="Acervo do autor (2026).")

h2("3.2 Plataforma de prototipagem e revisão da proposta")
p("Na proposta inicial previa-se uma placa ESP32 com Wi-Fi integrado. Na versão final optou-se pelo Arduino Uno, já "
  "disponível, conectado por USB a um computador que executa a ponte MQTT. Essa alternativa, prevista no enunciado "
  "da disciplina para placas sem interface de rede, eliminou a dependência de aquisição de uma nova placa dentro do "
  "prazo e mantém a comunicação com a internet via TCP/IP e MQTT. A troca por ESP32 ou NodeMCU é discutida como "
  "melhoria na seção 5.")

h2("3.3 Modelo de montagem e esquema elétrico")
p("O LDR é ligado entre 5 V e a entrada analógica A0, e um resistor de 10 kΩ liga A0 ao GND, formando um divisor de "
  "tensão. A tensão lida é dada por V(A0) = 5 V × 10 kΩ / (R", I("LDR"), " + 10 kΩ): com a tampa fechada (escuro) a "
  "resistência do LDR é alta e a leitura é baixa; com a tampa aberta a resistência cai e a leitura sobe. O LED é "
  "ligado ao pino digital D7 por um resistor de 220 Ω, o que limita a corrente a cerca de (5 − 2) V / 220 Ω ≈ 14 mA, "
  "dentro do limite do pino. O buzzer ativo é ligado entre o pino D8 e o GND. Todos os GND são comuns. A Figura 2 "
  "apresenta o esquema elétrico, incluindo o módulo de comunicação (USB até o computador da ponte MQTT), a Figura 3 "
  "mostra uma disposição dos componentes em protoboard e a Tabela 2 resume as ligações. No protótipo foi usada uma "
  "protoboard de 400 pontos, com as mesmas ligações elétricas.")
figura("esquema_eletrico.png", "Esquema elétrico do protótipo com o módulo de comunicação USB", 16)
figura("montagem_protoboard.png", "Diagrama de montagem na protoboard (posição de cada componente e fio)", 16)
tabela("Ligações elétricas", ["Pino do Arduino", "Ligação", "Componente"],
       [["5V", "terminal 1 do LDR", "Sensor"], ["A0", "terminal 2 do LDR e resistor 10 kΩ", "Sensor (divisor)"],
        ["GND", "outro terminal do 10 kΩ, cátodo do LED, (−) do buzzer", "Referência comum"],
        ["D7", "resistor 220 Ω → ânodo do LED", "Atuador 1"], ["D8", "(+) do buzzer ativo", "Atuador 2"],
        ["USB", "computador com a ponte MQTT", "Comunicação"]], [3.5, 7.5, 5.0])
p("No protótipo de bancada, o LDR permanece na protoboard e o fechamento da tampa é reproduzido cobrindo o sensor, "
  "o que gera a mesma condição de escuro da caixa fechada. Para a instalação na caixa, o LDR é passado por um furo "
  "na lateral, voltado para o interior, prolongado com dois fios e vedado com fita isolante, de modo que a caixa "
  "fechada permaneça escura.")

h2("3.4 Funcionamento do sensor e dos atuadores")
p("O firmware lê o LDR a cada 20 ms. Para evitar oscilações quando a luz está próxima do limite, é usada histerese "
  "com dois limiares: a tampa é considerada aberta quando a leitura ultrapassa LIMIAR_ABRE e fechada quando fica "
  "abaixo de LIMIAR_FECHA, sendo LIMIAR_FECHA menor que LIMIAR_ABRE. Os valores foram calibrados observando as "
  "leituras do protótipo: com luz ambiente (tampa aberta) o conversor indicou cerca de 594, e com o sensor coberto "
  "(tampa fechada), entre 20 e 35. Foram adotados LIMIAR_ABRE = 300 e LIMIAR_FECHA = 150, com ampla margem para "
  "ambientes menos iluminados. O limiar inicial (600) ficava muito próximo da leitura com luz ambiente e gerava "
  "detecções indevidas, o que motivou a recalibração.")
p("O lembrete é iniciado pelo comando ALARME_ON, enviado automaticamente pela ponte nos horários agendados ou "
  "manualmente pelo cuidador via MQTT. Durante o alarme, o LED e o buzzer alternam entre ligado e desligado a cada "
  "500 ms. Se a tampa é aberta, o alarme é encerrado e o evento DOSE,TOMADA é emitido; se passam 10 minutos sem "
  "abertura, o alarme é encerrado e o evento DOSE,ESQUECIDA é emitido. Além disso, cada atuador pode ser ligado ou "
  "desligado individualmente por comando remoto (LED_ON, LED_OFF, BUZZER_ON e BUZZER_OFF), recurso usado nos testes "
  "e na medição dos tempos de resposta.")

h2("3.5 Módulo de comunicação: integração serial-USB com o broker MQTT")
p("O Arduino Uno comunica-se com o computador pela porta USB, que é vista como uma porta serial virtual (COM) a "
  "57600 bps, 8 bits, sem paridade e 1 bit de parada. Foi definido um protocolo de texto simples, com uma mensagem "
  "por linha e campos separados por vírgula (Tabela 3). O programa ponte_mqtt.py, escrito em Python com as bibliotecas "
  "pySerial (PYSERIAL, 2026) e Eclipse Paho MQTT (ECLIPSE FOUNDATION, 2026), executa três tarefas concorrentes: lê as "
  "linhas da serial, converte-as em JSON e publica no broker; recebe os comandos do tópico assinado, converte-os em "
  "linhas seriais e os envia ao Arduino; e dispara os lembretes nos horários configurados.")
tabela("Protocolo serial entre Arduino e ponte", ["Sentido", "Formato da linha", "Significado"],
       [["Arduino → PC", "HELLO,PORTA_COMPRIMIDOS,1.0", "Inicialização do firmware"],
        ["Arduino → PC", "EVT,TAMPA,ABERTA|FECHADA,<adc>,<millis>", "Mudança de estado do sensor"],
        ["Arduino → PC", "EVT,DOSE,TOMADA|ESQUECIDA,<adc>,<millis>", "Resultado do lembrete"],
        ["Arduino → PC", "TEL,<adc>,<tampa>,<alarme>,<led>,<buzzer>", "Telemetria a cada 5 s"],
        ["Arduino → PC", "ACK,<id>,<comando>,OK|ERRO", "Confirmação após acionar o atuador"],
        ["PC → Arduino", "CMD,<id>,<comando>", "Comando ao atuador"]], [3.0, 7.5, 5.5])
p("As funções de conversão ficam no módulo protocolo.py. A função linha_para_mensagem() recebe uma linha serial e o "
  "instante de chegada e devolve o subtópico e a carga JSON correspondentes; por exemplo, a linha "
  "EVT,TAMPA,ABERTA,812,53120 torna-se a publicação no subtópico sensor/tampa da carga {\"estado\": \"aberta\", "
  "\"adc\": 812, \"millis_arduino\": 53120, \"t_ponte\": ...}. A função comando_para_linha() faz o caminho inverso: "
  "valida o comando recebido do MQTT, que pode ser texto simples (ALARME_ON) ou JSON ({\"id\": \"a1b2\", \"comando\": "
  "\"LED_ON\"}), e gera a linha CMD,a1b2,LED_ON. Linhas ou comandos fora do protocolo são descartados.")

h2("3.6 Protocolo MQTT e serviços utilizados")
p("O MQTT (Message Queuing Telemetry Transport) é um protocolo de mensagens leve, padronizado pela OASIS, que opera "
  "sobre TCP/IP segundo o modelo publicação/assinatura (OASIS, 2014). Os clientes não se comunicam diretamente: "
  "publicam mensagens em tópicos hierárquicos em um servidor intermediário, o broker, que as entrega a todos os "
  "clientes inscritos nesses tópicos. Recursos do protocolo utilizados no projeto:")
for item in (
    ("Qualidade de serviço (QoS) 1", ": garante que cada mensagem seja entregue pelo menos uma vez, com confirmação do broker."),
    ("Mensagens retidas (retain)", ": o broker guarda a última telemetria e o status, entregues a qualquer cliente que se conecte depois."),
    ("Last Will and Testament", ": se a ponte cair sem se desconectar corretamente, o broker publica \"offline\" no tópico status."),
    ("Keep-alive de 30 s e reconexão automática", ": detectam quedas de rede; o controle local no Arduino continua funcionando mesmo sem internet."),
):
    marcador(B(item[0]), item[1])
p("Foi utilizado o broker público da HiveMQ (broker.hivemq.com, porta TCP 1883), gratuito e sem cadastro (HIVEMQ, 2026). "
  "Por ser público, os tópicos usam um prefixo exclusivo e o broker é adequado apenas para demonstração; a ponte já "
  "aceita usuário, senha e TLS (porta 8883) para uso com um broker privado. O cliente do cuidador pode ser qualquer "
  "cliente MQTT padrão, como o MQTT Explorer no computador ou o aplicativo IoT MQTT Panel no celular; nos registros "
  "e nas medições deste trabalho foi utilizado um cliente em Python (paho-mqtt) que assina todos os tópicos do "
  "dispositivo. A Tabela 4 lista os tópicos.")
tabela("Tópicos MQTT (base: mackenzie/portacomprimidos/caixa01)", ["Tópico", "Publicador → assinante", "Conteúdo"],
       [["…/sensor/tampa", "ponte → cuidador", "estado aberta/fechada, leitura do ADC e carimbo de tempo"],
        ["…/evento", "ponte → cuidador", "lembrete_disparado, dose_tomada ou dose_esquecida"],
        ["…/telemetria (retida)", "ponte → cuidador", "leitura do LDR e estados de tampa, alarme, LED e buzzer"],
        ["…/ack", "ponte → cuidador", "confirmação de cada comando executado"],
        ["…/status (retida, LWT)", "ponte/broker → cuidador", "online ou offline"],
        ["…/cmd", "cuidador → ponte", "ALARME_ON/OFF, LED_ON/OFF, BUZZER_ON/OFF, STATUS"]], [4.5, 4.5, 7.0])

h2("3.7 Software desenvolvido")
p("A Figura 4 apresenta a arquitetura da solução, com os quatro elementos: dispositivo (Arduino com sensor e "
  "atuadores), ponte serial-MQTT, broker na internet e clientes. O software é composto pelo firmware "
  "porta_comprimidos.ino, desenvolvido na Arduino IDE 2 em C++, e pelos programas Python ponte_mqtt.py, protocolo.py, "
  "medir.py e grafico.py. O firmware não usa funções bloqueantes (delay): o laço principal verifica, a cada "
  "iteração, se chegou comando pela serial, se é hora de ler o sensor, de alternar o alarme ou de enviar telemetria, "
  "como mostra o fluxograma da Figura 5.")
figura("arquitetura.png", "Arquitetura da solução", 16)
figura("fluxograma.png", "Fluxograma de funcionamento do firmware", 13)
p("O pseudocódigo a seguir resume a lógica do firmware:")
codigo("""
INÍCIO
  configurar D7 (LED) e D8 (buzzer) como saída, desligados
  iniciar serial a 57600 bps; ler LDR; enviar HELLO e TEL
  REPITA PARA SEMPRE
    SE chegou "CMD,id,comando" ENTÃO executar comando; enviar "ACK,id,comando,OK"
    A CADA 20 ms:
      adc ← ler A0
      SE tampa fechada E adc > LIMIAR_ABRE ENTÃO
        tampa ← aberta; enviar EVT,TAMPA,ABERTA
        SE alarme ativo ENTÃO parar alarme; enviar EVT,DOSE,TOMADA
      SENÃO SE tampa aberta E adc < LIMIAR_FECHA ENTÃO
        tampa ← fechada; enviar EVT,TAMPA,FECHADA
    SE alarme ativo:
      SE passou 10 min ENTÃO parar alarme; enviar EVT,DOSE,ESQUECIDA
      SENÃO a cada 500 ms inverter LED e buzzer
    A CADA 5 s: enviar TEL,adc,tampa,alarme,led,buzzer
FIM
""")
p("Os casos de uso principais são: (1) o paciente é lembrado no horário e abre a caixa, gerando o evento dose_tomada; "
  "(2) o paciente não abre a caixa e o cuidador recebe dose_esquecida; (3) o cuidador dispara ou cancela o lembrete "
  "remotamente pelo tópico cmd; (4) o cuidador consulta o estado atual pela telemetria retida e pelo status online/offline.")

h2("3.8 Método de medição dos tempos de resposta")
p("Para obter tempos confiáveis sem sincronizar relógios de dispositivos diferentes, o script medir.py é executado "
  "no mesmo computador da ponte, de modo que todas as marcações usam o mesmo relógio, mas toda a comunicação passa "
  "pelo broker na internet. No caso dos atuadores, o script publica o comando no tópico cmd e registra o instante "
  "t0; o Arduino só envia o ACK depois de alterar o pino do atuador, e a ponte registra o instante de chegada desse "
  "ACK. O tempo de resposta é a diferença entre esses instantes e inclui o trajeto computador → broker → ponte → "
  "serial → acionamento. No caso do sensor, a ponte registra o instante em que a linha de detecção chega pela serial, "
  "e o script registra o instante em que a mensagem publicada chega a ele pelo broker. Foram feitas quatro medições "
  "para o sensor e para cada atuador.")

h2("3.9 Ferramentas")
p("Foram utilizados: Arduino IDE 2 e arduino-cli para compilar e gravar o firmware; Python 3 com pySerial, paho-mqtt e matplotlib para a ponte, as "
  "medições e os gráficos; MQTT Explorer e/ou IoT MQTT Panel como clientes; schemdraw e matplotlib para o esquema "
  "elétrico, o diagrama de montagem, a arquitetura e o fluxograma;"
  " Git e GitHub para versionamento e documentação; e Microsoft Word para a redação do artigo.")

# ================================================================== 4 RESULTADOS
h1("4 Resultados")
h2("4.1 Protótipo montado")
p("A Figura 6 mostra o protótipo montado. O Arduino Uno fica ligado por USB ao notebook que executa a ponte MQTT, e "
  "a protoboard reúne o divisor de tensão do LDR com o resistor de 10 kΩ, o LED vermelho com o resistor de 220 Ω e o "
  "buzzer ativo. O firmware foi compilado e gravado na placa, ocupando 3.574 bytes (11%) da memória de programa. Nos "
  "testes de bancada, ao enviar ALARME_ON o LED e o buzzer passaram a piscar e apitar a cada 500 ms; ao cobrir o LDR "
  "o sistema registrou a tampa fechada e, ao descobri-lo com o alarme ativo, registrou a tampa aberta, gerou o "
  "evento DOSE,TOMADA e desligou o alarme automaticamente, como previsto no fluxograma.")
figura("fotos/prototipo_montado.jpg", "Protótipo montado: Arduino Uno ligado ao notebook e protoboard com LDR, LED, resistores e buzzer",
       14, fonte_txt="Acervo do autor (2026).")

h2("4.2 Comunicação com o broker MQTT")
p("A Figura 7 reproduz trechos do registro da ponte durante os ensaios: a abertura da porta serial a 57600 bps, a "
  "conexão ao broker broker.hivemq.com, a assinatura do tópico de comandos, comandos recebidos pelo MQTT e repassados "
  "ao Arduino (MQTT -> serial), as confirmações publicadas no tópico ack e as mudanças de estado do sensor publicadas "
  "em sensor/tampa, com a leitura do conversor (por exemplo, 131 com a tampa fechada e 382 com a tampa aberta). A "
  "Figura 8 mostra as mensagens recebidas por um cliente do cuidador inscrito em todos os tópicos do dispositivo: o "
  "status online retido, a telemetria periódica, o comando ALARME_ON, seu ACK e a telemetria seguinte indicando "
  "alarme, LED e buzzer ligados, seguidos do comando ALARME_OFF e do retorno ao estado desligado.")
figura("log_ponte.png", "Registro da ponte serial-MQTT em funcionamento (trechos)", 16, fonte_txt="Acervo do autor (2026).")
figura("log_cliente_mqtt.png", "Mensagens recebidas pelo cliente MQTT do cuidador", 16, fonte_txt="Acervo do autor (2026).")

h2("4.3 Tempos de resposta")
p("A Tabela 5 apresenta as quatro medições do sensor e de cada atuador e as respectivas médias; a Figura 9 "
  "apresenta os mesmos dados em gráfico.")
linhas_t = []
for item in ("LDR (sensor)", "LED (atuador)", "Buzzer (atuador)"):
    valores = (MED or {}).get(item)
    for n in range(1, 5):
        v = f"{valores[n - 1]:.1f} ms".replace(".", ",") if valores and len(valores) >= n else ("[___] ms", {"preencher": True})
        linhas_t.append([str(n), item, v])
    media = f"{sum(valores) / len(valores):.1f} ms".replace(".", ",") if valores else ("[___] ms", {"preencher": True})
    linhas_t.append([("Média", {"negrito": True}), (item, {"negrito": True}),
                     (media, {"negrito": True}) if isinstance(media, str) else media])
tabela("Tempos de resposta medidos via broker MQTT", ["Núm. medida", "Sensor/atuador", "Tempo de resposta"],
       linhas_t, [3.0, 6.5, 5.0])
figura("../../resultados/tempos_resposta.png" if MED else None, "Tempos de resposta do sensor e dos atuadores", 16,
       pendente="gráfico resultados/tempos_resposta.png gerado pelo grafico.py")
if MED:
    faixa = {k: (min(v), max(v)) for k, v in MED.items()}
    p("As médias foram de ", ms(M_LED), " para o LED, ", ms(M_BUZ), " para o buzzer e ", ms(M_LDR),
      " para o sensor. Os dois atuadores apresentaram tempos semelhantes, o que é esperado, pois percorrem o mesmo "
      "caminho (cliente → broker → ponte → serial → pino) e diferem apenas no pino acionado. O sensor teve a maior "
      f"variação, de {faixa['LDR (sensor)'][0]:.0f} a {faixa['LDR (sensor)'][1]:.0f} ms. Em todos os casos o tempo é "
      "dominado pelo trajeto pela internet até o broker público, compartilhado com outros usuários e sem garantia de "
      "desempenho; a parte local (serial a 57600 bps e acionamento do pino) representa poucos milissegundos. Tempos "
      "da ordem de meio segundo são plenamente adequados à aplicação, cuja escala de tempo é de minutos: o cuidador é "
      "informado quase instantaneamente de que a dose foi tomada.")
else:
    p(F("[Rode medir.py e grafico.py com o hardware real e gere o artigo de novo para preencher esta análise.]"))

h2("4.4 Principais problemas enfrentados e soluções")
for prob, sol in (
    ("Tema inicial sem relação com saúde.", "A proposta de iluminação automática foi reformulada para o porta-comprimidos, alinhado à ODS 3, reaproveitando o sensoriamento com LDR."),
    ("Arduino Uno sem interface de rede.", "Foi criada a ponte serial-USB ⇄ MQTT em Python, mantendo a comunicação com a internet sem precisar adquirir uma nova placa."),
    ("Oscilação da leitura do LDR perto do limite.", "Uso de histerese com dois limiares calibrados experimentalmente."),
    ("Medir latência entre dispositivos com relógios diferentes.", "Medição no mesmo computador e ACK enviado somente após o acionamento do atuador."),
    ("Placa não gravava: \"dispositivo conectado ao sistema não está funcionando\".", "O Windows havia instalado as versões 3.9 e 4.0 do driver do conversor USB-serial CH340, incompatíveis com o chip da placa compatível. Foi instalada manualmente a versão 3.5.2019.1, obtida no Catálogo do Microsoft Update, e a gravação passou a funcionar."),
    ("Limiar inicial do LDR muito próximo da luz ambiente.", "Com LIMIAR_ABRE = 600 e leitura ambiente de cerca de 594, o sistema detectava aberturas indevidas; após medir claro (≈ 594) e escuro (20 a 35), os limiares passaram a 300 e 150."),
    ("Caractere perdido na comunicação serial a 115200 bps.", "Uma linha chegou corrompida (EVT,AMPA em vez de EVT,TAMPA). A velocidade foi reduzida para 57600 bps, que tem menor erro de clock no ATmega328P a 16 MHz; em um teste com 300 comandos seguidos, as 605 linhas recebidas foram válidas."),
    ("Reinício do Uno ao abrir a porta serial e porta ocupada pelo Monitor Serial.", "A ponte espera 2 s após abrir a serial; o Monitor Serial é fechado antes de iniciar a ponte."),
    ("Instabilidade possível do broker público.", "Reconexão automática, QoS 1, mensagens retidas e Last Will para indicar a queda."),
):
    marcador(B(prob), " ", sol)

h2("4.5 Vídeo-demonstração e repositório")
p("O vídeo-demonstração do funcionamento do projeto com MQTT está disponível em: ",
  LINK_VIDEO or F("[COLE O LINK DO YOUTUBE (não listado)]"), ".", recuo=False)
p("O repositório com o código-fonte, os dados das medições e a documentação de hardware, interfaces e protocolos "
  "está disponível em: ", LINK_GITHUB or F("[COLE O LINK DO GITHUB]"), ".", recuo=False)

# ================================================================== 5 CONCLUSÕES
h1("5 Conclusões")
p(B("Os objetivos propostos foram alcançados? "),
  "Sim. O protótipo detecta a abertura da caixa pelo LDR, emite o lembrete com LED e buzzer, informa ao cuidador se a "
  "dose foi tomada ou esquecida e aceita comandos remotos, com toda a comunicação passando por um broker MQTT na "
  "internet. Os tempos médios de resposta, de ", ms(M_ATU), " para os atuadores e ", ms(M_LDR),
  " para o sensor, são muito inferiores à escala de tempo de um lembrete de medicação.")
p(B("Quais são os principais problemas enfrentados e como foram resolvidos? "),
  "Os principais foram a necessidade de reformular o tema para a área da saúde; a ausência de rede no Arduino Uno, "
  "resolvida com a ponte serial-MQTT; a incompatibilidade do driver CH340 do Windows com a placa, resolvida com a "
  "instalação da versão 3.5; a calibração do LDR, resolvida com medições em claro e escuro e histerese; a perda de "
  "caracteres na serial, resolvida com a redução para 57600 bps; e a forma de medir a latência de modo confiável, "
  "resolvida com marcações no mesmo relógio e confirmação após o acionamento (seção 4.4).")
p(B("Quais são as vantagens e desvantagens do projeto? "),
  "Vantagens: baixo custo (componentes de poucos reais), montagem simples, uso de protocolo aberto e padronizado, "
  "acompanhamento remoto de qualquer lugar com clientes gratuitos e funcionamento local do alarme mesmo sem internet. "
  "Desvantagens: dependência de um computador ligado para a ponte; o LDR indica que a caixa foi aberta, mas não "
  "garante que o comprimido foi ingerido; o broker público não oferece autenticação nem privacidade; e há um único "
  "compartimento, sem distinguir medicamentos diferentes.")
p(B("O que deveria/poderia ser feito para melhorar o projeto? "),
  "Substituir o Arduino Uno por ESP32 ou NodeMCU para eliminar o computador; usar broker privado com usuário, senha "
  "e TLS; adicionar compartimentos por horário com um sensor para cada um; acionar o buzzer por transistor e incluir "
  "bateria; desenvolver um aplicativo ou painel próprio com histórico de adesão; e configurar os horários "
  "remotamente pelo MQTT.")

# ================================================================== REFERÊNCIAS
h1("Referências")
refs = [
    ("ALVAREZ-CAMPANA, M. et al. Smart CEI Moncloa: an IoT-based platform for people flow and environmental monitoring "
     "on a smart university campus. ", "Sensors", ", Basel, v. 17, n. 12, p. 2856, 2017. DOI: 10.3390/s17122856."),
    ("ARDUINO. ", "Arduino UNO R3", ". Disponível em: https://docs.arduino.cc/hardware/uno-rev3/. Acesso em: 29 nov. 2026."),
    ("ECLIPSE FOUNDATION. ", "Eclipse Paho MQTT Python client", ". Disponível em: https://pypi.org/project/paho-mqtt/. Acesso em: 29 nov. 2026."),
    ("HAYES, T. L. et al. A study of medication-taking and unobtrusive, intelligent reminding. ",
     "Telemedicine and e-Health", ", New Rochelle, v. 15, n. 8, p. 770-776, 2009. DOI: 10.1089/tmj.2009.0033."),
    ("HIVEMQ. ", "Public MQTT broker", ". Disponível em: https://www.hivemq.com/mqtt/public-mqtt-broker/. Acesso em: 29 nov. 2026."),
    ("JABBAR, W. A. et al. IoT-BBMS: Internet of Things-based baby monitoring system for smart cradle. ",
     "IEEE Access", ", Piscataway, v. 7, p. 93791-93805, 2019. DOI: 10.1109/ACCESS.2019.2928481."),
    ("KASHYAP, M.; SHARMA, V.; GUPTA, N. Taking MQTT and NodeMcu to IOT: communication in Internet of Things. ",
     "Procedia Computer Science", ", Amsterdam, v. 132, p. 1611-1618, 2018. DOI: 10.1016/j.procs.2018.05.126."),
    ("MQTT.ORG. ", "MQTT: the standard for IoT messaging", ". Disponível em: https://mqtt.org/. Acesso em: 29 nov. 2026."),
    ("NAÇÕES UNIDAS BRASIL. ", "Objetivo de Desenvolvimento Sustentável 3: saúde e bem-estar",
     ". Disponível em: https://brasil.un.org/pt-br/sdgs/3. Acesso em: 29 nov. 2026."),
    ("OASIS. ", "MQTT version 3.1.1", ". Edited by Andrew Banks and Rahul Gupta. [S. l.]: OASIS, 2014. Disponível em: "
     "http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html. Acesso em: 29 nov. 2026."),
    ("PYSERIAL. ", "pySerial documentation", ". Disponível em: https://pyserial.readthedocs.io/. Acesso em: 29 nov. 2026."),
    ("SABATÉ, E. (ed.). ", "Adherence to long-term therapies: evidence for action",
     ". Geneva: World Health Organization, 2003."),
    ("UNIVERSIDADE PRESBITERIANA MACKENZIE. ", "Guia Mackenzie de trabalhos acadêmicos",
     ". São Paulo: Editora Mackenzie, 2015. Disponível em: https://www.mackenzie.br/fileadmin/user_upload/"
     "Guia_Mackenzie_trabalhos_academicos_online_c_protecao.pdf. Acesso em: 29 nov. 2026."),
]
for antes, destaque, depois in refs:
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.space_after = Pt(12)
    texto(par, antes)
    texto(par, destaque, negrito=True)
    texto(par, depois)

doc.save(SAIDA)
print(f"Artigo salvo em {SAIDA}")
