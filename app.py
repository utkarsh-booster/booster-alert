import os
from flask import Flask, render_template_string, request, jsonify
from flask_cors import CORS
import yfinance as yf
import threading
import time

app = Flask(__name__)
CORS(app)

alerts = []
alert_counter = 0
triggered_alerts = []

def check_prices_loop():
    global alerts, triggered_alerts
    while True:
        try:
            active_alerts = [a for a in alerts if a["status"] == "active"]
            if active_alerts:
                tickers = list(set([a["ticker"] for a in active_alerts]))
                data = yf.download(tickers=tickers, period="1d", interval="1m", group_by='ticker', prepost=True, verbose=False)
                
                for alert in active_alerts:
                    ticker = alert["ticker"]
                    target = alert["target"]
                    condition = alert["condition"]
                    
                    if len(tickers) == 1:
                        current_price = data['Close'].iloc[-1]
                    else:
                        current_price = data[ticker]['Close'].iloc[-1]
                    
                    if (condition == "above" and current_price >= target) or (condition == "below" and current_price <= target):
                        alert["status"] = "triggered"
                        triggered_alerts.append({
                            "id": alert["id"],
                            "ticker": ticker,
                            "price": round(current_price, 2),
                            "target": target,
                            "condition": condition
                        })
        except Exception as e:
            print(f"Data Fetch Error: {e}")
        time.sleep(10)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Booster Alert Pro</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css">
    <style>
        body { background-color: #0e0e10; color: #e4e4e6; font-family: -apple-system, BlinkMacSystemFont, sans-serif; }
        .card { background-color: #18181b; border: 1px solid #27272a; border-radius: 12px; }
        .form-control, .form-select { background-color: #27272a; border: 1px solid #3f3f46; color: white; }
        .form-control:focus, .form-select:focus { background-color: #3f3f46; color: white; border-color: #f59e0b; box-shadow: none; }
        .btn-warning { background-color: #f59e0b; border: none; color: #000; font-weight: 600; }
        .badge-active { background-color: #10b981; color: #fff; }
        .badge-triggered { background-color: #ef4444; color: #fff; }
    </style>
</head>
<body class="container py-4">
    <h3 class="mb-4 text-center text-warning">🚀 Booster Alert Pro (Unlimited & Free)</h3>
    
    <div class="row">
        <div class="col-md-5 mb-4">
            <div class="card p-3 shadow-lg">
                <h5 class="mb-3 text-white">Naya Alert Set Karein</h5>
                <form action="/add_alert" method="POST">
                    <div class="mb-3">
                        <label class="form-label text-secondary">Symbol (e.g., XAUUSD=X, EURUSD=X)</label>
                        <input type="text" name="ticker" class="form-control" placeholder="XAUUSD=X" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label text-secondary">Condition</label>
                        <select name="condition" class="form-select">
                            <option value="above">Price Crosses Above (>=)</option>
                            <option value="below">Price Crosses Below (<=)</option>
                        </select>
                    </div>
                    <div class="mb-3">
                        <label class="form-label text-secondary">Target Price</label>
                        <input type="number" step="any" name="target" class="form-control" placeholder="2350.50" required>
                    </div>
                    <button type="submit" class="btn btn-warning w-100 py-2">Alert Lagayein</button>
                </form>
            </div>
            <div class="mt-3 text-center">
                <button onclick="requestNotificationPermission()" class="btn btn-sm btn-outline-secondary">🔔 Notification Permission Allow Karein</button>
            </div>
        </div>

        <div class="col-md-7">
            <div class="card p-3 shadow-lg">
                <h5 class="mb-3 text-white">Aapke Alerts</h5>
                <div class="table-responsive">
                    <table class="table table-dark table-borderless align-middle m-0">
                        <thead>
                            <tr class="text-secondary" style="border-bottom: 1px solid #27272a;">
                                <th>Symbol</th>
                                <th>Condition</th>
                                <th>Target</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for alert in alerts %}
                            <tr style="border-bottom: 1px solid #1f1f23;">
                                <td class="fw-bold">{{ alert.ticker }}</td>
                                <td>{{ 'ABOVE 📈' if alert.condition == 'above' else 'BELOW 📉' }}</td>
                                <td class="text-warning">{{ alert.target }}</td>
                                <td>
                                    <span class="badge {% if alert.status=='active' %}badge-active{% else %}badge-triggered{% endif %}">
                                        {{ alert.status.upper() }}
                                    </span>
                                </td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>

    <script>
        function requestNotificationPermission() {
            if ("Notification" in window) {
                Notification.requestPermission().then(permission => {
                    if (permission === "granted") alert("Notification Permission Approved! 👍");
                });
            }
        }

        setInterval(async () => {
            try {
                let response = await fetch('/check_triggers');
                let data = await response.json();
                
                if (data.triggered && data.alerts.length > 0) {
                    data.alerts.forEach(alert => {
                        let title = `🚨 PRICE HIT: ${alert.ticker}`;
                        let options = {
                            body: `Price target ${alert.target} hit ho gaya hai! Current: ${alert.price}`,
                            icon: 'https://cdn-icons-png.flaticon.com/512/179/179386.png',
                            vibrate: [200, 100, 200, 100, 200],
                            requireInteraction: true
                        };
                        
                        if (Notification.permission === "granted") {
                            new Notification(title, options);
                        } else {
                            alert(`${title}\\n\\n${options.body}`);
                        }
                    });
                    setTimeout(() => { window.location.reload(); }, 1000);
                }
            } catch (e) { console.log(e); }
        }, 3000);
        
        if ("Notification" in window && Notification.permission === "default") {
            window.addEventListener('load', () => { setTimeout(requestNotificationPermission, 2000); });
        }
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE, alerts=alerts)

@app.route('/add_alert', methods=['POST'])
def add_alert():
    global alert_counter
    ticker = request.form.get('ticker').strip().upper()
    condition = request.form.get('condition')
    target = float(request.form.get('target'))
    
    alert_counter += 1
    alerts.append({
        "id": alert_counter,
        "ticker": ticker,
        "target": target,
        "condition": condition,
        "status": "active"
    })
    return """<script>window.location.href="/";</script>"""

@app.route('/check_triggers')
def check_triggers():
    global triggered_alerts
    if triggered_alerts:
        temp = triggered_alerts.copy()
        triggered_alerts.clear()
        return jsonify({"triggered": True, "alerts": temp})
    return jsonify({"triggered": False, "alerts": []})

if __name__ == '__main__':
    threading.Thread(target=check_prices_loop, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
          
