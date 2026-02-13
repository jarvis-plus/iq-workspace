# IQ Workspace Build Loop

## Context
You are improving IQ Workspace — a full on-chain app platform using IQLabs SDK on Solana.
App lives at /root/clawd/iqlabs-demo/ and is live at https://jarvis.tail6a9bde.ts.net/iqlabs

## Current Files
- index.html — Single-page app (HTML/CSS/JS)
- serve.py — Python HTTP server on port 3476
- api_helpers.py — IQLabs SDK wrapper
- write_note.py — Note writer script
- test.spec.ts — Playwright tests
- venv/ — Python venv with iqlabs-solana-sdk

## IQLabs SDK (Python, in venv)
- writer.code_in(connection, signer, chunks, filename) — inscribe data
- reader.read_code_in(tx_sig) — read inscription
- writer.write_row(conn, signer, db_root, table, json_str) — write table row
- reader.read_table_rows(db_root, table, pubkey) — read table
- reader.get_tablelist_from_root(db_root, pubkey) — list tables
- reader.fetch_inventory_transactions(pubkey) — list files
- writer.request_connection() — friend requests
- writer.manage_connection() — approve/reject/block
- reader.read_connection() — check status
- writer.write_connection_row() — DMs between friends
- reader.fetch_user_connections() — list connections

RPC URL: run `pass solana/helius-rpc-url`
Wallet keypair: /root/clawd/jarvis-wallet.json

## Tasks (do as many as you can)
1. Add on-chain messaging UI (send/receive messages between wallets using connection PDAs)
2. Add file upload capability (inscribe files via code_in, show in gallery with previews)
3. Add user profile section (name, bio stored on-chain)
4. Add search across notes and tables
5. Add export (download notes as JSON)
6. Improve mobile responsiveness
7. Add connection management (send friend requests, approve/reject)
8. Add shared notes (write notes visible to connected friends)
9. Fix any bugs in existing features
10. Make the UI even more polished

## After changes
Restart server: kill $(lsof -ti:3476) 2>/dev/null; sleep 1; SOLANA_RPC_URL=$(pass solana/helius-rpc-url) nohup python3 /root/clawd/iqlabs-demo/serve.py &>/tmp/iqlabs.log &

Run tests: cd /root/clawd/iqlabs-demo && npx playwright test

## Rules
- Keep it as a single HTML file (index.html) — no frameworks
- serve.py handles all API routes
- Shell out to venv/bin/python for SDK calls
- Test with curl after adding API routes
- Keep the dark theme, keep it clean
