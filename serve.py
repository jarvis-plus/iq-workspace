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
            pubkey = qs.get("pubkey", [""])[0]
            if pubkey:
                try:
                    r = subprocess.run(
                        [VENV_PY, "-c", f"""
import asyncio, json
from iqlabs.sdk.utils.connection_helper import set_rpc_url
set_rpc_url("{RPC_URL}")
from iqlabs.sdk import reader
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solders.signature import Signature

async def main():
    pk = Pubkey.from_string('{pubkey}')
    txs = await reader.fetch_account_transactions(pk, limit=30)
    conn = AsyncClient("{RPC_URL}")
    notes = []
    for t in txs:
        sig_str = str(t.signature)
        bt = t.block_time if hasattr(t, 'block_time') else None
        if t.err:
            continue
        try:
            resp = await conn.get_transaction(Signature.from_string(sig_str), encoding="base64", max_supported_transaction_version=0)
            if not resp.value:
                continue
            meta = resp.value.transaction.meta
            logs = [str(l) for l in (meta.log_messages or [])]
            has_codein = any("UserInventoryCodeIn" in l for l in logs)
            if not has_codein:
                continue
            msg = resp.value.transaction.transaction.message
            for ix in msg.instructions:
                data = bytes(ix.data)
                if len(data) < 50:
                    continue
                # Borsh: 8-byte discriminator + 4 bytes + u32 length + JSON string
                pos = 12
                slen = int.from_bytes(data[pos:pos+4], 'little')
                if slen < 1 or slen > 5000 or pos+4+slen > len(data):
                    continue
                try:
                    payload = data[pos+4:pos+4+slen].decode('utf-8')
                    obj = json.loads(payload)
                    inner_data = obj.get('data', '')
                    try:
                        inner = json.loads(inner_data)
                    except:
                        inner = {{"content": inner_data}}
                    notes.append({{
                        "title": inner.get("title", obj.get("filename", "Note")),
                        "content": inner.get("content", inner_data[:500]),
                        "author": inner.get("author", '{pubkey}'),
                        "timestamp": inner.get("timestamp", bt or 0),
                        "explorer_url": f"https://solscan.io/tx/{{sig_str}}",
                        "signature": sig_str
                    }})
                    break
                except:
                    continue
        except:
            continue
    await conn.close()
    print(json.dumps(notes))

asyncio.run(main())
"""],
                        capture_output=True, text=True, timeout=60,
                        env={**os.environ, "SOLANA_RPC_URL": RPC_URL}
                    )
                    if r.returncode == 0 and r.stdout.strip():
                        self._json(200, json.loads(r.stdout.strip()))
                    else:
                        self._json(200, notes)
                except Exception:
                    self._json(200, notes)
            else:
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
from solders.pubkey import Pubkey
async def main():
    c = AsyncClient("{RPC_URL}")
    resp = await c.get_balance(Pubkey.from_string('{pubkey}'))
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
            pubkey = qs.get("pubkey", [""])[0]
            try:
                args = ["list_files"] + ([pubkey] if pubkey else [])
                result = run_helper(*args)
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
            pubkey = qs.get("pubkey", [""])[0]
            try:
                args = ["list_connections"] + ([pubkey] if pubkey else [])
                result = run_helper(*args)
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
            pubkey = qs.get("pubkey", [""])[0]
            try:
                args = ["read_profile"] + ([pubkey] if pubkey else [])
                result = run_helper(*args)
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

        elif parsed.path == "/api/activity":
            pubkey = qs.get("pubkey", [""])[0]
            if not pubkey:
                self._json(400, {"error": "pubkey required"})
                return
            try:
                r = subprocess.run(
                    [VENV_PY, "-c", f"""
import asyncio, json, sys
sys.path.insert(0, 'venv/lib/python3.12/site-packages')
from iqlabs.sdk.utils.connection_helper import set_rpc_url
set_rpc_url("{RPC_URL}")
from iqlabs.sdk import reader
from solders.pubkey import Pubkey
async def main():
    pk = Pubkey.from_string('{pubkey}')
    txs = await reader.fetch_account_transactions(pk, limit=30)
    items = []
    for t in txs:
        sig = str(t.signature) if hasattr(t, 'signature') else ''
        bt = t.block_time if hasattr(t, 'block_time') else None
        err = t.err if hasattr(t, 'err') else None
        items.append({{"signature": sig, "block_time": bt, "status": "failed" if err else "success"}})
    print(json.dumps(items))
asyncio.run(main())
"""],
                    capture_output=True, text=True, timeout=30,
                    env={**os.environ, "SOLANA_RPC_URL": RPC_URL}
                )
                if r.returncode == 0 and r.stdout.strip():
                    self._json(200, json.loads(r.stdout.strip()))
                else:
                    self._json(200, [])
            except Exception as e:
                self._json(200, [])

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
            print(f"[prepare-note] pubkey={pubkey} title={title[:30]}")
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

    def log_message(self, format, *args):
        import sys
        sys.stderr.write(f"[{self.log_date_time_string()}] {format % args}\n")
        sys.stderr.flush()

print(f"IQ Workspace running on http://0.0.0.0:{PORT}")
HTTPServer(("0.0.0.0", PORT), H).serve_forever()
