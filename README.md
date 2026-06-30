# Agente de IA — Case de Estudos em Python

Agente de chatbot educacional construído com **Python** e a **API da Anthropic (Claude)**.
Ideal para entender como funcionam agentes de IA de produção na prática.

---

## O que este projeto demonstra

| Conceito | Onde está no código |
|---|---|
| Gerenciamento de histórico (memória) | `AgenteIA.historico` + `AgenteIA.chat()` |
| System prompt (personalidade do agente) | Constante `SYSTEM_PROMPT` |
| Definição de ferramentas (tools) | Lista `FERRAMENTAS` (JSON Schema) |
| Loop agente: raciocínio → ação → observação | `AgenteIA._processar_ferramentas()` |
| Roteamento e execução de ferramentas | `executar_ferramenta()` |
| Tratamento de erros | `try/except` em todas as funções |
| Interface CLI interativa | Função `main()` |

---

## Estrutura dos arquivos

```
agente_ia/
├── agente.py   → Agente completo com CLI interativa
├── demo.py     → Testes automatizados (sem input manual)
└── README.md   → Este arquivo
```

---

## Pré-requisitos

- Python 3.9 ou superior
- Conta na Anthropic com API key: https://console.anthropic.com

---

## Instalação

```bash
pip install anthropic
```

---

## Configuração

Configure sua API key como variável de ambiente:

```bash
# Linux / macOS
export ANTHROPIC_API_KEY="sua-chave-aqui"

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="sua-chave-aqui"
```

---

## Como usar

### Chat interativo

```bash
python agente.py
```

Comandos disponíveis durante o chat:

| Comando | O que faz |
|---|---|
| `/limpar` | Esquece a conversa atual (nova sessão) |
| `/historico` | Exibe todas as mensagens da conversa |
| `/stats` | Mostra tokens usados e turnos de conversa |
| `/sair` | Encerra o programa |

### Demo automatizado (sem API)

```bash
python demo.py
```

Testa as ferramentas locais sem precisar da API key. Se a key estiver configurada, também testa o agente completo.

---

## Ferramentas disponíveis

O agente pode usar estas ferramentas automaticamente quando necessário:

**Calculadora**
```
Você: Quanto é a raiz quadrada de 256 vezes pi?
Agente: [usa calculadora] O resultado é aproximadamente 50,27.
```

**Data e Hora**
```
Você: Que horas são agora?
Agente: [usa data_hora] São 14h32min do dia 22/06/2026.
```

**Conversor de Unidades**
```
Você: Quantas milhas tem uma maratona (42 km)?
Agente: [usa conversor] 42 km equivalem a 26,10 milhas.
```

---

## Como o loop do agente funciona

```
Usuário digita mensagem
        ↓
Histórico + System Prompt → API Claude
        ↓
Modelo responde com texto?  → Exibe ao usuário  → Fim
        ↓
Modelo quer usar ferramenta?
        ↓
Código Python executa a ferramenta localmente
        ↓
Resultado enviado de volta ao modelo
        ↓
Modelo gera resposta final → Exibe ao usuário
```

---

## Expandindo o agente

Para adicionar uma nova ferramenta:

1. Adicione a definição em `FERRAMENTAS` (JSON Schema)
2. Implemente a função `executar_nova_ferramenta()`
3. Adicione o `elif` em `executar_ferramenta()`

Exemplo de ferramenta de busca na web, clima, banco de dados, etc.

---

## Modelo usado

`claude-sonnet-4-6` — balanceia velocidade e capacidade para casos de uso educacionais.
Troque para `claude-opus-4-6` para tarefas mais complexas.

---

## Licença

Livre para uso educacional.
