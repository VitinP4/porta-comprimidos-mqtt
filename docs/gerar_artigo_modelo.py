"""Gera os artigos no MODELO OFICIAL da disciplina (docs/modelo/modelo_artigo.docx).

    python docs/gerar_artigo_modelo.py          # gera A1, A2, A3 e A4 em docs/entregas/
    python docs/gerar_artigo_modelo.py A4       # só um

Cada entrega acumula as seções pedidas nos enunciados:
  A1 – Abstract, Resumo, Introdução, Referências
  A2 – + Materiais e métodos (componentes com imagem e fonte, plataforma, ferramentas, MQTT previsto)
  A3 – + modelo de montagem, funcionamento de sensor/atuadores, revisão da plataforma
  A4 – + software, medições, Resultados, Conclusões, links do vídeo e do GitHub
Trechos em AMARELO precisam ser preenchidos pelo aluno.
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

RAIZ = Path(__file__).resolve().parent.parent
MODELO = RAIZ / "docs" / "modelo" / "modelo_artigo.docx"
IMG = RAIZ / "docs" / "img"
SAIDA = RAIZ / "docs" / "entregas"

LINK_GITHUB = "https://github.com/VitinP4/porta-comprimidos-mqtt"
LINK_VIDEO = ""  # colar o link não listado do YouTube

NOMES = {
    "A1": "A1_Introducao",
    "A2": "A2_Materiais_e_Metodos",
    "A3": "A3_Montagem_e_Funcionamento",
    "A4": "A4_Artigo_Final",
}

REFERENCIAS = [  # (marca procurada no texto, referência ABNT: antes, destaque, depois)
    ("Alvarez-Campana", ("ALVAREZ-CAMPANA, M. et al. Smart CEI Moncloa: an IoT-based platform for people flow and "
                         "environmental monitoring on a smart university campus. ", "Sensors",
                         ", Basel, v. 17, n. 12, p. 2856, 2017. DOI: 10.3390/s17122856.")),
    ("ARDUINO, 2026", ("ARDUINO. ", "Arduino UNO R3",
                       ". Disponível em: https://docs.arduino.cc/hardware/uno-rev3/. Acesso em: 29 nov. 2026.")),
    ("ECLIPSE FOUNDATION", ("ECLIPSE FOUNDATION. ", "Eclipse Paho MQTT Python client",
                            ". Disponível em: https://pypi.org/project/paho-mqtt/. Acesso em: 29 nov. 2026.")),
    ("Hayes", ("HAYES, T. L. et al. A study of medication-taking and unobtrusive, intelligent reminding. ",
               "Telemedicine and e-Health", ", New Rochelle, v. 15, n. 8, p. 770-776, 2009. DOI: 10.1089/tmj.2009.0033.")),
    ("HIVEMQ", ("HIVEMQ. ", "Public MQTT broker",
                ". Disponível em: https://www.hivemq.com/mqtt/public-mqtt-broker/. Acesso em: 29 nov. 2026.")),
    ("Jabbar", ("JABBAR, W. A. et al. IoT-BBMS: Internet of Things-based baby monitoring system for smart cradle. ",
                "IEEE Access", ", Piscataway, v. 7, p. 93791-93805, 2019. DOI: 10.1109/ACCESS.2019.2928481.")),
    ("Kashyap", ("KASHYAP, M.; SHARMA, V.; GUPTA, N. Taking MQTT and NodeMcu to IOT: communication in Internet of "
                 "Things. ", "Procedia Computer Science", ", Amsterdam, v. 132, p. 1611-1618, 2018. "
                 "DOI: 10.1016/j.procs.2018.05.126.")),
    ("MQTT.ORG", ("MQTT.ORG. ", "MQTT: the standard for IoT messaging",
                  ". Disponível em: https://mqtt.org/. Acesso em: 29 nov. 2026.")),
    ("NAÇÕES UNIDAS BRASIL", ("NAÇÕES UNIDAS BRASIL. ", "Objetivo de Desenvolvimento Sustentável 3: saúde e bem-estar",
                              ". Disponível em: https://brasil.un.org/pt-br/sdgs/3. Acesso em: 29 nov. 2026.")),
    ("OASIS", ("OASIS. ", "MQTT version 3.1.1", ". Edited by Andrew Banks and Rahul Gupta. [S. l.]: OASIS, 2014. "
               "Disponível em: http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html. Acesso em: 29 nov. 2026.")),
    ("PYSERIAL", ("PYSERIAL. ", "pySerial documentation",
                  ". Disponível em: https://pyserial.readthedocs.io/. Acesso em: 29 nov. 2026.")),
    ("SABATÉ", ("SABATÉ, E. (ed.). ", "Adherence to long-term therapies: evidence for action",
                ". Geneva: World Health Organization, 2003.")),
    ("UNIVERSIDADE PRESBITERIANA MACKENZIE", ("UNIVERSIDADE PRESBITERIANA MACKENZIE. ", "Guia Mackenzie de trabalhos acadêmicos",
                                              ". São Paulo: Editora Mackenzie, 2015. Disponível em: https://www.mackenzie.br/"
                                              "fileadmin/user_upload/Guia_Mackenzie_trabalhos_academicos_online_c_protecao.pdf. "
                                              "Acesso em: 29 nov. 2026.")),
]


def carregar_medicoes():
    arq = RAIZ / "resultados" / "medicoes.csv"
    if not arq.exists():
        return {}
    dados = defaultdict(list)
    with arq.open(encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            if linha["modo"] != "real":
                return {}
            dados[linha["sensor_atuador"]].append(float(linha["tempo_ms"]))
    return {k: v[-4:] for k, v in dados.items()}


def num(v: float, casas=1) -> str:
    return f"{v:.{casas}f}".replace(".", ",")


class Artigo:
    def __init__(self, nivel: str) -> None:
        self.nivel = nivel
        self.n = int(nivel[1])
        self.doc = Document(str(MODELO))
        self.textos: list[str] = []
        self.figs: list[str] = []
        self.tabs: list[str] = []
        self.secao = 0
        self.subsecao = 0
        self.primeiro = True  # primeiro parágrafo após título fica sem recuo
        self._limpar_corpo()

    # ---------------- preparação do modelo
    def _limpar_corpo(self) -> None:
        pars = self.doc.paragraphs
        for p in pars[7:]:  # do "1. Introdução" em diante (mantém título, autores, quebra de seção e resumos)
            p._p.getparent().remove(p._p)
        for t in self.doc.tables:
            t._tbl.getparent().remove(t._tbl)

    @staticmethod
    def _trocar_texto(par, *runs):
        for r in list(par.runs):
            r._r.getparent().remove(r._r)
        for texto, fmt in runs:
            run = par.add_run(texto)
            for k, v in fmt.items():
                if k == "sup":
                    run.font.superscript = v
                elif k == "preencher":
                    run.font.highlight_color = WD_COLOR_INDEX.YELLOW
                else:
                    setattr(run, k, v)

    def cabecalho(self, abstract: str, resumo: str) -> None:
        p = self.doc.paragraphs
        self._trocar_texto(p[0], ("Porta-comprimidos inteligente: lembrete de medicação e monitoramento remoto via MQTT", {}))
        self._trocar_texto(p[1], ("Victor Nascimento Arruda", {}), ("1", {"sup": True}),
                           (", Wallace Rodrigues de Santana", {}), ("1", {"sup": True}))
        self._trocar_texto(p[3], ("10441622@mackenzista.com.br", {}))
        self._trocar_texto(p[5], ("Abstract.", {"bold": True}), (" " + abstract, {"italic": True}))
        self._trocar_texto(p[6], ("Resumo.", {"bold": True}), (" " + resumo, {}))
        self.textos += [abstract, resumo]

    # ---------------- blocos de conteúdo
    def h1(self, titulo: str) -> None:
        self.secao += 1
        self.subsecao = 0
        self.doc.add_paragraph(f"{self.secao}. {titulo}", style="Heading 1")
        self.primeiro = True

    def h2(self, titulo: str) -> None:
        self.subsecao += 1
        self.doc.add_paragraph(f"{self.secao}.{self.subsecao}. {titulo}", style="Heading 2")
        self.primeiro = True

    def p(self, *partes, recuo=None):
        par = self.doc.add_paragraph(style="Normal")
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        usar_recuo = (not self.primeiro) if recuo is None else recuo
        if usar_recuo:
            par.paragraph_format.first_line_indent = Cm(1.25)
        self.primeiro = False
        for parte in partes:
            texto, fmt = (parte, {}) if isinstance(parte, str) else parte
            run = par.add_run(texto)
            run.bold = fmt.get("b")
            run.italic = fmt.get("i")
            if fmt.get("f"):
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW
            self.textos.append(texto)
        return par

    def item(self, *partes):
        par = self.p("– ", *partes, recuo=False)
        par.paragraph_format.left_indent = Cm(0.8)
        par.paragraph_format.first_line_indent = Cm(-0.4)
        self.primeiro = False
        return par

    def legenda(self, texto: str) -> None:
        cap = self.doc.add_paragraph(texto, style="Caption")
        if len(texto) > 85:  # regra do modelo: legenda longa justificada com recuo de 0,8 cm
            cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            cap.paragraph_format.left_indent = Cm(0.8)
            cap.paragraph_format.right_indent = Cm(0.8)
        self.textos.append(texto)

    def fig_num(self, chave: str) -> int:
        return self.figs.index(chave) + 1

    def tab_num(self, chave: str) -> int:
        return self.tabs.index(chave) + 1

    def figura(self, chave: str, arquivo: str, titulo: str, largura=14.0, fonte="Autor (2026)") -> None:
        par = self.doc.add_paragraph(style="Figure")
        par.paragraph_format.keep_with_next = True
        caminho = (IMG / arquivo).resolve()
        if not caminho.exists():
            caminho = (RAIZ / arquivo).resolve()
        par.add_run().add_picture(str(caminho), width=Cm(largura))
        self.legenda(f"Figura {self.fig_num(chave)} - {titulo}. Fonte: {fonte}.")
        self.primeiro = True

    def tabela(self, chave: str, titulo: str, cabecalho: list[str], linhas: list[list], larguras: list[float]) -> None:
        self.legenda(f"Tabela {self.tab_num(chave)} - {titulo}")
        t = self.doc.add_table(rows=1, cols=len(cabecalho))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        bordas = OxmlElement("w:tblBorders")
        for lado in ("top", "bottom", "insideH"):  # só linhas horizontais finas, como pede o modelo
            el = OxmlElement(f"w:{lado}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:color"), "000000")
            bordas.append(el)
        t._tbl.tblPr.append(bordas)
        for i, c in enumerate(cabecalho):
            self._cel(t.rows[0].cells[i], c, negrito=True)
        for linha in linhas:
            cels = t.add_row().cells
            for i, valor in enumerate(linha):
                self._cel(cels[i], valor)
        for linha in t.rows:
            for i, w in enumerate(larguras):
                linha.cells[i].width = Cm(w)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(0)
        self.primeiro = True

    def _cel(self, cel, valor, negrito=False):
        cel.text = ""
        par = cel.paragraphs[0]
        par.paragraph_format.space_before = Pt(2)
        par.paragraph_format.space_after = Pt(2)
        texto, fmt = (valor, {}) if isinstance(valor, str) else valor
        run = par.add_run(texto)
        run.font.size = Pt(10)
        run.bold = negrito or fmt.get("b")
        if fmt.get("f"):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        self.textos.append(texto)

    def codigo(self, bloco: str) -> None:
        for linha in bloco.strip("\n").split("\n"):
            par = self.doc.add_paragraph(style="Normal")
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            par.paragraph_format.space_before = Pt(0)
            par.paragraph_format.left_indent = Cm(0.8)
            run = par.add_run(linha or " ")
            run.font.name = "Courier New"
            run.font.size = Pt(8.5)
        self.primeiro = True

    def referencias(self) -> None:
        self.h1("Referências")
        corpo = "\n".join(self.textos)
        for marca, (antes, destaque, depois) in REFERENCIAS:
            if marca in corpo:
                par = self.doc.add_paragraph(style="Reference")
                par.add_run(antes)
                par.add_run(destaque).bold = True
                par.add_run(depois)

    def salvar(self) -> Path:
        SAIDA.mkdir(exist_ok=True)
        destino = SAIDA / f"{NOMES[self.nivel]}_Victor_Arruda.docx"
        self.doc.save(destino)
        return destino


# ====================================================================== conteúdo
def gerar(nivel: str) -> Path:
    a = Artigo(nivel)
    n = a.n
    med = carregar_medicoes() if n >= 4 else {}
    media = {k: sum(v) / len(v) for k, v in med.items()}
    m_atu = (media["LED (atuador)"] + media["Buzzer (atuador)"]) / 2 if len(media) == 3 else None

    a.figs = (["componentes"] + (["esquema", "protoboard"] if n >= 3 else []) + ["arquitetura"]
              + (["fluxograma"] if n >= 3 else []) + (["prototipo", "log_ponte", "log_cliente", "grafico"] if n >= 4 else []))
    a.tabs = ["materiais"] + (["ligacoes"] if n >= 3 else []) + ["protocolo", "topicos"] + (["tempos"] if n >= 4 else [])

    # ---------------- Abstract / Resumo (até 10 linhas cada)
    fim_en = (f" Measured response times averaged {num(m_atu, 0)} ms for the actuators and "
              f"{num(media['LDR (sensor)'], 0)} ms for the sensor, adequate for remote medication follow-up."
              if m_atu else " This paper describes the proposal and the development of the prototype.")
    fim_pt = (f" Os tempos médios de resposta medidos foram de {num(m_atu, 0)} ms para os atuadores e "
              f"{num(media['LDR (sensor)'], 0)} ms para o sensor, adequados ao acompanhamento remoto da medicação."
              if m_atu else " Este artigo descreve a proposta e o desenvolvimento do protótipo.")
    a.cabecalho(
        "Poor medication adherence is a public health problem, especially among older adults. Aligned with Sustainable "
        "Development Goal 3, this work presents an IoT smart pill box: a light sensor (LDR) inside the box detects when "
        "the lid is opened, and an LED and a buzzer issue the reminder at dose time. An Arduino Uno performs local "
        "control and talks over serial-USB to a Python bridge that publishes events to an MQTT broker on the internet "
        "and receives remote commands from a caregiver." + fim_en,
        "A baixa adesão ao tratamento medicamentoso é um problema de saúde pública, sobretudo entre idosos. Alinhado à "
        "ODS 3 (Saúde e bem-estar), este trabalho apresenta um porta-comprimidos inteligente baseado em Internet das "
        "Coisas: um sensor de luz (LDR) dentro da caixa detecta a abertura da tampa, e um LED e um buzzer emitem o "
        "lembrete no horário da dose. Um Arduino Uno faz o controle local e se comunica por serial-USB com uma ponte em "
        "Python, que publica os eventos em um broker MQTT na internet e recebe comandos remotos de um cuidador." + fim_pt,
    )

    # ---------------- 1. Introdução
    a.h1("Introdução")
    a.p("A adesão ao tratamento, isto é, tomar o medicamento na dose e no horário prescritos, é determinante para o "
        "controle de doenças crônicas como hipertensão, diabetes e insuficiência cardíaca. Segundo a Organização Mundial "
        "da Saúde, a adesão média a terapias de longo prazo em países desenvolvidos é de apenas cerca de 50%, sendo ainda "
        "menor em países em desenvolvimento (SABATÉ, 2003). O esquecimento é uma das causas mais frequentes, agravada em "
        "idosos que usam vários medicamentos e moram sozinhos, situação em que familiares e cuidadores não conseguem "
        "acompanhar diariamente se as doses foram tomadas.")
    a.p("O problema relaciona-se diretamente ao Objetivo de Desenvolvimento Sustentável 3 da Organização das Nações "
        "Unidas, que visa assegurar uma vida saudável e promover o bem-estar para todos, em todas as idades, incluindo a "
        "redução da mortalidade prematura por doenças não transmissíveis (NAÇÕES UNIDAS BRASIL, 2026). A Internet das "
        "Coisas (IoT) permite conectar objetos simples do cotidiano, como uma caixa de remédios, a serviços na internet, "
        "viabilizando lembretes automáticos e acompanhamento remoto com baixo custo.")
    a.h2("Descrição do projeto")
    a.p("Este trabalho desenvolve um porta-comprimidos inteligente. Um sensor de luminosidade (LDR) posicionado dentro "
        "da caixa identifica quando a tampa é aberta, pois a luz ambiente passa a incidir sobre ele. No horário da dose, "
        "definido por agenda ou por comando remoto, dois atuadores, um LED e um buzzer, sinalizam o lembrete de forma "
        "visual e sonora. Ao detectar a abertura da caixa durante o alarme, o sistema considera a dose tomada, desliga os "
        "atuadores e informa o evento; se a caixa não for aberta em 10 minutos, registra a dose como esquecida.")
    a.p("O controle local é feito por um Arduino Uno. Como essa placa não possui interface de rede, um programa em "
        "Python executado em um computador conectado por USB converte as mensagens seriais do Arduino em mensagens do "
        "protocolo MQTT e vice-versa. O MQTT é um padrão de mensageria leve baseado em publicação e assinatura "
        "(MQTT.ORG, 2026), que permite a um cuidador acompanhar os eventos e enviar comandos de qualquer lugar com "
        "acesso à internet.")
    a.h2("Trabalhos correlatos")
    a.p("A preocupação com lembretes de medicação e com o uso de sensores para apoiar o cuidado à saúde não é nova. "
        "Hayes et al. (2009) estudaram caixas de medicamentos instrumentadas e lembretes inteligentes em idosos, "
        "comparando um período sem lembretes, lembretes em horário fixo e lembretes contextuais, emitidos apenas quando "
        "a pessoa esquecia a dose; o estudo reforça que detectar a abertura da caixa e lembrar no momento certo melhora "
        "a adesão, princípio adotado neste projeto.")
    a.p("Com a popularização de placas de baixo custo e de protocolos leves, soluções desse tipo passaram a ser "
        "conectadas à internet. Jabbar et al. (2019) propuseram o IoT-BBMS, um berço inteligente que monitora o bebê "
        "com sensores, aciona atuadores e notifica os pais remotamente, com a mesma lógica de sensor, atuador e "
        "notificação remota empregada aqui. Kashyap, Sharma e Gupta (2018) compararam dois modelos de comunicação para "
        "IoT, um por serial-USB e outro por MQTT com módulo Wi-Fi ESP8266; a arquitetura deste trabalho combina os dois, "
        "usando a serial-USB entre o Arduino e o computador e o MQTT entre o computador e a internet. Alvarez-Campana et "
        "al. (2017) descrevem uma plataforma IoT de monitoramento em um campus universitário que usa MQTT para coletar "
        "dados de sensores distribuídos, evidenciando a adequação do protocolo para telemetria.")
    a.h2("Objetivos")
    a.p("O objetivo geral é desenvolver um protótipo de porta-comprimidos que lembre o usuário do horário da medicação, "
        "detecte a retirada da dose e permita o acompanhamento e o controle remoto por um cuidador por meio do "
        "protocolo MQTT. Os objetivos específicos são:")
    for t in ("montar o circuito de detecção de abertura da tampa com LDR em divisor de tensão;",
              "acionar LED e buzzer como atuadores do lembrete, de forma local e remota;",
              "desenvolver o firmware do Arduino Uno e a ponte serial-USB ⇄ MQTT em Python;",
              "medir os tempos de resposta do sensor e dos atuadores através do broker MQTT;",
              "documentar o projeto em repositório público no GitHub e em vídeo-demonstração."):
        a.item(t)

    if n >= 2:
        materiais_e_metodos(a, n, media)
    if n >= 4:
        resultados_e_conclusoes(a, med, media, m_atu)
    a.referencias()
    return a.salvar()


def materiais_e_metodos(a: Artigo, n: int, media: dict) -> None:
    a.h1("Materiais e métodos")
    a.p("Trata-se de um projeto aplicado e experimental, desenvolvido individualmente em etapas: definição do problema, "
        "especificação do hardware, montagem em protoboard, desenvolvimento do firmware e da ponte MQTT, testes "
        "funcionais e medição dos tempos de resposta. A redação, as citações e as referências seguem o Guia Mackenzie "
        "de trabalhos acadêmicos (UNIVERSIDADE PRESBITERIANA MACKENZIE, 2015).")

    a.h2("Componentes de hardware")
    a.p(f"A Figura {a.fig_num('componentes')} mostra os componentes utilizados e a Tabela {a.tab_num('materiais')} "
        "resume a função de cada um.")
    a.figura("componentes", "fotos/componentes.jpg",
             "Componentes do protótipo: Arduino Uno, resistores de 220 Ω e 10 kΩ, LDRs, buzzer ativo, LED, protoboard e jumpers",
             8.5)
    a.tabela("materiais", "Materiais utilizados no protótipo", ["Componente", "Qtd.", "Função no projeto"], [
        ["Arduino Uno R3 compatível (ATmega328P, USB-serial CH340)", "1", "Controle local, leitura do LDR, acionamento e comunicação serial"],
        ["LDR 5 mm (fotorresistor GL5528)", "1", "Sensor: detecta a abertura da tampa pela luz"],
        ["Resistor 10 kΩ, 1/4 W", "1", "Divisor de tensão com o LDR"],
        ["LED vermelho 5 mm", "1", "Atuador visual do lembrete"],
        ["Resistor 220 Ω, 1/4 W", "1", "Limita a corrente do LED"],
        ["Buzzer ativo 5 V", "1", "Atuador sonoro do lembrete"],
        ["Protoboard e jumpers", "1 conj.", "Montagem sem solda"],
        ["Cabo USB e computador com internet", "1", "Alimentação, gravação e ponte MQTT"],
    ], [6.2, 1.3, 7.5])
    a.p("O ", ("Arduino Uno", {"b": True}), " é uma placa de prototipagem baseada no microcontrolador ATmega328P de "
        "16 MHz, com 14 pinos digitais de entrada e saída, 6 entradas analógicas ligadas a um conversor A/D de 10 bits "
        "(valores de 0 a 1023), operação em 5 V e interface USB-serial integrada, usada tanto para gravar o programa "
        "quanto para a comunicação com o computador (ARDUINO, 2026).")
    a.p("O ", ("LDR", {"b": True}), " (light dependent resistor) é um resistor cuja resistência diminui com o aumento da "
        "luz incidente: no escuro chega a centenas de quilo-ohms e, sob iluminação ambiente, cai para poucos quilo-ohms. "
        "Por não fornecer tensão diretamente, é usado em um divisor de tensão com um resistor fixo de 10 kΩ, e a tensão "
        "no ponto médio é lida pela entrada analógica.")
    a.p("O ", ("buzzer ativo", {"b": True}), " possui oscilador interno e emite som apenas com nível lógico alto no pino, "
        "dispensando a geração de frequência pelo microcontrolador. O ", ("LED", {"b": True}), " é um diodo emissor de luz "
        "acionado por pino digital com resistor em série de 220 Ω, que limita a corrente a cerca de "
        "(5 − 2) V / 220 Ω ≈ 14 mA, dentro do limite do pino.")

    a.h2("Plataforma de prototipagem")
    a.p("Foi adotado o Arduino Uno por estar disponível, ter ampla documentação e oferecer conversor analógico-digital "
        "para o LDR. Como a placa não possui interface de rede, a conexão com a internet é feita por um computador ligado "
        "via USB, que executa a ponte entre a porta serial e o broker MQTT, alternativa prevista pela disciplina para "
        "placas sem rede. Na revisão da plataforma, foi considerada a troca por ESP32 ou NodeMCU, que têm Wi-Fi integrado "
        "e eliminariam o computador; a troca foi mantida como melhoria futura para não depender da compra de uma nova "
        "placa dentro do prazo. Não foi necessário shield, pois os componentes são ligados diretamente aos pinos.")

    if n >= 3:
        a.h2("Modelo de montagem")
        a.p("O LDR é ligado entre 5 V e a entrada analógica A0, e um resistor de 10 kΩ liga A0 ao GND, formando o "
            "divisor de tensão V(A0) = 5 V × 10 kΩ / (R", ("LDR", {"i": True}), " + 10 kΩ). Com a tampa fechada (escuro) a "
            "resistência do LDR é alta e a leitura é baixa; com a tampa aberta a resistência cai e a leitura sobe. O LED é "
            "ligado ao pino digital D7 por um resistor de 220 Ω, e o buzzer ativo, entre o pino D8 e o GND. Todos os GND "
            f"são comuns. A Figura {a.fig_num('esquema')} apresenta o esquema elétrico, incluindo o módulo de comunicação "
            f"(USB até o computador da ponte MQTT); a Figura {a.fig_num('protoboard')} mostra a posição de cada componente "
            f"na protoboard; e a Tabela {a.tab_num('ligacoes')} resume as ligações. No protótipo foi usada uma protoboard "
            "de 400 pontos com as mesmas ligações.")
        a.figura("esquema", "esquema_eletrico.png", "Esquema elétrico do protótipo com o módulo de comunicação USB", 15)
        a.figura("protoboard", "montagem_protoboard.png", "Diagrama de montagem na protoboard", 15)
        a.tabela("ligacoes", "Ligações elétricas", ["Pino do Arduino", "Ligação", "Componente"], [
            ["5V", "terminal 1 do LDR", "Sensor"], ["A0", "terminal 2 do LDR e resistor de 10 kΩ", "Sensor (divisor)"],
            ["GND", "10 kΩ, cátodo do LED e (−) do buzzer", "Referência comum"],
            ["D7", "resistor de 220 Ω → ânodo do LED", "Atuador 1"], ["D8", "(+) do buzzer ativo", "Atuador 2"],
            ["USB", "computador com a ponte MQTT", "Comunicação"]], [3.3, 7.5, 4.2])

        a.h2("Funcionamento do sensor e dos atuadores")
        a.p("O firmware lê o LDR a cada 20 ms. Para evitar oscilações quando a luz está próxima do limite, é usada "
            "histerese com dois limiares: a tampa é considerada aberta quando a leitura ultrapassa LIMIAR_ABRE e fechada "
            "quando fica abaixo de LIMIAR_FECHA. Na calibração do protótipo, com luz ambiente (tampa aberta) o conversor "
            "indicou cerca de 594 durante o dia e 275 no fim da tarde, e, com o sensor coberto (tampa fechada), entre 20 e "
            "35; por isso foram adotados LIMIAR_ABRE = 150 e LIMIAR_FECHA = 80, que funcionam também com pouca luz.")
        a.p("O lembrete é iniciado pelo comando ALARME_ON, enviado pela ponte nos horários agendados ou pelo cuidador via "
            "MQTT. Durante o alarme, o LED e o buzzer alternam entre ligado e desligado a cada 500 ms. Se a tampa é aberta, "
            "o alarme é encerrado e o evento DOSE,TOMADA é emitido; se passam 10 minutos sem abertura, o alarme é "
            "encerrado e o evento DOSE,ESQUECIDA é emitido. Cada atuador também pode ser ligado ou desligado "
            "individualmente por comando remoto (LED_ON, LED_OFF, BUZZER_ON e BUZZER_OFF). No protótipo de bancada, o "
            "fechamento da tampa é reproduzido cobrindo o LDR; na caixa, o sensor é passado por um furo na lateral e "
            "vedado com fita isolante, para que a caixa fechada permaneça escura.")

    a.h2("Comunicação: integração serial-USB com o broker MQTT")
    a.p("O Arduino comunica-se com o computador pela porta USB, vista como uma porta serial (COM) a 57600 bps. Foi "
        f"definido um protocolo de texto simples, com uma mensagem por linha e campos separados por vírgula (Tabela "
        f"{a.tab_num('protocolo')}). O programa ponte_mqtt.py, escrito em Python com as bibliotecas pySerial (PYSERIAL, "
        "2026) e Eclipse Paho (ECLIPSE FOUNDATION, 2026), lê as linhas da serial, converte-as em JSON e publica no "
        "broker; recebe os comandos do tópico assinado, converte-os em linhas seriais e os envia ao Arduino; e dispara os "
        f"lembretes nos horários configurados. A Figura {a.fig_num('arquitetura')} apresenta a arquitetura.")
    a.figura("arquitetura", "arquitetura.png", "Arquitetura da solução", 15)
    a.tabela("protocolo", "Protocolo serial entre Arduino e ponte", ["Sentido", "Linha", "Significado"], [
        ["Arduino → PC", "EVT,TAMPA,ABERTA|FECHADA,<adc>,<ms>", "Mudança de estado do sensor"],
        ["Arduino → PC", "EVT,DOSE,TOMADA|ESQUECIDA,<adc>,<ms>", "Resultado do lembrete"],
        ["Arduino → PC", "TEL,<adc>,<tampa>,<alarme>,<led>,<buzzer>", "Telemetria a cada 5 s"],
        ["Arduino → PC", "ACK,<id>,<comando>,OK|ERRO", "Confirmação após acionar o atuador"],
        ["PC → Arduino", "CMD,<id>,<comando>", "Comando ao atuador"]], [2.8, 7.4, 4.8])
    a.p("As funções de conversão ficam no módulo protocolo.py. A função linha_para_mensagem() transforma, por exemplo, "
        "a linha EVT,TAMPA,ABERTA,812,53120 na publicação, no subtópico sensor/tampa, de {\"estado\": \"aberta\", "
        "\"adc\": 812, ...}. A função comando_para_linha() faz o caminho inverso: valida o comando recebido do MQTT, em "
        "texto simples (ALARME_ON) ou JSON ({\"id\": \"a1b2\", \"comando\": \"LED_ON\"}), e gera a linha "
        "CMD,a1b2,LED_ON. Linhas ou comandos fora do protocolo são descartados.")
    a.p("O MQTT é um protocolo leve, padronizado pela OASIS, que opera sobre TCP/IP no modelo publicação/assinatura: os "
        "clientes publicam mensagens em tópicos hierárquicos em um servidor intermediário, o broker, que as entrega aos "
        "clientes inscritos (OASIS, 2014). O projeto usa QoS 1 (entrega ao menos uma vez), mensagens retidas para a "
        "última telemetria e o status, Last Will para publicar \"offline\" se a ponte cair, e keep-alive de 30 s com "
        "reconexão automática; o alarme local continua funcionando mesmo sem internet. Foi usado o broker público "
        "broker.hivemq.com, porta TCP 1883 (HIVEMQ, 2026), adequado para demonstração; a ponte aceita usuário, senha e "
        f"TLS (porta 8883) para uso com um broker privado. A Tabela {a.tab_num('topicos')} lista os tópicos.")
    a.tabela("topicos", "Tópicos MQTT (base: mackenzie/portacomprimidos/caixa01)", ["Tópico", "Sentido", "Conteúdo"], [
        ["…/sensor/tampa", "ponte → cuidador", "estado aberta/fechada e leitura do ADC"],
        ["…/evento", "ponte → cuidador", "lembrete_disparado, dose_tomada, dose_esquecida"],
        ["…/telemetria (retida)", "ponte → cuidador", "leitura do LDR e estados a cada 5 s"],
        ["…/ack", "ponte → cuidador", "confirmação de cada comando executado"],
        ["…/status (retida, LWT)", "ponte → cuidador", "online ou offline"],
        ["…/cmd", "cuidador → ponte", "ALARME_ON/OFF, LED_ON/OFF, BUZZER_ON/OFF, STATUS"]], [4.4, 3.6, 7.0])

    if n >= 3:
        a.h2("Software desenvolvido")
        a.p("O firmware porta_comprimidos.ino foi desenvolvido em C++ na Arduino IDE 2. Ele não usa funções bloqueantes "
            "(delay): a cada iteração do laço principal verifica se chegou comando pela serial, se é hora de ler o "
            f"sensor, de alternar o alarme ou de enviar telemetria, como mostra o fluxograma da Figura "
            f"{a.fig_num('fluxograma')}.")
        a.figura("fluxograma", "fluxograma.png", "Fluxograma de funcionamento do firmware", 11.5)
        a.p("O pseudocódigo a seguir resume a mesma lógica:")
        a.codigo("""
INÍCIO
  configurar D7 e D8 como saída; serial a 57600 bps; ler LDR
REPITA
  SE chegou "CMD,id,comando":
    executar o comando; enviar "ACK,id,comando,OK"
  A CADA 20 ms:
    adc ← ler A0
    SE tampa fechada E adc > LIMIAR_ABRE:
      tampa ← aberta; enviar EVT,TAMPA,ABERTA
      SE alarme ativo: parar alarme; enviar EVT,DOSE,TOMADA
    SENÃO SE tampa aberta E adc < LIMIAR_FECHA:
      tampa ← fechada; enviar EVT,TAMPA,FECHADA
  SE alarme ativo:
    SE passaram 10 min: parar; enviar EVT,DOSE,ESQUECIDA
    SENÃO: inverter LED e buzzer a cada 500 ms
  A CADA 5 s: enviar TEL,adc,tampa,alarme,led,buzzer
""")
        a.p("Os casos de uso principais são: o paciente é lembrado e abre a caixa (dose_tomada); o paciente não abre a "
            "caixa e o cuidador recebe dose_esquecida; o cuidador dispara ou cancela o lembrete pelo tópico cmd; e o "
            "cuidador consulta o estado atual pela telemetria retida e pelo status online/offline.")

    if n >= 4:
        a.h2("Método de medição dos tempos de resposta")
        a.p("O script medir.py é executado no mesmo computador da ponte, de modo que todas as marcações usam o mesmo "
            "relógio, mas toda a comunicação passa pelo broker na internet. Para os atuadores, o script publica o comando "
            "e registra o instante t0; o Arduino só envia o ACK depois de alterar o pino, e a ponte registra a chegada do "
            "ACK: o tempo cobre cliente → broker → ponte → serial → acionamento. Para o sensor, a ponte registra o instante "
            "em que a detecção chega pela serial, e o script registra quando a mensagem chega a ele pelo broker. Foram "
            "feitas quatro medições para o sensor e para cada atuador.")

    a.h2("Ferramentas")
    ferramentas = ("Arduino IDE 2 e arduino-cli (firmware); Python 3 com pySerial, paho-mqtt e matplotlib (ponte, "
                   "medições e gráficos); cliente MQTT (registros e testes); schemdraw e matplotlib (esquema, montagem, "
                   "arquitetura e fluxograma); Git e GitHub (versionamento e documentação); e Microsoft Word (artigo).")
    a.p("Foram utilizados: " + ferramentas)


def resultados_e_conclusoes(a: Artigo, med: dict, media: dict, m_atu: float | None) -> None:
    a.h1("Resultados")
    a.h2("Protótipo montado")
    a.p(f"A Figura {a.fig_num('prototipo')} mostra o protótipo. O Arduino Uno fica ligado por USB ao notebook que executa "
        "a ponte MQTT, e a protoboard reúne o divisor do LDR, o LED com seu resistor e o buzzer. O firmware ocupa 3.574 "
        "bytes (11%) da memória de programa. Nos testes, ao enviar ALARME_ON o LED e o buzzer passaram a piscar a cada "
        "500 ms; ao cobrir o LDR o sistema registrou a tampa fechada e, ao descobri-lo com o alarme ativo, registrou a "
        "abertura, gerou o evento DOSE,TOMADA e desligou o alarme automaticamente, como previsto no fluxograma.")
    a.figura("prototipo", "fotos/prototipo_montado.jpg", "Protótipo montado: Arduino Uno ligado ao notebook e protoboard "
             "com LDR, LED, resistores e buzzer", 12)

    a.h2("Comunicação com o broker MQTT")
    a.p(f"A Figura {a.fig_num('log_ponte')} reproduz trechos do registro da ponte: abertura da serial, conexão ao broker, "
        "assinatura do tópico de comandos, comandos repassados ao Arduino, confirmações publicadas em ack e mudanças do "
        "sensor publicadas em sensor/tampa (por exemplo, leitura 131 com a tampa fechada e 382 com a tampa aberta). A "
        f"Figura {a.fig_num('log_cliente')} mostra o que recebe um cliente do cuidador inscrito nos tópicos do "
        "dispositivo: status online, telemetria periódica, o comando ALARME_ON, seu ACK e a telemetria seguinte com "
        "alarme, LED e buzzer ligados, seguidos de ALARME_OFF e do retorno ao estado desligado.")
    a.figura("log_ponte", "log_ponte.png", "Registro da ponte serial-MQTT em funcionamento", 15)
    a.figura("log_cliente", "log_cliente_mqtt.png", "Mensagens recebidas pelo cliente MQTT do cuidador", 15)

    a.h2("Tempos de resposta")
    linhas = []
    for item in ("LDR (sensor)", "LED (atuador)", "Buzzer (atuador)"):
        vals = med.get(item, [])
        for i in range(4):
            linhas.append([str(i + 1), item, f"{num(vals[i])} ms" if len(vals) > i else ("[___] ms", {"f": True})])
        linhas.append([("Média", {"b": True}), (item, {"b": True}),
                       (f"{num(media[item])} ms", {"b": True}) if item in media else ("[___] ms", {"f": True})])
    a.p(f"A Tabela {a.tab_num('tempos')} apresenta as quatro medições do sensor e de cada atuador e as médias; a Figura "
        f"{a.fig_num('grafico')} mostra os mesmos dados em gráfico.")
    a.tabela("tempos", "Tempos de resposta medidos via broker MQTT", ["Núm. medida", "Sensor/atuador", "Tempo de resposta"],
             linhas, [3.0, 6.5, 5.5])
    a.figura("grafico", str((RAIZ / "resultados" / "tempos_resposta.png")), "Tempos de resposta do sensor e dos atuadores", 15)
    if media:
        ldr = med["LDR (sensor)"]
        a.p(f"As médias foram de {num(media['LED (atuador)'], 0)} ms para o LED, {num(media['Buzzer (atuador)'], 0)} ms "
            f"para o buzzer e {num(media['LDR (sensor)'], 0)} ms para o sensor. Os atuadores tiveram tempos semelhantes, "
            "pois percorrem o mesmo caminho e diferem apenas no pino acionado. O sensor teve a maior variação, de "
            f"{num(min(ldr), 0)} a {num(max(ldr), 0)} ms. Em todos os casos o tempo é dominado pelo trajeto pela internet "
            "até o broker público, compartilhado e sem garantia de desempenho; a parte local (serial e acionamento) leva "
            "poucos milissegundos. Tempos da ordem de meio segundo são plenamente adequados a uma aplicação cuja escala "
            "de tempo é de minutos.")

    a.h2("Problemas enfrentados e soluções")
    for prob, sol in (
        ("Tema inicial sem relação com saúde.", "A proposta de iluminação automática foi reformulada para o porta-comprimidos, alinhado à ODS 3."),
        ("Arduino Uno sem interface de rede.", "Foi criada a ponte serial-USB ⇄ MQTT em Python."),
        ("Placa não gravava (\"dispositivo não está funcionando\").", "Os drivers CH340 3.9 e 4.0 instalados pelo Windows eram incompatíveis com o chip da placa compatível; foi instalada a versão 3.5.2019.1 do Catálogo do Microsoft Update."),
        ("Limiar do LDR próximo da luz ambiente.", "Com limiar 600 e leitura ambiente de 594 havia detecções indevidas; após medir claro (594 de dia, 275 no fim da tarde) e escuro (20 a 35), os limiares passaram a 150 e 80."),
        ("Caractere perdido na serial a 115200 bps.", "A velocidade foi reduzida para 57600 bps, de menor erro de clock no ATmega328P; em 300 comandos seguidos, as 605 linhas recebidas foram válidas."),
        ("Medir latência entre relógios diferentes.", "Medição no mesmo computador e ACK enviado só após o acionamento do atuador."),
    ):
        a.item((prob, {"b": True}), " " + sol)

    a.h2("Vídeo-demonstração e repositório")
    a.p("Vídeo-demonstração do funcionamento com MQTT (YouTube, não listado): ",
        LINK_VIDEO if LINK_VIDEO else ("[COLE O LINK DO YOUTUBE]", {"f": True}), ".")
    a.p("Repositório com código-fonte, dados das medições e documentação de hardware, interfaces e protocolos: "
        f"{LINK_GITHUB}.")

    a.h1("Conclusões")
    a.p(("Os objetivos propostos foram alcançados? ", {"b": True}),
        "Sim. O protótipo detecta a abertura da caixa pelo LDR, emite o lembrete com LED e buzzer, informa ao cuidador "
        "se a dose foi tomada ou esquecida e aceita comandos remotos, com toda a comunicação passando por um broker MQTT "
        + (f"na internet, com tempos médios de {num(m_atu, 0)} ms para os atuadores e {num(media['LDR (sensor)'], 0)} ms "
           "para o sensor." if m_atu else "na internet."))
    a.p(("Quais os principais problemas e como foram resolvidos? ", {"b": True}),
        "A reformulação do tema para a saúde, a ausência de rede no Uno (ponte serial-MQTT), a incompatibilidade do "
        "driver CH340 (versão 3.5), a calibração do LDR (histerese com limiares medidos), a perda de caracteres na serial "
        "(57600 bps) e a medição confiável da latência (mesmo relógio e ACK após o acionamento).")
    a.p(("Quais as vantagens e desvantagens? ", {"b": True}),
        "Vantagens: baixo custo, montagem simples, protocolo aberto e padronizado, acompanhamento remoto com clientes "
        "gratuitos e alarme local independente da internet. Desvantagens: dependência de um computador ligado para a "
        "ponte; o LDR indica a abertura da caixa, mas não garante a ingestão do comprimido; o broker público não tem "
        "autenticação nem privacidade; e há um único compartimento.")
    a.p(("O que poderia ser feito para melhorar? ", {"b": True}),
        "Usar ESP32 ou NodeMCU para eliminar o computador; broker privado com usuário, senha e TLS; compartimentos por "
        "horário com um sensor cada; buzzer acionado por transistor e alimentação por bateria; aplicativo com histórico "
        "de adesão; e configuração remota dos horários pelo MQTT.")


if __name__ == "__main__":
    niveis = sys.argv[1:] or ["A1", "A2", "A3", "A4"]
    for nv in niveis:
        print(gerar(nv))
