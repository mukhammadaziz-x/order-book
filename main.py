from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from orderbook import OrderBook
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import time

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory order book
ob = OrderBook()
trade_history = []
price_history = []  # format: {'time': timestamp, 'price': float}

# Initial seed
def seed_market():
    # Simulate some initial orders so the frontend has data
    import random
    cur_time = time.time() - 3600*24 # 24 hours ago
    
    # Start with a base price of around 0.04 (4%)
    current_px = 0.04
    for i in range(100):
        # random walk
        current_px += random.uniform(-0.005, 0.005)
        current_px = max(0.01, min(0.99, current_px))
        price_history.append({'time': cur_time + i*900, 'price': round(current_px, 3)})
        
    last_px = price_history[-1]['price']
    
    # Place current orders around last price
    ob.place_bid(round(last_px - 0.005, 3), random.randint(500, 2000))
    ob.place_bid(round(last_px - 0.01, 3), random.randint(1000, 5000))
    ob.place_ask(round(last_px + 0.005, 3), random.randint(500, 2000))
    ob.place_ask(round(last_px + 0.01, 3), random.randint(1000, 5000))

seed_market()

class OrderRequest(BaseModel):
    action: str  # "buy_yes", "buy_no", "sell_yes", "sell_no"
    quantity: int

@app.get("/api/state")
def get_state():
    best_b = ob.best_bid()
    best_a = ob.best_ask()
    
    # Define current market prices based on best available order
    if best_a is None and best_b is None:
        yes_price = price_history[-1]['price'] if price_history else 0.5
        no_price = 1.0 - yes_price
    elif best_a is None:
        yes_price = best_b
        no_price = round(1.0 - best_b, 3)
    elif best_b is None:
        yes_price = best_a
        no_price = round(1.0 - best_a, 3)
    else:
        yes_price = best_a
        no_price = round(1.0 - best_b, 3)
    
    # Format bids and asks as objects, descending price for bids, ascending for asks
    fmt_bids = [{"price": p, "id": i, "qty": q} for neg_p, i, q in ob.bids for p in [-neg_p]]
    fmt_bids.sort(key=lambda x: (-x['price'], x['id']))
    
    fmt_asks = [{"price": p, "id": i, "qty": q} for p, i, q in ob.asks]
    fmt_asks.sort(key=lambda x: (x['price'], x['id']))

    return {
        "best_bid": best_b,
        "best_ask": best_a,
        "yes_price": yes_price,
        "no_price": no_price,
        "chance": yes_price,
        "spread": ob.spread(),
        "bids": fmt_bids[:10],
        "asks": fmt_asks[:10],
        "trades": trade_history[-20:], # Last 20 trades
        "price_history": price_history[-100:]
    }

@app.post("/api/order")
def place_order(order: OrderRequest):
    if order.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be > 0")

    # For a simple simulator:
    # market buy YES = bid at 1.0
    # market buy NO = ask at 0.0 (selling YES at 0.0)
    # market sell YES = ask at 0.0
    # market sell NO = bid at 1.0 (buying YES at 1.0)
    
    if order.action == "buy_yes":
        ob.place_bid(1.0, order.quantity) 
    elif order.action == "buy_no":
        ob.place_ask(0.0, order.quantity)
    elif order.action == "sell_yes":
        ob.place_ask(0.0, order.quantity)
    elif order.action == "sell_no":
        ob.place_bid(1.0, order.quantity)
    else:
        raise HTTPException(status_code=400, detail="Invalid action")

    trades = ob.match_orders()
    for t in trades:
        trade_history.append(t)
        price_history.append({'time': time.time(), 'price': t['price']})
        
    return {"message": "Order executed", "trades": trades}

app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
