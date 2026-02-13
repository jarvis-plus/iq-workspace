/**
 * IQLabs Notes MVP — Lightweight Bun server
 * Serves UI + shells out to Python SDK for on-chain writes
 */

import { readFileSync } from "fs";

const PORT = Number(process.env.PORT || 3476);
const html = readFileSync(new URL("./index.html", import.meta.url), "utf-8");

interface Note {
  title: string;
  content: string;
  timestamp: number;
  tx_signature: string;
  explorer_url: string;
}

const notes: Note[] = [];

const server = Bun.serve({
  port: PORT,
  async fetch(req) {
    const url = new URL(req.url);

    if (url.pathname === "/api/notes" && req.method === "GET") {
      return Response.json(notes);
    }

    if (url.pathname === "/api/notes" && req.method === "POST") {
      const body = await req.json();
      const { title, content } = body;
      if (!title?.trim() || !content?.trim()) {
        return Response.json({ error: "Title and content required" }, { status: 400 });
      }

      try {
        // Shell out to Python script for on-chain write
        const proc = Bun.spawn([
          "/root/clawd/iqlabs-demo/venv/bin/python",
          "/root/clawd/iqlabs-demo/write_note.py",
          title.trim(),
          content.trim(),
        ], {
          env: { ...process.env, SOLANA_RPC_URL: process.env.SOLANA_RPC_URL || "" },
          timeout: 60_000,
        });

        const output = await new Response(proc.stdout).text();
        const exitCode = await proc.exited;

        if (exitCode !== 0) {
          const stderr = await new Response(proc.stderr).text();
          throw new Error(stderr || `Process exited with code ${exitCode}`);
        }

        const result = JSON.parse(output.trim());
        const note: Note = {
          title: title.trim(),
          content: content.trim(),
          timestamp: Math.floor(Date.now() / 1000),
          tx_signature: result.signature,
          explorer_url: `https://solscan.io/tx/${result.signature}`,
        };
        notes.push(note);
        return Response.json(note);
      } catch (err: any) {
        return Response.json({ error: err.message }, { status: 500 });
      }
    }

    // Serve UI
    return new Response(html, {
      headers: { "Content-Type": "text/html" },
    });
  },
});

console.log(`\n🚀 IQLabs Notes MVP running on http://localhost:${PORT}`);
console.log(`📝 Store notes on Solana via IQLabs inscriptions\n`);
