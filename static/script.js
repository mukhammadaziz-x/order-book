let currentAction = 'buy';
let currentOutcome = 'yes';
let currentYesPrice = 0;
let currentNoPrice = 0;

let chartInstance = null;

const ctx = document.getElementById('priceChart').getContext('2d');
chartInstance = new Chart(ctx, {
    type: 'line',
    data: {
        labels: [],
        datasets: [{
            label: 'YES chance',
            data: [],
            borderColor: '#38bdf8',
            backgroundColor: 'rgba(56, 189, 248, 0.1)',
            borderWidth: 2,
            pointRadius: 0,
            fill: true,
            tension: 0.1
        }]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: { enabled: true }
        },
        scales: {
            x: { display: false },
            y: {
                position: 'right',
                min: 0,
                max: 100,
                ticks: {
                    callback: function(value) { return value + '%'; },
                    color: '#718096'
                },
                grid: {
                    color: 'rgba(255, 255, 255, 0.05)'
                }
            }
        }
    }
});

function updateChart(history) {
    if (!history || history.length === 0) return;
    const labels = history.map(h => new Date(h.time * 1000).toLocaleTimeString());
    const data = history.map(h => h.price * 100);
    
    chartInstance.data.labels = labels;
    chartInstance.data.datasets[0].data = data;
    chartInstance.update();
    
    // Update header stats
    const lastPrice = history[history.length - 1].price;
    let trend = 0;
    if (history.length > 10) {
        trend = ((lastPrice - history[history.length - 10].price) * 100).toFixed(1);
    }
    const trendEl = document.querySelector('.trend');
    if (trend > 0) {
        trendEl.innerHTML = `&#9650; ${Math.abs(trend)}%`;
        trendEl.className = 'trend up';
        trendEl.style.color = '#10b981';
    } else if (trend < 0) {
        trendEl.innerHTML = `&#9660; ${Math.abs(trend)}%`;
        trendEl.className = 'trend down';
        trendEl.style.color = '#f43f5e';
    } else {
        trendEl.innerHTML = `&#9650; 0%`;
        trendEl.className = 'trend up';
        trendEl.style.color = '#718096';
    }
}

async function fetchState() {
    try {
        const res = await fetch('/api/state');
        if (!res.ok) return;
        const data = await res.json();
        
        currentYesPrice = data.yes_price;
        currentNoPrice = data.no_price;
        
        document.getElementById('yes-price').innerText = (currentYesPrice * 100).toFixed(1) + '¢';
        document.getElementById('no-price').innerText = (currentNoPrice * 100).toFixed(1) + '¢';
        document.getElementById('current-chance').innerText = (data.chance * 100).toFixed(1) + '% chance';
        
        updateChart(data.price_history);
        updateOrderBook(data.bids, data.asks);
        updateCalculations();
        
    } catch (e) {
        console.error("Failed to fetch state:", e);
    }
}

function updateOrderBook(bids, asks) {
    const bidsHtml = [
        '<div class="ob-row head"><span>Price</span><span>Amount</span></div>',
        ...bids.map(b => `<div class="ob-row"><span class="price green">${(b.price*100).toFixed(1)}¢</span><span class="qty">${b.qty.toLocaleString()}</span></div>`)
    ].join('');
    
    const asksHtml = [
        '<div class="ob-row head"><span>Price</span><span>Amount</span></div>',
        ...asks.map(a => `<div class="ob-row"><span class="price red">${(a.price*100).toFixed(1)}¢</span><span class="qty">${a.qty.toLocaleString()}</span></div>`)
    ].join('');
    
    document.getElementById('bids-list').innerHTML = `<h4>Bids (Buy YES)</h4>${bidsHtml}`;
    document.getElementById('asks-list').innerHTML = `<h4>Asks (Sell YES)</h4>${asksHtml}`;
}

function updateCalculations() {
    const amountStr = document.getElementById('trade-amount').value;
    const amount = parseFloat(amountStr) || 0;
    const priceContext = currentOutcome === 'yes' ? currentYesPrice : currentNoPrice;
    
    document.getElementById('avg-price').innerText = (priceContext * 100).toFixed(1) + '¢';
    
    const potReturnEl = document.getElementById('potential-return');
    
    if (priceContext > 0 && amount > 0) {
        // Amount is in dollars, price is in dollars (e.g. 0.04)
        // number of shares = amount / priceContext
        const shares = amount / priceContext;
        document.getElementById('shares-received').innerText = shares.toFixed(2);
        
        const returnVal = shares * 1.0; // payout is $1 per share if right
        const roi = ((returnVal - amount) / amount) * 100;
        
        potReturnEl.innerText = `$${returnVal.toFixed(2)} (${roi.toFixed(1)}%)`;
        potReturnEl.className = 'green';
    } else {
        document.getElementById('shares-received').innerText = '0.00';
        potReturnEl.innerText = '$0.00 (0.00%)';
        potReturnEl.className = '';
    }
}

// Event Listeners
document.querySelectorAll('.tab').forEach(btn => {
    btn.addEventListener('click', (e) => {
        document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        currentAction = e.target.dataset.tab; // 'buy' or 'sell'
        
        // Update Action Btn text
        document.getElementById('trade-btn').innerText = currentAction === 'buy' ? 'Buy' : 'Sell';
        
        updateCalculations();
    });
});

document.querySelectorAll('.outcome-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        document.querySelectorAll('.outcome-btn').forEach(b => b.classList.remove('active'));
        const target = e.currentTarget;
        target.classList.add('active');
        currentOutcome = target.dataset.outcome; // 'yes' or 'no'
        updateCalculations();
    });
});

document.querySelectorAll('.quick-amounts button').forEach(btn => {
    btn.addEventListener('click', (e) => {
        const val = e.target.dataset.val;
        const input = document.getElementById('trade-amount');
        let current = parseFloat(input.value) || 0;
        
        if (val === 'max') {
            current = 1000;
        } else {
            current += parseFloat(val);
        }
        input.value = current;
        updateCalculations();
    });
});

document.getElementById('trade-amount').addEventListener('input', updateCalculations);

document.getElementById('trade-btn').addEventListener('click', async () => {
    const amount = parseFloat(document.getElementById('trade-amount').value);
    if (!amount || amount <= 0) return alert('Enter a valid amount');
    
    const priceContext = currentOutcome === 'yes' ? currentYesPrice : currentNoPrice;
    if (priceContext <= 0) return alert('Invalid price');
    const quantity = Math.floor(amount / priceContext);
    
    if (quantity === 0) return alert('Amount too small for 1 share');
    
    const actionStr = `${currentAction}_${currentOutcome}`; // e.g., buy_yes, sell_no
    
    const btn = document.getElementById('trade-btn');
    const originalText = btn.innerText;
    btn.innerText = 'Processing...';
    btn.disabled = true;
    
    try {
        const res = await fetch('/api/order', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: actionStr, quantity })
        });
        
        const data = await res.json();
        if (res.ok) {
            const tradedShares = data.trades.reduce((sum, t) => sum + t.quantity, 0);
            alert(`Order placed! Traded ${tradedShares} shares.`);
            fetchState();
        } else {
            alert(`Error: ${data.detail}`);
        }
    } catch (e) {
        alert('Failed to place order.');
    } finally {
        btn.innerText = originalText;
        btn.disabled = false;
    }
});

// Setup
fetchState();
setInterval(fetchState, 1000);
