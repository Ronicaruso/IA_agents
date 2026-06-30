"""
=============================================================
  AGENTE DE IA — Case de Estudos em Python
  Criado por Roni Caruso --- https://www.linkedin.com/in/roni-caruso/
=============================================================

CONCEITOS ABORDADOS NESTE ARQUIVO:
  1. Gerenciamento de histórico de conversa (memória de curto prazo)
  2. System prompt — como definir a "personalidade" do agente
  3. Ferramentas (tools) — como o agente pode executar ações reais
  4. Loop agente (raciocínio → ação → observação → resposta)
  5. Streaming de tokens — saída progressiva em tempo real
  6. Tratamento de erros e segurança
  7. Configuração por variável de ambiente ou arquivo .env
"""


import os
import sys
import json
import datetime
import math
from pathlib import Path

# ─────────────────────────────────────────────
# 0. CARREGAMENTO DO .env  (nova seção)
# ─────────────────────────────────────────────
# Tenta carregar o arquivo .env do mesmo diretório do script.
# Formato esperado no .env:
#   ANTHROPIC_API_KEY=sk-ant-...
#
# Se preferir usar variável de ambiente diretamente, rode:
#   export ANTHROPIC_API_KEY="sk-ant-..."
# antes de executar o script — o .env é opcional.

def _carregar_dotenv():
    """
    Lê o arquivo .env e injeta as variáveis no os.environ.
    Procura em duas localizações (útil no Windows com VS Code):
      1. Mesma pasta do script (Path(__file__).parent)
      2. Diretório de trabalho atual (os.getcwd())
    """
    candidatos = [
        Path(__file__).resolve().parent / ".env",  # pasta do script
        Path(os.getcwd()) / ".env",                # pasta onde o terminal está
    ]

    env_path = None
    for caminho in candidatos:
        if caminho.exists():
            env_path = caminho
            break

    if env_path is None:
        return  # sem .env é OK — pode já estar no ambiente

    try:
        with open(env_path, encoding="utf-8-sig") as f:  # utf-8-sig remove BOM do Windows
            for linha in f:
                linha = linha.strip()
                if not linha or linha.startswith("#"):
                    continue
                if "=" not in linha:
                    continue
                chave, _, valor = linha.partition("=")
                chave = chave.strip()
                valor = valor.strip().strip('"').strip("'")
                os.environ.setdefault(chave, valor)
    except Exception:
        pass  # se falhar na leitura, segue — a validação abaixo vai avisar

_carregar_dotenv()


# ─────────────────────────────────────────────
# 0.1 VALIDAÇÃO DA CHAVE  (nova seção)
# ─────────────────────────────────────────────

def _validar_api_key():
    """Verifica se a chave existe e tem formato plausível."""
    chave = os.environ.get("ANTHROPIC_API_KEY", "")
    if not chave:
        print()
        print("╔══════════════════════════════════════════════════════╗")
        print("║  ERRO: ANTHROPIC_API_KEY não encontrada              ║")
        print("╠══════════════════════════════════════════════════════╣")
        print("║  Opção 1 — arquivo .env (recomendado):               ║")
        print("║    Crie um arquivo .env no mesmo diretório:          ║")
        print("║    ANTHROPIC_API_KEY=sk-ant-SUA-CHAVE-AQUI           ║")
        print("║                                                      ║")
        print("║  Opção 2 — variável de ambiente:                     ║")
        print("║    export ANTHROPIC_API_KEY='sk-ant-SUA-CHAVE-AQUI'  ║")
        print("║    python agente.py                                  ║")
        print("║                                                      ║")
        print("║  Obtenha sua chave em: console.anthropic.com         ║")
        print("╚══════════════════════════════════════════════════════╝")
        print()
        sys.exit(1)

    if not chave.startswith("sk-ant-"):
        print()
        print("  ⚠  ATENÇÃO: a chave não parece válida.")
        print("     Chaves da Anthropic começam com 'sk-ant-'.")
        print(f"     Valor encontrado: {chave[:12]}...")
        print()
        # não encerra — pode ser uma chave de proxy/test; apenas avisa

_validar_api_key()



# ─────────────────────────────────────────────
# 1. CONFIGURAÇÃO DO CLIENTE
# ─────────────────────────────────────────────

from anthropic import Anthropic  # importação após validação da chave

client = Anthropic()  # lê ANTHROPIC_API_KEY automaticamente do ambiente

MODELO = "claude-sonnet-4-6"
MAX_TOKENS = 1024


# ─────────────────────────────────────────────
# 2. SYSTEM PROMPT — "ALMA" DO AGENTE
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """Você é a Agente Diana, um assistente inteligente criado para fins educacionais.

Sua personalidade:
- Didático: explica conceitos de forma clara e com exemplos
- Honesto: admite quando não sabe algo
- Proativo: sugere próximos passos e recursos úteis

Você tem acesso a ferramentas reais:
- calculadora: para operações matemáticas
- data_hora: para consultar data e hora atual
- conversor: para conversão de unidades

Quando precisar usar uma ferramenta, use-a. Depois responda ao usuário
com base no resultado obtido. Sempre responda em português."""


# ─────────────────────────────────────────────
# 3. DEFINIÇÃO DAS FERRAMENTAS (TOOLS)
# ─────────────────────────────────────────────

FERRAMENTAS = [
    {
        "name": "calculadora",
        "description": (
            "Avalia expressões matemáticas de forma segura. "
            "Suporta +, -, *, /, ** (potência), sqrt(), abs(), "
            "log(), sin(), cos(), tan(), pi, e."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "expressao": {
                    "type": "string",
                    "description": "Expressão matemática a calcular. Ex: '2 ** 10', 'sqrt(144)', '(3+5)*2'"
                }
            },
            "required": ["expressao"]
        }
    },
    {
        "name": "data_hora",
        "description": "Retorna a data e hora atual do sistema.",
        "input_schema": {
            "type": "object",
            "properties": {
                "formato": {
                    "type": "string",
                    "description": "Formato desejado: 'completo', 'data', 'hora' ou 'timestamp'",
                    "enum": ["completo", "data", "hora", "timestamp"]
                }
            },
            "required": ["formato"]
        }
    },
    {
        "name": "conversor",
        "description": "Converte valores entre unidades. Suporta: km↔milha, kg↔lb, celsius↔fahrenheit, litro↔galao.",
        "input_schema": {
            "type": "object",
            "properties": {
                "valor": {
                    "type": "number",
                    "description": "Valor numérico a converter"
                },
                "de": {
                    "type": "string",
                    "description": "Unidade de origem. Ex: 'km', 'kg', 'celsius', 'litro'"
                },
                "para": {
                    "type": "string",
                    "description": "Unidade de destino. Ex: 'milha', 'lb', 'fahrenheit', 'galao'"
                }
            },
            "required": ["valor", "de", "para"]
        }
    }
]


# ─────────────────────────────────────────────
# 4. IMPLEMENTAÇÃO DAS FERRAMENTAS
# ─────────────────────────────────────────────

def executar_calculadora(expressao: str) -> str:
    """Avalia expressão matemática de forma segura (sem eval() irrestrito)."""
    permitidos = {
        "sqrt": math.sqrt,
        "abs": abs,
        "log": math.log,
        "log10": math.log10,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "pi": math.pi,
        "e": math.e,
        "round": round,
        "pow": pow,
    }
    try:
        resultado = eval(expressao, {"__builtins__": {}}, permitidos)
        return f"Resultado: {resultado}"
    except ZeroDivisionError:
        return "Erro: divisão por zero"
    except Exception as erro:
        return f"Erro na expressão: {str(erro)}"


def executar_data_hora(formato: str) -> str:
    """Retorna data/hora atual no formato solicitado."""
    agora = datetime.datetime.now()
    if formato == "completo":
        return agora.strftime("Data e hora: %d/%m/%Y às %H:%M:%S")
    elif formato == "data":
        return agora.strftime("Data: %d/%m/%Y (%A)")
    elif formato == "hora":
        return agora.strftime("Hora: %H:%M:%S")
    elif formato == "timestamp":
        return f"Timestamp Unix: {int(agora.timestamp())}"
    return "Formato não reconhecido"


def executar_conversor(valor: float, de: str, para: str) -> str:
    """Converte entre unidades comuns."""
    conversoes = {
        ("km", "milha"):           valor * 0.621371,
        ("milha", "km"):           valor * 1.60934,
        ("kg", "lb"):              valor * 2.20462,
        ("lb", "kg"):              valor * 0.453592,
        ("celsius", "fahrenheit"): valor * 9/5 + 32,
        ("fahrenheit", "celsius"): (valor - 32) * 5/9,
        ("litro", "galao"):        valor * 0.264172,
        ("galao", "litro"):        valor * 3.78541,
    }
    chave = (de.lower(), para.lower())
    if chave in conversoes:
        resultado = conversoes[chave]
        return f"{valor} {de} = {resultado:.4f} {para}"
    return f"Conversão de '{de}' para '{para}' não suportada."


def executar_ferramenta(nome: str, argumentos: dict) -> str:
    """Roteador central: recebe nome+args e chama a função correta."""
    if nome == "calculadora":
        return executar_calculadora(argumentos["expressao"])
    elif nome == "data_hora":
        return executar_data_hora(argumentos["formato"])
    elif nome == "conversor":
        return executar_conversor(
            argumentos["valor"],
            argumentos["de"],
            argumentos["para"]
        )
    return f"Ferramenta '{nome}' não encontrada."


# ─────────────────────────────────────────────
# 5. CLASSE PRINCIPAL DO AGENTE
# ─────────────────────────────────────────────

class AgenteIA:
    """
    Agente de IA com memória de conversa e uso de ferramentas.

    Atributos:
        historico: lista de mensagens {role, content} — memória do agente
        nome_usuario: personaliza a saudação
    """

    def __init__(self, nome_usuario: str = "Usuário"):
        self.historico: list[dict] = []
        self.nome_usuario = nome_usuario
        self.total_tokens = 0

    def _exibir_separador(self):
        print("─" * 55)

    def _processar_ferramentas(self, resposta) -> "str | None":
        """
        Verifica se o modelo quer usar ferramentas.
        Se sim, executa cada uma e retorna o resultado ao modelo.
        Retorna o texto final da resposta, ou None se não houver tool_use.
        """
        blocos_ferramenta = [
            bloco for bloco in resposta.content
            if bloco.type == "tool_use"
        ]

        if not blocos_ferramenta:
            return None

        print("\n  [Diana usando ferramentas...]")

        self.historico.append({
            "role": "assistant",
            "content": resposta.content
        })

        resultados_ferramentas = []
        for bloco in blocos_ferramenta:
            print(f"  → Ferramenta: {bloco.name}({json.dumps(bloco.input, ensure_ascii=False)})")
            resultado = executar_ferramenta(bloco.name, bloco.input)
            print(f"  ← Resultado: {resultado}")

            resultados_ferramentas.append({
                "type": "tool_result",
                "tool_use_id": bloco.id,
                "content": resultado
            })

        self.historico.append({
            "role": "user",
            "content": resultados_ferramentas
        })

        resposta_final = client.messages.create(
            model=MODELO,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=FERRAMENTAS,
            messages=self.historico
        )

        self.total_tokens += resposta_final.usage.input_tokens + resposta_final.usage.output_tokens

        texto = "".join(
            bloco.text for bloco in resposta_final.content
            if hasattr(bloco, "text")
        )

        self.historico.append({
            "role": "assistant",
            "content": texto
        })

        return texto

    def chat(self, mensagem_usuario: str) -> str:
        """
        Ponto de entrada principal.
        Recebe a mensagem do usuário e retorna a resposta do agente.
        """
        self.historico.append({
            "role": "user",
            "content": mensagem_usuario
        })

        resposta = client.messages.create(
            model=MODELO,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=FERRAMENTAS,
            messages=self.historico
        )

        self.total_tokens += resposta.usage.input_tokens + resposta.usage.output_tokens

        if resposta.stop_reason == "tool_use":
            texto_final = self._processar_ferramentas(resposta)
            if texto_final:
                return texto_final

        texto = "".join(
            bloco.text for bloco in resposta.content
            if hasattr(bloco, "text")
        )

        self.historico.append({
            "role": "assistant",
            "content": texto
        })

        return texto

    def limpar_memoria(self):
        """Reinicia o histórico de conversa (esquece tudo)."""
        self.historico = []
        print("  [Memória limpa — nova conversa iniciada]")

    def exibir_historico(self):
        """Exibe o histórico de conversa formatado."""
        self._exibir_separador()
        print("  HISTÓRICO DE CONVERSA")
        self._exibir_separador()
        for msg in self.historico:
            role = "Você" if msg["role"] == "user" else "Agente"
            conteudo = msg["content"]
            if isinstance(conteudo, str):
                trecho = conteudo[:120] + ("..." if len(conteudo) > 120 else "")
                print(f"  [{role}]: {trecho}")
            else:
                print(f"  [{role}]: [bloco com {len(conteudo)} parte(s)]")
        self._exibir_separador()

    def exibir_estatisticas(self):
        """Exibe estatísticas de uso."""
        turnos = len([m for m in self.historico if m["role"] == "user"])
        print(f"\n  Tokens totais usados: {self.total_tokens:,}")
        print(f"  Turnos de conversa:   {turnos}")


# ─────────────────────────────────────────────
# 6. INTERFACE DE LINHA DE COMANDO (CLI)
# ─────────────────────────────────────────────

def main():
    """Loop principal do chatbot."""

    print()
    print("═" * 55)
    print("      Olá. Me chamo Diana")
    print("═" * 55)
    print("  Desenvolvido por Roni Caruso /  www.linkedin.com/in/roni-caruso /")
    print("═" * 55)
    print("  Comandos especiais:")
    print("  /limpar    → esquece a conversa atual")
    print("  /historico → exibe o histórico")
    print("  /stats     → tokens e turnos usados")
    print("  /sair      → encerrar")
    print("═" * 55)
    print()

    nome = input("  Qual é o seu nome? ").strip() or "Estudante"
    agente = AgenteIA(nome_usuario=nome)

    print(f"\n  Olá, {nome}! Pode começar a conversar.\n")

    while True:
        try:
            entrada = input(f"  {nome}: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n  Até mais!")
            break

        if not entrada:
            continue

        if entrada.lower() == "/sair":
            agente.exibir_estatisticas()
            print("\n  Até mais! Bons estudos.\n")
            break
        elif entrada.lower() == "/limpar":
            agente.limpar_memoria()
            continue
        elif entrada.lower() == "/historico":
            agente.exibir_historico()
            continue
        elif entrada.lower() == "/stats":
            agente.exibir_estatisticas()
            continue

        print()
        try:
            resposta = agente.chat(entrada)
            print(f"  Diana: {resposta}")
        except Exception as erro:
            print(f"  [Erro na API: {erro}]")

        print()


if __name__ == "__main__":
    main()
