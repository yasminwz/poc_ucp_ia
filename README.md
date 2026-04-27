# UCP AI Agent POC 🛍️🤖

Esta é uma implementação de referência do **Universal Checkout Protocol (UCP)** integrada com o **Google Gemini**. O objetivo é demonstrar uma jornada de compra fluida onde uma IA orquestra o checkout seguindo os padrões oficiais do protocolo.

## 🏗️ Estrutura do Projeto

- `server.py`: Servidor FastAPI que implementa a especificação REST do UCP.
- `agent.py`: Configuração do agente Gemini com ferramentas (Function Calling) para interagir com o UCP.
- `app.py`: Script principal que inicia o servidor e o chat.
- `assets/`: Imagens dos produtos (placeholders).

## 🛠️ Tecnologias Utilizadas

- **Python 3.10+**
- **FastAPI & Uvicorn**: Para o servidor de referência.
- **Google Generative AI SDK**: Para o agente inteligente.
- **Pydantic**: Para validação de Schemas baseados no UCP.

## 🚀 Como Executar

### 1. Pré-requisitos
Certifique-se de ter as bibliotecas instaladas:
```bash
pip install fastapi uvicorn requests google-generativeai
```

### 2. Configuração da API Key
O agente precisa de uma chave do Google AI Studio (Gemini).
```bash
# Windows (PowerShell)
$env:GOOGLE_API_KEY = "SUA_CHAVE_AQUI"

# Linux/macOS
export GOOGLE_API_KEY="SUA_CHAVE_AQUI"
```

### 3. Rodar o Projeto
Na raiz da pasta `poc_ia_ucp`, execute:
```bash
python app.py
```

## 🧪 Como Testar (Fluxo Sugerido)

Uma vez que o chat iniciar, tente o seguinte diálogo:

1.  **Exploração**: *"Olá! Quais produtos você tem disponíveis?"*
2.  **Seleção**: *"Gostei da Cadeira Gamer. Quero comprar uma."*
    *   *A IA chamará `create_checkout_session` e te mostrará o resumo UCP.*
3.  **Consulta de Saldo**: *"Quanto eu tenho de saldo na minha carteira?"*
    *   *Ela informará seus pontos e cash (padrão: 50.000 pontos e R$ 5.000,00).*
4.  **Pagamento Híbrido**: *"Quero pagar usando 5000 pontos e o restante em cartão."*
    *   *A IA calculará a conversão (10:1) e aplicará os instrumentos via `update_checkout_payment`.*
5.  **Finalização**: *"Pode finalizar a compra!"*
    *   *O pedido será gerado e você receberá um Order ID.*
6.  **Status**: *"Qual o status do meu pedido ORD-XXXXXXX?"*

## 📖 Conformidade com UCP
Este projeto segue rigorosamente os schemas definidos no repositório core do UCP:
- **Endpoints**: `/checkout-sessions`
- **Metadata**: Campo `ucp` obrigatório em todas as respostas.
- **Preços**: Array de `totals` com `subtotal` e `total`.
- **Pagamento**: Uso de `payment_handlers` e `payment_instruments`.

---
*Nota: Este é um ambiente de POC. O servidor roda em memória e os dados são resetados ao reiniciar.*
