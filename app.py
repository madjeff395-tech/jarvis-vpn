from flask import Flask, render_template_string, request, jsonify
import os
import requests
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'default-secret-key')

# Get API keys from environment variables
VULTR_API_KEY = os.environ.get('VULTR_API_KEY')
VULTR_INSTANCE_ID = os.environ.get('VULTR_INSTANCE_ID')
GROQ_API_KEY = os.environ.get('GROQ_API_KEY')

MAINFRAME_MEMORY = {}

# CSS Styles
STYLES = """
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { background: #0a0a0f; color: #00d4ff; font-family: 'Courier New', monospace; min-height: 100vh; padding: 20px; }
.container { max-width: 700px; margin: 0 auto; }
h1 { text-align: center; text-shadow: 0 0 20px #00d4ff; margin-bottom: 30px; }
.box { background: rgba(0,20,40,0.8); border: 1px solid #00d4ff; border-radius: 10px; padding: 20px; margin-bottom: 20px; text-align: center; }
.box-online { border-color: #00ff00; background: rgba(0,50,0,0.3); }
.box-offline { border-color: #ff0040; background: rgba(50,0,0,0.3); }
.btn { background: #00d4ff; color: #0a0a0f; border: none; padding: 15px 40px; font-family: inherit; font-size: 18px; font-weight: bold; cursor: pointer; border-radius: 5px; margin: 10px; min-width: 120px; }
.btn-on { background: #00ff00; }
.btn-off { background: #ff0040; color: white; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
.status-online { color: #00ff00; font-weight: bold; font-size: 24px; }
.status-offline { color: #ff0040; font-weight: bold; font-size: 24px; }
.nav { text-align: center; margin-bottom: 20px; }
.nav a { color: #00d4ff; text-decoration: none; margin: 0 10px; padding: 10px; border: 1px solid #00d4ff; }
.nav a:hover { background: #00d4ff; color: #0a0a0f; }
</style>
"""

# MAIN PAGE WITH ON/OFF BUTTONS
MAIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>J.A.R.V.I.S. VPN Control</title>
    """ + STYLES + """
</head>
<body>
    <div class="container">
        <h1>🔐 J.A.R.V.I.S. VPN Control</h1>
        
        <div class="nav">
            <a href="/">VPN Control</a>
            <a href="/chat">AI Chat</a>
        </div>

        <div class="box" id="status-box">
            <h2>VPN Server Status</h2>
            <div id="status-text">Checking...</div>
            
            <div style="margin: 20px 0;">
                <button class="btn btn-on" id="btn-on" onclick="turnOn()" disabled>▶️ ON</button>
                <button class="btn btn-off" id="btn-off" onclick="turnOff()" disabled>⏹️ OFF</button>
            </div>
            
            <div id="message" style="margin-top: 15px;"></div>
        </div>

        <div class="box">
            <h3>Server Details</h3>
            <p><strong>IP:</strong> 95.179.237.29</p>
            <p><strong>Location:</strong> New York, US</p>
            <p style="font-size: 12px; color: #666; margin-top: 10px;">Cost: $6/month when running</p>
        </div>
    </div>

    <script>
        checkStatus();
        
        function checkStatus() {
            fetch('/api/status')
            .then(r => r.json())
            .then(data => {
                updateUI(data.status);
            });
        }
        
        function updateUI(status) {
            const box = document.getElementById('status-box');
            const text = document.getElementById('status-text');
            const btnOn = document.getElementById('btn-on');
            const btnOff = document.getElementById('btn-off');
            
            btnOn.disabled = false;
            btnOff.disabled = false;
            
            if (status === 'running' || status === 'active') {
                box.className = 'box box-online';
                text.innerHTML = '<span class="status-online">● RUNNING</span>';
                btnOn.disabled = true;
            } else {
                box.className = 'box box-offline';
                text.innerHTML = '<span class="status-offline">● STOPPED</span>';
                btnOff.disabled = true;
            }
        }
        
        function turnOn() {
            document.getElementById('message').innerHTML = 'Starting...';
            fetch('/api/start', {method: 'POST'})
            .then(r => r.json())
            .then(data => {
                document.getElementById('message').innerHTML = data.success ? '✓ Starting!' : 'Error: ' + data.error;
                setTimeout(checkStatus, 30000);
            });
        }
        
        function turnOff() {
            if (!confirm('Stop VPN server?')) return;
            document.getElementById('message').innerHTML = 'Stopping...';
            fetch('/api/stop', {method: 'POST'})
            .then(r => r.json())
            .then(data => {
                document.getElementById('message').innerHTML = data.success ? '✓ Stopped!' : 'Error: ' + data.error;
                setTimeout(checkStatus, 5000);
            });
        }
    </script>
</body>
</html>
"""

# AI CHAT PAGE
CHAT_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>J.A.R.V.I.S. AI</title>
    """ + STYLES + """
</head>
<body>
    <div class="container">
        <h1>🤖 J.A.R.V.I.S. AI</h1>
        <div class="nav">
            <a href="/">VPN Control</a>
        </div>
        <div class="box">
            <div id="chat" style="height: 400px; overflow-y: auto; border: 1px solid #00d4ff; border-radius: 10px; padding: 15px; margin-bottom: 15px; background: rgba(0,10,20,0.5);">
                <div style="margin-bottom: 15px; padding: 10px; border-radius: 5px; background: rgba(255,0,64,0.1); border-left: 4px solid #ff0040; margin-right: 50px;">
                    <strong>J.A.R.V.I.S.:</strong><br>Systems online. How may I assist you?
                </div>
            </div>
            <div style="display: flex; gap: 10px;">
                <input type="text" id="msg" placeholder="Enter command..." style="flex: 1; background: #0a0a0f; border: 1px solid #00d4ff; color: #00d4ff; padding: 12px;">
                <button class="btn" onclick="send()" style="min-width: auto;">SEND</button>
            </div>
        </div>
    </div>
    <script>
        function send() {
            const input = document.getElementById('msg');
            const text = input.value.trim();
            if (!text) return;
            const chat = document.getElementById('chat');
            chat.innerHTML += '<div style="margin-bottom: 15px; padding: 10px; border-radius: 5px; background: rgba(0,212,255,0.1); border-left: 4px solid #00d4ff; margin-left: auto; max-width: 80%;"><strong>You:</strong><br>' + text + '</div>';
            input.value = '';
            fetch('/api/chat', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({message: text})})
            .then(r => r.json()).then(data => {
                chat.innerHTML += '<div style="margin-bottom: 15px; padding: 10px; border-radius: 5px; background: rgba(255,0,64,0.1); border-left: 4px solid #ff0040; margin-right: auto; max-width: 80%;"><strong>J.A.R.V.I.S.:</strong><br>' + data.reply + '</div>';
                chat.scrollTop = chat.scrollHeight;
            });
        }
        document.getElementById('msg').addEventListener('keypress', e => { if (e.key === 'Enter') send(); });
    </script>
</body>
</html>
"""

# VULTR API FUNCTIONS
def vultr_api_request(endpoint, method="GET", data=None):
    headers = {"Authorization": f"Bearer {VULTR_API_KEY}", "Content-Type": "application/json"}
    url = f"https://api.vultr.com/v2{endpoint}"
    print(f"Vultr API call: {method} {url}")
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=10)
        elif method == "POST":
            response = requests.post(url, headers=headers, json=data, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Vultr API error: {str(e)}")
        return {"error": str(e)}

def get_server_status():
    result = vultr_api_request(f"/instances/{VULTR_INSTANCE_ID}")
    if "error" in result:
        return "unknown"
    return result.get("instance", {}).get("status", "unknown")

def call_groq(messages):
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "llama-3.1-8b-instant", "messages": messages, "temperature": 0.9, "max_tokens": 2000}
    try:
        response = requests.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error: {str(e)}"

# ROUTES
@app.route('/')
def main():
    return MAIN_PAGE

@app.route('/chat')
def chat():
    return CHAT_PAGE

@app.route('/api/status')
def api_status():
    status = get_server_status()
    return jsonify({"status": status})

@app.route('/api/start', methods=['POST'])
def api_start():
    result = vultr_api_request(f"/instances/{VULTR_INSTANCE_ID}/start", method="POST")
    if "error" in result:
        return jsonify({"success": False, "error": result["error"]})
    return jsonify({"success": True})

@app.route('/api/stop', methods=['POST'])
def api_stop():
    result = vultr_api_request(f"/instances/{VULTR_INSTANCE_ID}/halt", method="POST")
    return jsonify({"success": "error" not in result})

@app.route('/api/chat', methods=['POST'])
def api_chat():
    user_id = request.remote_addr
    if user_id not in MAINFRAME_MEMORY:
        MAINFRAME_MEMORY[user_id] = {"history": []}
    text = request.json.get('message', '').strip()
    if not text:
        return jsonify({'reply': 'Error'})
    msgs = [{"role": "system", "content": "You are J.A.R.V.I.S., an AI assistant."}]
    msgs.extend(MAINFRAME_MEMORY[user_id]["history"][-10:])
    msgs.append({"role": "user", "content": text})
    reply = call_groq(msgs)
    MAINFRAME_MEMORY[user_id]["history"].append({"role": "user", "content": text})
    MAINFRAME_MEMORY[user_id]["history"].append({"role": "assistant", "content": reply})
    return jsonify({'reply': reply})

if __name__ == '__main__':
    app.run(debug=True)
