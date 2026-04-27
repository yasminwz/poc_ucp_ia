import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uuid
import time
from agent import start_chat

# Obter o diretório atual do script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="UCP Reference Implementation (POC)")

# Servir arquivos estáticos (HTML/JS/CSS) e imagens
assets_path = os.path.join(BASE_DIR, "assets")
if not os.path.exists(assets_path):
    os.makedirs(assets_path)
app.mount("/assets", StaticFiles(directory=assets_path), name="assets")

# Cache do chat por sessão
chat_session = start_chat()

# --- UCP Constants ---
UCP_VERSION = "2026-04-16"

# --- Products Data ---
PRODUCTS = [
    {
        "id": "p1", 
        "name": "Cadeira Gamer Titan", 
        "price": 1200.00, 
        "points_value": 12000,
        "image_url": "/assets/products/cadeira_gamer.jpg",
        "description": "Ergonomia máxima para longas sessões de gameplay."
    },
    {
        "id": "p2", 
        "name": "Monitor UltraWide 34\"", 
        "price": 2500.00, 
        "points_value": 25000,
        "image_url": "/assets/products/monitor_ultrawide.jpg",
        "description": "Imersão total com tela curva e 144Hz."
    },
    {
        "id": "p3", 
        "name": "Console Portátil NeoPlay", 
        "price": 3800.00, 
        "points_value": 38000,
        "image_url": "/assets/products/console_portatil.jpg",
        "description": "O poder de um PC gamer na palma da sua mão."
    },
]

USER_WALLET = {
    "points": 50000,
    "cash": 5000.00   
}

# --- UCP Models ---

class UcpMetadata(BaseModel):
    version: str
    status: str = "success"
    payment_handlers: Optional[Dict] = None

class Amount(BaseModel):
    value: float
    currency: str = "BRL"

class Item(BaseModel):
    id: str
    title: str
    price: Amount
    image_url: Optional[str] = None

class Total(BaseModel):
    type: str # subtotal, total, discount, etc
    amount: Amount
    display_text: Optional[str] = None

class LineItem(BaseModel):
    id: Optional[str] = None
    item: Item
    quantity: int
    totals: Optional[List[Total]] = None

class PaymentInstrument(BaseModel):
    id: str
    handler_id: str
    type: str # "card", "loyalty_points"
    amount: float
    selected: bool = True

class Payment(BaseModel):
    instruments: List[PaymentInstrument]

class Checkout(BaseModel):
    ucp: UcpMetadata
    id: str
    line_items: List[LineItem]
    status: str
    currency: str = "BRL"
    totals: List[Total]
    payment: Optional[Payment] = None
    links: List[dict] = []

class Order(BaseModel):
    id: str
    checkout_id: str
    status: str
    items: List[LineItem]
    payment_summary: str
    created_at: float

# --- Request Models ---

class CreateCheckoutRequest(BaseModel):
    line_items: List[LineItem]

class UpdateCheckoutRequest(BaseModel):
    payment: Optional[Payment] = None

# --- In-memory Storage ---
checkout_sessions = {}
orders = {}

# --- Helper Functions ---

def build_ucp_metadata():
    return UcpMetadata(
        version=UCP_VERSION,
        payment_handlers={
            "com.loyalty.points": [{"id": "loyalty_points_handler", "version": "1.0.0"}],
            "com.standard.card": [{"id": "card_handler", "version": "1.0.0"}]
        }
    )

def get_total_value(totals: List[Total]) -> float:
    for t in totals:
        if t.type == "total":
            return t.amount.value
    return 0.0

# --- Endpoints ---

@app.get("/products")
def get_products():
    return PRODUCTS

@app.post("/checkout-sessions", response_model=Checkout, status_code=201)
def create_checkout(req: CreateCheckoutRequest):
    checkout_id = str(uuid.uuid4())
    total_amount = 0
    line_items_details = []
    
    for req_item in req.line_items:
        product = next((p for p in PRODUCTS if p["id"] == req_item.item.id), None)
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {req_item.item.id} not found")
        
        item_total = product["price"] * req_item.quantity
        total_amount += item_total
        
        line_items_details.append(LineItem(
            id=str(uuid.uuid4()),
            item=Item(
                id=product["id"],
                title=product["name"],
                price=Amount(value=product["price"]),
                image_url=product["image_url"]
            ),
            quantity=req_item.quantity,
            totals=[Total(type="subtotal", amount=Amount(value=item_total))]
        ))

    checkout = Checkout(
        ucp=build_ucp_metadata(),
        id=checkout_id,
        line_items=line_items_details,
        status="incomplete",
        totals=[
            Total(type="subtotal", amount=Amount(value=total_amount)),
            Total(type="total", amount=Amount(value=total_amount))
        ],
        links=[
            {"rel": "privacy_policy", "href": "https://example.com/privacy"},
            {"rel": "terms_of_service", "href": "https://example.com/terms"}
        ]
    )
    checkout_sessions[checkout_id] = checkout
    return checkout

@app.get("/checkout-sessions/{id}", response_model=Checkout)
def get_checkout(id: str):
    if id not in checkout_sessions:
        raise HTTPException(status_code=404, detail="Checkout not found")
    return checkout_sessions[id]

@app.put("/checkout-sessions/{id}", response_model=Checkout)
def update_checkout(id: str, req: UpdateCheckoutRequest):
    if id not in checkout_sessions:
        raise HTTPException(status_code=404, detail="Checkout not found")
    
    checkout = checkout_sessions[id]
    
    if req.payment:
        total_paid = 0
        for inst in req.payment.instruments:
            if inst.type == "loyalty_points":
                total_paid += inst.amount / 10
            else:
                total_paid += inst.amount
        
        current_total = get_total_value(checkout.totals)
        if total_paid < current_total:
             raise HTTPException(status_code=400, detail="Insufficient payment amount")
             
        checkout.payment = req.payment
        checkout.status = "ready_for_complete"

    return checkout

@app.post("/checkout-sessions/{id}/complete")
def complete_checkout(id: str):
    if id not in checkout_sessions:
        raise HTTPException(status_code=404, detail="Checkout not found")
    
    checkout = checkout_sessions[id]
    if checkout.status != "ready_for_complete":
        raise HTTPException(status_code=400, detail="Checkout not ready for completion")
    
    if not checkout.payment:
        raise HTTPException(status_code=400, detail="No payment instrument provided")

    for inst in checkout.payment.instruments:
        if inst.type == "loyalty_points" and USER_WALLET["points"] < inst.amount:
             raise HTTPException(status_code=400, detail="Not enough points")
        if inst.type == "card" and USER_WALLET["cash"] < inst.amount:
             raise HTTPException(status_code=400, detail="Not enough cash")

    # Deduct
    for inst in checkout.payment.instruments:
        if inst.type == "loyalty_points":
            USER_WALLET["points"] -= inst.amount
        else:
            USER_WALLET["cash"] -= inst.amount

    order_id = f"ORD-{int(time.time())}"
    summary = " + ".join([f"{i.amount} {i.type}" for i in checkout.payment.instruments])
    
    order = Order(
        id=order_id,
        checkout_id=id,
        status="processing",
        items=checkout.line_items,
        payment_summary=summary,
        created_at=time.time()
    )
    orders[order_id] = order
    checkout.status = "completed"
    
    return order

@app.get("/orders/{order_id}")
def get_order(order_id: str):
    if order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")
    
    order = orders[order_id]
    elapsed = time.time() - order.created_at
    if elapsed > 120: order.status = "delivered"
    elif elapsed > 60: order.status = "shipped"
        
    return order

@app.get("/wallet")
def get_wallet():
    return USER_WALLET

@app.get("/", response_class=HTMLResponse)
def get_index():
    index_path = os.path.join(BASE_DIR, "assets", "index_premium.html")
    with open(index_path, "r", encoding="utf-8") as f:
        return f.read()

class ChatImage(BaseModel):
    mime_type: str
    data: str # base64

class ChatRequest(BaseModel):
    message: str
    images: Optional[List[ChatImage]] = None

@app.post("/chat")
def chat(req: ChatRequest):
    try:
        content = [req.message]
        if req.images:
            for img in req.images:
                content.append({
                    "mime_type": img.mime_type,
                    "data": img.data
                })
        
        print(f"DEBUG: Enviando para Gemini: {req.message}")
        response = chat_session.send_message(content)
        print(f"DEBUG: Resposta do Gemini: {response.text[:50]}...")
        
        latest_checkout = None
        if checkout_sessions:
            latest_id = list(checkout_sessions.keys())[-1]
            latest_checkout = checkout_sessions[latest_id]

        return {
            "response": response.text,
            "latest_checkout": latest_checkout
        }
    except Exception as e:
        print(f"❌ ERRO NO CHAT: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
