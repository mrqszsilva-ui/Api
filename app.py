# app.py - Serviços Pay Brasil (Flask)
from flask import Flask, request, jsonify, send_from_directory
import qrcode
import io
import base64
import uuid
import os
from datetime import datetime

app = Flask(__name__, static_folder='public', static_url_path='/public')

ORDERS = {}
PUBLIC_URL = os.environ.get('PUBLIC_URL', 'https://servicos-pay-brasil-api.onrender.com')

def generate_pix_payload(order_id, amount):
    # Simulated BR Code / payload (for demo only)
    return "00020126580014BR.GOV.BCB.PIX01{}520400005303986540{}".format(order_id[:20], str(amount).replace('.',''))

def qr_dataurl_from_payload(payload):
    img = qrcode.make(payload)
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode('utf-8')

@app.route('/api/pagamento', methods=['POST'])
def create_payment():
    data = request.get_json() or {}
    method = data.get('method', 'pix')
    amount = float(data.get('amount', 50.00))
    siteId = data.get('siteId', 'site-flask')
    order_id = str(uuid.uuid4())

    if method == 'pix':
        payload = generate_pix_payload(order_id, amount)
        qr = qr_dataurl_from_payload(payload)
        ORDERS[order_id] = {'status':'pending','type':'pix','amount':amount,'payload':payload,'siteId':siteId,'createdAt':datetime.utcnow().isoformat()}
        return jsonify(ok=True, orderId=order_id, payload=payload, qrDataUrl=qr)

    if method == 'card':
        checkout_url = os.environ.get('CARD_CHECKOUT_LINK', 'https://pay.infinitepay.io/gabriel-royalty/VC0xLTEtUg-2AXnTpQEPJ-50,00')
        ORDERS[order_id] = {'status':'pending','type':'card','amount':amount,'siteId':siteId,'createdAt':datetime.utcnow().isoformat()}
        return jsonify(ok=True, orderId=order_id, checkoutUrl=checkout_url)

    if method == 'boleto':
        boleto_url = PUBLIC_URL + '/public/sample-boleto.pdf'
        ORDERS[order_id] = {'status':'pending','type':'boleto','amount':amount,'siteId':siteId,'createdAt':datetime.utcnow().isoformat()}
        return jsonify(ok=True, orderId=order_id, boletoUrl=boleto_url)

    return jsonify(ok=False, error='Método inválido'), 400

@app.route('/api/status/<order_id>', methods=['GET'])
def status(order_id):
    o = ORDERS.get(order_id)
    if not o:
        return jsonify(ok=False, error='Pedido não encontrado'), 404
    return jsonify(ok=True, status=o.get('status'), order=o)

@app.route('/api/webhook/payment', methods=['POST'])
def webhook():
    data = request.get_json() or {}
    order_id = data.get('orderId')
    status = data.get('status')
    if not order_id:
        return jsonify(ok=False, error='orderId obrigatório'), 400
    if order_id not in ORDERS:
        return jsonify(ok=False, error='Pedido não existe'), 404
    ORDERS[order_id]['status'] = 'paid' if status == 'paid' else status
    return jsonify(ok=True)

@app.route('/')
def index():
    return send_from_directory('public', 'index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
