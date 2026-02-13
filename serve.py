"""IQ Workspace — Full on-chain app platform server"""
import json, time, os, subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = int(os.environ.get("PORT", "3476"))
RPC_URL = os.environ.get("SOLANA_RPC_URL", "")
VENV_PY = "/root/clawd/iqlabs-demo/venv/bin/python"
HELPER = "/root/clawd/iqlabs-demo/api_helpers.py"
PREPARE_TX = "/root/clawd/iqlabs-demo/prepare_tx.py"
notes = []

with open("/root/clawd/iqlabs-demo/index.html") as f:
    HTML = f.read()

def run_helper(cmd, *args):
    """Run a Python helper command and return parsed JSON."""
    r = subprocess.run(
        [VENV_PY, HELPER, cmd, *args],
        capture_output=True, text=True, timeout=90,
        env={**os.environ, "SOLANA_RPC_URL": RPC_URL}
    )
    if r.returncode != 0:
        raise Exception(r.stderr.strip() or f"exit {r.returncode}")
    return json.loads(r.stdout.strip())

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.replace("/iqlabs", "", 1) or "/"
        parsed = urlparse(path)
        qs = parse_qs(parsed.query)

        if parsed.path == "/api/notes":
            self._json(200, notes)

        elif parsed.path == "/api/tables/read":
            table = qs.get("table", [""])[0]
            if not table:
                self._json(400, {"error": "table param required"})
                return
            try:
                result = run_helper("read_table", table)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif parsed.path == "/api/balance":
            pubkey = qs.get("pubkey", [""])[0]
            if not pubkey:
                self._json(400, {"error": "pubkey required"})
                return
            try:
                r = subprocess.run(
                    [VENV_PY, "-c", f"""
import asyncio, json
from solana.rpc.async_api import AsyncClient
async def main():
    c = AsyncClient("{RPC_URL}")
    resp = await c.get_balance('{pubkey}')
    bal = resp.value / 1e9
    print(json.dumps({{"balance": bal}}))
    await c.close()
asyncio.run(main())
"""],
                    capture_output=True, text=True, timeout=15,
                    env={**os.environ, "SOLANA_RPC_URL": RPC_URL}
                )
                self._json(200, json.loads(r.stdout.strip()))
            except Exception as e:
                self._json(200, {"balance": 0})

        elif parsed.path == "/api/files":
            try:
                result = run_helper("list_files")
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif parsed.path == "/api/read":
            tx = qs.get("tx", [""])[0]
            if not tx:
                self._json(400, {"error": "tx param required"})
                return
            try:
                result = run_helper("read_note", tx)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif parsed.path == "/api/connections":
            try:
                result = run_helper("list_connections")
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif parsed.path == "/api/connections/check":
            target = qs.get("target", [""])[0]
            if not target:
                self._json(400, {"error": "target param required"})
                return
            try:
                result = run_helper("check_connection", target)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif parsed.path == "/api/messages":
            target = qs.get("target", [""])[0]
            if not target:
                self._json(400, {"error": "target param required"})
                return
            try:
                result = run_helper("read_messages", target)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif parsed.path == "/api/profile":
            try:
                result = run_helper("read_profile")
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif parsed.path == "/api/search":
            q = qs.get("q", [""])[0]
            if not q:
                self._json(400, {"error": "q param required"})
                return
            # Search in-memory notes + on-chain
            local_results = [n for n in notes if q.lower() in n.get("title","").lower() or q.lower() in n.get("content","").lower()]
            try:
                chain_results = run_helper("search", q)
            except Exception:
                chain_results = []
            self._json(200, {"notes": local_results, "files": chain_results})

        elif parsed.path == "/api/export":
            self._json(200, {"notes": notes, "exported_at": int(time.time())})

        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(HTML.encode())

    def do_POST(self):
        path = self.path.replace("/iqlabs", "", 1) or "/"
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))

        if path == "/api/notes":
            title = body.get("title", "").strip()
            content = body.get("content", "").strip()
            if not title or not content:
                self._json(400, {"error": "Title and content required"})
                return
            try:
                result = run_helper("store_note", title, content)
                note = {
                    "title": title, "content": content,
                    "timestamp": int(time.time()),
                    "tx_signature": result["signature"],
                    "explorer_url": f"https://solscan.io/tx/{result['signature']}"
                }
                notes.append(note)
                self._json(200, note)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/tables/write":
            table = body.get("table", "").strip()
            row = body.get("row", {})
            if not table or not row:
                self._json(400, {"error": "table and row required"})
                return
            try:
                result = run_helper("write_row", table, json.dumps(row))
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/upload":
            filename = body.get("filename", "").strip()
            data = body.get("data", "").strip()
            filetype = body.get("filetype", "")
            if not filename or not data:
                self._json(400, {"error": "filename and data required"})
                return
            try:
                result = run_helper("upload_file", filename, data, filetype)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/connections/request":
            target = body.get("target", "").strip()
            if not target:
                self._json(400, {"error": "target pubkey required"})
                return
            try:
                result = run_helper("request_friend", target)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/connections/approve":
            target = body.get("target", "").strip()
            if not target:
                self._json(400, {"error": "target pubkey required"})
                return
            try:
                result = run_helper("approve_connection", target)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/connections/reject":
            target = body.get("target", "").strip()
            if not target:
                self._json(400, {"error": "target pubkey required"})
                return
            try:
                result = run_helper("reject_connection", target)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/messages":
            target = body.get("target", "").strip()
            text = body.get("text", "").strip()
            if not target or not text:
                self._json(400, {"error": "target and text required"})
                return
            try:
                result = run_helper("send_message", target, text)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/profile":
            name = body.get("name", "").strip()
            bio = body.get("bio", "").strip()
            if not name:
                self._json(400, {"error": "name required"})
                return
            try:
                result = run_helper("save_profile", name, bio)
                self._json(200, result)
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/prepare-note":
            pubkey = body.get("pubkey", "").strip()
            title = body.get("title", "").strip()
            content = body.get("content", "").strip()
            if not pubkey or not title or not content:
                self._json(400, {"error": "pubkey, title, and content required"})
                return
            try:
                r = subprocess.run(
                    [VENV_PY, PREPARE_TX, "prepare_note", pubkey, title, content],
                    capture_output=True, text=True, timeout=90,
                    env={**os.environ, "SOLANA_RPC_URL": RPC_URL}
                )
                if r.returncode != 0:
                    raise Exception(r.stderr.strip() or f"exit {r.returncode}")
                self._json(200, json.loads(r.stdout.strip()))
            except Exception as e:
                self._json(500, {"error": str(e)})

        elif path == "/api/submit-tx":
            signed_tx = body.get("signed_tx", "").strip()
            if not signed_tx:
                self._json(400, {"error": "signed_tx required"})
                return
            try:
                r = subprocess.run(
                    [VENV_PY, PREPARE_TX, "submit", signed_tx],
                    capture_output=True, text=True, timeout=90,
                    env={**os.environ, "SOLANA_RPC_URL": RPC_URL}
                )
                if r.returncode != 0:
                    raise Exception(r.stderr.strip() or f"exit {r.returncode}")
                self._json(200, json.loads(r.stdout.strip()))
            except Exception as e:
                self._json(500, {"error": str(e)})

        else:
            self._json(404, {"error": "not found"})

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _json(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, *a): pass

print(f"IQ Workspace running on http://0.0.0.0:{PORT}")
HTTPServer(("0.0.0.0", PORT), H).serve_forever()
