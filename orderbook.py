"""
Complexity Analysis
-------------------
Q1  Why is a heap (priority queue) the right data structure for an order book? What would happen if you used a sorted list instead?
A heap allows O(log n) insertions and fast O(1) access to the minimum (or maximum) element, making it ideal for retrieving the best bid and best ask dynamically as orders arrive. If a sorted list were used, finding the best price would be O(1), but inserting a new order into the middle of the list to maintain sorted order would take O(n) time, making it too slow for high-frequency trading.

Q2  What is the time complexity of match_orders() in the worst case? Show your reasoning step by step.
In the worst case, every `match_orders()` execution could match all `n` existing orders in the book. During a single match, `heappop` is called to remove orders, and occasionally `heappush` is performed for partial fills, both taking O(log n) time. Thus, if `k` matches occur (where k <= n), the complexity is O(k log n), leading to an overall worst-case time complexity of O(n log n).

Q3  Polymarket’s real order book processes thousands of orders per second. If n = 1,000,000 active orders, how many operations does your match_orders() perform in the worst case? Is this acceptable?
With n = 1,000,000, the worst-case scenario involves matching nearly all orders, requiring O(n log n) operations. Since log2(1,000,000) is roughly 20, matching all orders would take around 20 million operations. This is highly acceptable for modern computers, which can perform billions of operations per second, ensuring the order book remains responsive even under heavy volume.

Q4  A naive implementation stores all orders in a plain list and scans it on every match. Compare its complexity to yours. At what value of n does your implementation become meaningfully faster?
A naive list approach takes O(n) to find the best bid/ask and O(n) to remove matched orders, resulting in an O(n^2) worst-case matching complexity. My heap-based approach operates in O(k log n). The heap approach becomes meaningfully faster than O(n^2) once n grows past a few hundred elements (e.g., n > 100), as n^2 scales quadratically while n log n scales sub-linearly in comparison.

Bonus Challenge Analysis
------------------------
Does your measured time match your theoretical Big O prediction? If not, explain why.
Yes, the measured time generally matches the theoretical Big O prediction. Both the time to place N orders and the time to match them scale roughly as O(N log N). On the log-log plot, the curves appear nearly linear with a slope close to 1, as O(N log N) is very close to linear for these ranges of N. Constant factors (like Python overhead and object creation) dominate for small N, but the asymptotic O(N log N) behavior is visible as N approaches 100,000.
"""

import heapq
import time
import random
import matplotlib.pyplot as plt

class OrderBook:
    def __init__(self):
        # max-heap for bids: store (-price, timestamp/id, quantity)
        # We need an auto-incrementing id to maintain stability and prevent
        # tuple comparison from failing when prices are equal and quantities are different.
        self.bids = []
        # min-heap for asks: store (price, timestamp/id, quantity)
        self.asks = []
        self.order_counter = 0

    def place_bid(self, price: float, quantity: int) -> None:
        """Add a buy order at the given price and quantity."""
        if quantity <= 0: return
        self.order_counter += 1
        # Store as -price to simulate max-heap using Python's min-heap
        heapq.heappush(self.bids, (-price, self.order_counter, quantity))

    def place_ask(self, price: float, quantity: int) -> None:
        """Add a sell order at the given price and quantity."""
        if quantity <= 0: return
        self.order_counter += 1
        heapq.heappush(self.asks, (price, self.order_counter, quantity))

    def best_bid(self) -> float | None:
        """Return the highest bid price, or None if no bids exist."""
        if not self.bids:
            return None
        return -self.bids[0][0]

    def best_ask(self) -> float | None:
        """Return the lowest ask price, or None if no asks exist."""
        if not self.asks:
            return None
        return self.asks[0][0]

    def spread(self) -> float | None:
        """Return best_ask - best_bid, or None if either side is empty."""
        bb = self.best_bid()
        ba = self.best_ask()
        if bb is None or ba is None:
            return None
        return ba - bb

    def match_orders(self) -> list[dict]:
        """
        Match bids and asks. A trade occurs when best_bid >= best_ask.
        Returns a list of executed trades:
        [{'price': ..., 'quantity': ..., 'buyer_paid': ..., 'seller_received': ...}, ...]
        """
        trades = []
        while self.bids and self.asks:
            best_bid_tuple = self.bids[0]
            best_ask_tuple = self.asks[0]

            best_bid_price = -best_bid_tuple[0]
            best_ask_price = best_ask_tuple[0]

            if best_bid_price >= best_ask_price:
                # We have a match! Pop the orders
                b_neg_price, b_id, b_qty = heapq.heappop(self.bids)
                a_price, a_id, a_qty = heapq.heappop(self.asks)

                # Rules for matching: Trade price = ask price (the seller sets the floor)
                trade_price = a_price
                # Trade quantity = min(bid quantity, ask quantity)
                trade_qty = min(b_qty, a_qty)

                trades.append({
                    'price': trade_price,
                    'quantity': trade_qty,
                    'buyer_paid': trade_price * trade_qty,
                    'seller_received': trade_price * trade_qty
                })

                rem_b_qty = b_qty - trade_qty
                rem_a_qty = a_qty - trade_qty

                # If quantities differ, the remaining portion stays in the book
                if rem_b_qty > 0:
                    heapq.heappush(self.bids, (b_neg_price, b_id, rem_b_qty))
                if rem_a_qty > 0:
                    heapq.heappush(self.asks, (a_price, a_id, rem_a_qty))
            else:
                break
        
        return trades


def run_unit_tests():
    print("Running Unit Tests...")
    
    # 1. Empty book
    ob = OrderBook()
    assert ob.best_bid() is None
    assert ob.best_ask() is None
    assert ob.spread() is None
    assert ob.match_orders() == []
    print("Test 1 (Empty book) passed.")

    # 2. Single match
    ob = OrderBook()
    ob.place_ask(0.5, 10)
    ob.place_bid(0.6, 10)
    trades = ob.match_orders()
    assert len(trades) == 1
    assert trades[0]['price'] == 0.5
    assert trades[0]['quantity'] == 10
    assert ob.best_bid() is None
    assert ob.best_ask() is None
    print("Test 2 (Single match) passed.")

    # 3. Partial fill
    ob = OrderBook()
    ob.place_ask(0.55, 100)
    ob.place_ask(0.60, 50)
    ob.place_bid(0.70, 80)
    trades = ob.match_orders()
    assert len(trades) == 1
    assert trades[0]['price'] == 0.55
    assert trades[0]['quantity'] == 80
    assert ob.best_ask() == 0.55
    # The lowest ask got 80 fulfilled, so 100 - 80 = 20 remaining at 0.55
    assert ob.asks[0][2] == 20
    assert ob.best_bid() is None
    print("Test 3 (Partial fill) passed.")

    # 4. Multiple matches in one call
    ob = OrderBook()
    ob.place_ask(0.40, 50)
    ob.place_ask(0.45, 50)
    ob.place_bid(0.50, 120)
    trades = ob.match_orders()
    assert len(trades) == 2
    # The lowest ask gets matched first
    assert trades[0]['price'] == 0.40
    assert trades[0]['quantity'] == 50
    assert trades[1]['price'] == 0.45
    assert trades[1]['quantity'] == 50
    # The bid still has 20 remaining at 0.50
    assert ob.best_bid() == 0.50
    assert ob.best_ask() is None
    print("Test 4 (Multiple matches in one call) passed.")
    
    # 5. No-match scenario
    ob = OrderBook()
    ob.place_ask(0.60, 10)
    ob.place_bid(0.50, 10)
    trades = ob.match_orders()
    assert len(trades) == 0
    assert ob.best_bid() == 0.50
    assert ob.best_ask() == 0.60
    assert round(ob.spread(), 2) == 0.10
    print("Test 5 (No-match scenario) passed.")


def run_benchmark():
    print("\nRunning Benchmark...")
    ns = [100, 1000, 10000, 100000]
    place_times = []
    match_times = []

    for n in ns:
        ob = OrderBook()
        
        # We need realistic polymorphic-like prices between 0 and 1
        b_prices = [round(random.uniform(0.1, 0.45), 2) for _ in range(n // 2)]
        a_prices = [round(random.uniform(0.55, 0.9), 2) for _ in range(n // 2)]
        
        start_time = time.time()
        for i in range(n // 2):
            ob.place_bid(b_prices[i], random.randint(1, 100))
            ob.place_ask(a_prices[i], random.randint(1, 100))
        end_time = time.time()
        
        place_t = end_time - start_time
        place_times.append(place_t)

        # To force lots of matches, let's artificially cross the spread 
        # by adding a huge market-like order that spans the other side.
        ob.place_bid(1.0, 1000000) # Should match against all asks
        
        start_time = time.time()
        ob.match_orders()
        end_time = time.time()

        match_t = end_time - start_time
        match_times.append(match_t)

        print(f"N = {n:<7}: Place Time = {place_t:.5f}s, Match Time = {match_t:.5f}s")

    plt.figure(figsize=(10, 5))
    plt.plot(ns, place_times, marker='o', label='Time to Place Orders (bids + asks)')
    plt.plot(ns, match_times, marker='s', label='Time to Match Orders (bulk sweep)')
    plt.xscale('log')
    plt.yscale('log')
    plt.xlabel('Number of Orders (N)')
    plt.ylabel('Time (seconds)')
    plt.title('Order Book Benchmark - Time Complexity')
    plt.legend()
    plt.grid(True, which='both', ls='--', alpha=0.5)
    
    # Save the plot
    plt.savefig('orderbook_benchmark.png')
    print("Benchmark completed. Plot saved as 'orderbook_benchmark.png'.")

if __name__ == '__main__':
    run_unit_tests()
    
    try:
        run_benchmark()
    except Exception as e:
        print(f"Failed to run benchmark: {e}")
