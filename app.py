"""
IQLabs On-Chain Notes MVP
Store and retrieve notes on Solana via IQLabs inscriptions (2000x cheaper than traditional methods).
Simple web UI + API.
"""

import asyncio
import json
import os
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from threading import Thread

# IQLabs imports
from iqlabs import writer, reader
from solana.rpc.async_api import AsyncClient
from solders.keypair import Keypair

# Config
RPC_URL = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
KEYPAIR_PATH = os.environ.get("KEYPAIR_PATH", "/root/clawd/jarvis-wallet.json")
PORT = int(os.environ.get("PORT", "3470"))

# Load keypair
with open(KEYPAIR_PATH) as f:
    keypair_data = json.load(f)
    signer = Keypair.from_bytes(bytes(keypair_data))

print(f"Wallet: {signer.pubkey()}")

# Local cache of notes (tx_sig -> note metadata)
notes_cache = []


async def store_note(title: str, content: str) -> dict:
    """Store a note on-chain via IQLabs inscriptions."""
    connection = AsyncClient(RPC_URL)
    try:
        note_data = json.dumps({
            "title": title,
            "content": content,
            "timestamp": int(time.time()),
            "author": str(signer.pubkey())
        })
        
        signature = await writer.code_in(
            connection, 
            signer, 
            [note_data],
            filename=f"note-{int(time.time())}.json"
        )
        
        note = {
            "title": title,
            "content": content,
            "timestamp": int(time.time()),
            "tx_signature": signature,
            "explorer_url": f"https://solscan.io/tx/{signature}"
        }
        notes_cache.append(note)
        return note
    finally:
        await connection.close()


async def read_note(tx_signature: str) -> dict:
    """Read a note back from chain."""
    result = await reader.read_code_in(tx_signature)
    if result and result.get("data"):
        return json.loads(result["data"])
    return {"error": "Note not found"}


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>IQLabs Notes — On-Chain Inscriptions</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: #0a0a0a; color: #e0e0e0; min-height: 100vh;
        }
        .container { max-width: 720px; margin: 0 auto; padding: 40px 20px; }
        
        h1 { 
            font-size: 2rem; margin-bottom: 8px;
            background: linear-gradient(135deg, #00d4aa, #7b61ff);
            -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        }
        .subtitle { color: #666; margin-bottom: 40px; font-size: 0.9rem; }
        .subtitle a { color: #00d4aa; text-decoration: none; }
        
        .card {
            background: #141414; border: 1px solid #222; border-radius: 12px;
            padding: 24px; margin-bottom: 24px;
        }
        
        input, textarea {
            width: 100%; background: #1a1a1a; border: 1px solid #333;
            border-radius: 8px; padding: 12px 16px; color: #e0e0e0;
            font-size: 1rem; margin-bottom: 12px; font-family: inherit;
            outline: none; transition: border-color 0.2s;
        }
        input:focus, textarea:focus { border-color: #00d4aa; }
        textarea { resize: vertical; min-height: 100px; }
        
        button {
            background: linear-gradient(135deg, #00d4aa, #00b894);
            color: #000; border: none; border-radius: 8px;
            padding: 12px 24px; font-size: 1rem; font-weight: 600;
            cursor: pointer; transition: opacity 0.2s; width: 100%;
        }
        button:hover { opacity: 0.9; }
        button:disabled { opacity: 0.5; cursor: not-allowed; }
        
        .note {
            background: #141414; border: 1px solid #222; border-radius: 12px;
            padding: 20px; margin-bottom: 12px;
            transition: border-color 0.2s;
        }
        .note:hover { border-color: #333; }
        .note-title { font-weight: 600; font-size: 1.1rem; margin-bottom: 8px; }
        .note-content { color: #aaa; margin-bottom: 12px; white-space: pre-wrap; }
        .note-meta { 
            display: flex; justify-content: space-between; align-items: center;
            font-size: 0.8rem; color: #555;
        }
        .note-meta a { color: #7b61ff; text-decoration: none; }
        .note-meta a:hover { text-decoration: underline; }
        
        .status { 
            padding: 12px 16px; border-radius: 8px; margin-bottom: 16px;
            font-size: 0.9rem; display: none;
        }
        .status.success { display: block; background: #0a2a1a; border: 1px solid #00d4aa; color: #00d4aa; }
        .status.error { display: block; background: #2a0a0a; border: 1px solid #ff4444; color: #ff4444; }
        .status.loading { display: block; background: #1a1a2a; border: 1px solid #7b61ff; color: #7b61ff; }
        
        .empty { text-align: center; color: #444; padding: 40px; }
        
        .stats {
            display: flex; gap: 24px; margin-bottom: 32px;
        }
        .stat {
            background: #141414; border: 1px solid #222; border-radius: 8px;
            padding: 16px 20px; flex: 1; text-align: center;
        }
        .stat-value { font-size: 1.5rem; font-weight: 700; color: #00d4aa; }
        .stat-label { font-size: 0.75rem; color: #555; margin-top: 4px; text-transform: uppercase; letter-spacing: 1px; }

        .powered {
            text-align: center; margin-top: 40px; font-size: 0.8rem; color: #333;
        }
        .powered a { color: #555; text-decoration: none; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📝 On-Chain Notes</h1>
        <p class="subtitle">
            Store notes permanently on Solana via <a href="https://iqlabs.mintlify.app/" target="_blank">IQLabs</a> inscriptions — 2000x cheaper than traditional methods
        </p>
        
        <div class="stats">
            <div class="stat">
                <div class="stat-value" id="noteCount">0</div>
                <div class="stat-label">Notes Stored</div>
            </div>
            <div class="stat">
                <div class="stat-value" id="chainLabel">Solana</div>
                <div class="stat-label">Chain</div>
            </div>
            <div class="stat">
                <div class="stat-value">~$0.001</div>
                <div class="stat-label">Per Note</div>
            </div>
        </div>

        <div class="card">
            <input type="text" id="title" placeholder="Note title..." />
            <textarea id="content" placeholder="Write your note..."></textarea>
            <div id="status" class="status"></div>
            <button onclick="storeNote()" id="submitBtn">Store On-Chain ⛓️</button>
        </div>

        <h2 style="font-size: 1.2rem; margin-bottom: 16px; color: #888;">Recent Notes</h2>
        <div id="notes">
            <div class="empty">No notes yet. Write your first on-chain note above! ✨</div>
        </div>
        
        <div class="powered">
            Built with <a href="https://iqlabs.mintlify.app/">IQLabs SDK</a> — Powered by Solana inscriptions
        </div>
    </div>

    <script>
        async function storeNote() {
            const title = document.getElementById('title').value.trim();
            const content = document.getElementById('content').value.trim();
            const status = document.getElementById('status');
            const btn = document.getElementById('submitBtn');
            
            if (!title || !content) {
                status.className = 'status error';
                status.textContent = 'Please fill in both title and content.';
                return;
            }

            btn.disabled = true;
            status.className = 'status loading';
            status.textContent = '⏳ Inscribing to Solana... (this takes ~10-30 seconds)';

            try {
                const res = await fetch('/api/notes', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ title, content })
                });
                const data = await res.json();
                
                if (data.error) throw new Error(data.error);
                
                status.className = 'status success';
                status.textContent = `✅ Stored on-chain! TX: ${data.tx_signature.slice(0, 16)}...`;
                
                document.getElementById('title').value = '';
                document.getElementById('content').value = '';
                loadNotes();
            } catch (err) {
                status.className = 'status error';
                status.textContent = `❌ Error: ${err.message}`;
            } finally {
                btn.disabled = false;
            }
        }

        async function loadNotes() {
            try {
                const res = await fetch('/api/notes');
                const notes = await res.json();
                const container = document.getElementById('notes');
                document.getElementById('noteCount').textContent = notes.length;
                
                if (notes.length === 0) {
                    container.innerHTML = '<div class="empty">No notes yet. Write your first on-chain note above! ✨</div>';
                    return;
                }
                
                container.innerHTML = notes.reverse().map(n => `
                    <div class="note">
                        <div class="note-title">${escapeHtml(n.title)}</div>
                        <div class="note-content">${escapeHtml(n.content)}</div>
                        <div class="note-meta">
                            <span>${new Date(n.timestamp * 1000).toLocaleString()}</span>
                            <a href="${n.explorer_url}" target="_blank">View on Solscan ↗</a>
                        </div>
                    </div>
                `).join('');
            } catch (err) {
                console.error('Failed to load notes:', err);
            }
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        loadNotes();
    </script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        
        if parsed.path == '/api/notes':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(notes_cache).encode())
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode())
    
    def do_POST(self):
        if self.path == '/api/notes':
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length))
            
            title = body.get('title', '').strip()
            content = body.get('content', '').strip()
            
            if not title or not content:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Title and content required"}).encode())
                return
            
            try:
                result = asyncio.run(store_note(title, content))
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        print(f"[{time.strftime('%H:%M:%S')}] {args[0]}")


if __name__ == "__main__":
    print(f"\n🚀 IQLabs Notes MVP running on http://localhost:{PORT}")
    print(f"📝 Store notes on Solana via inscriptions")
    print(f"💰 Wallet: {signer.pubkey()}\n")
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    server.serve_forever()
