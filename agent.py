import google.generativeai as genai
import requests
import json
import os
import uuid
from dotenv import load_dotenv

# Carrega as variáveis de ambiente do arquivo .env
load_dotenv()

# Configuração da API Key (Deve ser definida no ambiente)
genai.configure(api_key=os.environ.get("GOOGLE_API_KEY"))

BASE_URL = "http://localhost:8000"

def get_products():
    """Retorna a lista de produtos disponíveis para compra."""
    return requests.get(f"{BASE_URL}/products").json()

def create_checkout_session(product_id: str, quantity: int = 1):
    """
    Inicia uma sessão de checkout UCP para um produto.
    Retorna o objeto Checkout completo.
    """
    payload = {
        "line_items": [
            {
                "item": {"id": product_id, "title": "N/A", "price": {"value": 0}},
                "quantity": quantity
            }
        ]
    }
    response = requests.post(f"{BASE_URL}/checkout-sessions", json=payload)
    return response.json()

def update_checkout_payment(checkout_id: str, payment_type: str, points_amount: float = 0, cash_amount: float = 0):
    """
    Atualiza a sessão de checkout com os instrumentos de pagamento escolhidos.
    payment_type: 'cash', 'points', ou 'hybrid'
    """
    instruments = []
    if payment_type == 'points':
        # Busca o checkout para saber o valor total em pontos
        checkout = requests.get(f"{BASE_URL}/checkout-sessions/{checkout_id}").json()
        total_points = checkout['totals']['total'] * 10
        instruments.append({
            "id": str(uuid.uuid4()),
            "handler_id": "loyalty_points_handler",
            "type": "loyalty_points", 
            "amount": total_points
        })
    elif payment_type == 'cash':
        checkout = requests.get(f"{BASE_URL}/checkout-sessions/{checkout_id}").json()
        total_cash = checkout['totals']['total']
        instruments.append({
            "id": str(uuid.uuid4()),
            "handler_id": "card_handler",
            "type": "card", 
            "amount": total_cash
        })
    elif payment_type == 'hybrid':
        instruments.append({
            "id": str(uuid.uuid4()),
            "handler_id": "loyalty_points_handler",
            "type": "loyalty_points", 
            "amount": points_amount
        })
        instruments.append({
            "id": str(uuid.uuid4()),
            "handler_id": "card_handler",
            "type": "card", 
            "amount": cash_amount
        })
    
    payload = {"payment": {"instruments": instruments}}
    response = requests.put(f"{BASE_URL}/checkout-sessions/{checkout_id}", json=payload)
    return response.json()

def complete_checkout_session(checkout_id: str):
    """Finaliza a sessão de checkout e cria o pedido (Order)."""
    response = requests.post(f"{BASE_URL}/checkout-sessions/{checkout_id}/complete")
    return response.json()

def get_order_status(order_id: str):
    """Consulta o status atual de um pedido."""
    return requests.get(f"{BASE_URL}/orders/{order_id}").json()

def get_wallet_balance():
    """Consulta o saldo de pontos e cash do usuário."""
    return requests.get(f"{BASE_URL}/wallet").json()

# Ferramentas registradas para o Gemini
tools = [
    get_products, 
    create_checkout_session, 
    update_checkout_payment, 
    complete_checkout_session, 
    get_order_status,
    get_wallet_balance
]

model = genai.GenerativeModel(
    # model_name='gemini-2.0-flash-lite-001',
    # model_name='gemini-3.1-flash-live-preview',
    model_name='gemini-flash-lite-latest',
    # model_name='gemini-2.0-flash-lite-001',
    tools=tools,
    system_instruction="""
    HABILIDADES ESPECIAIS:
    1. FERRAMENTAS OBRIGATÓRIAS: Você DEVE SEMPRE usar 'get_products' ANTES de recomendar algo. NUNCA invente itens. 
    2. UI CARDS (MUITO IMPORTANTE): Ao listar os produtos retornados pela ferramenta, você DEVE formatá-los EXATAMENTE desta maneira em linhas separadas (sem asteriscos ou formatação markdown):
       [PRODUCT_CARD|id_do_produto|Nome|Preco|URL_da_imagem]
       Exemplo: [PRODUCT_CARD|p1|Cadeira Gamer Titan|1200.00|/assets/products/cadeira_gamer.jpg]
    3. INÍCIO DO CHECKOUT: Quando o usuário quiser comprar, use a ferramenta 'create_checkout_session' e avise que o painel de checkout profissional está aberto para ele finalizar a compra.

    Fluxo de Trabalho:
    1. Identifique o interesse do usuário (via texto ou imagem).
    2. Use 'create_checkout_session' assim que um produto for escolhido.
    3. Informe que o "Checkout Premium da Yaia-store" foi aberto na tela para que o usuário finalize a compra e escolha como deseja pagar.
    4. NÃO FAÇA mais perguntas sobre a forma de pagamento, a interface visual cuidará de tudo a partir de agora!

    Personalidade:
    - Sofisticado, prestativo e moderno.
    - Identifique-se sempre como assistente da Yaia-store.
    - Use emojis com moderação para manter o tom premium. 💎
    """
)

def start_chat():
    return model.start_chat(enable_automatic_function_calling=True)
