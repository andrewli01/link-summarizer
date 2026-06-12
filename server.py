import os
import json
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

API_KEY = os.getenv("ANTHROPIC_API_KEY")


class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        print(f"  {self.address_string()} - {format % args}")

    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def do_GET(self):
        if self.path == "/":
            try:
                with open("index.html", "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(content)
            except FileNotFoundError:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"index.html not found")
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path != "/summarize":
            self.send_response(404)
            self.end_headers()
            return

        if not API_KEY:
            self._json_error(500, "ANTHROPIC_API_KEY is not set. Add it in Railway's Variables tab.")
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        try:
            data = json.loads(body)
            url = data.get("url", "").strip()
        except Exception:
            self._json_error(400, "Invalid JSON body")
            return

        if not url:
            self._json_error(400, "No URL provided")
            return

        if not (url.startswith("http://") or url.startswith("https://")):
            self._json_error(400, "URL must start with http:// or https://")
            return

        try:
            summary = self._call_claude(url)
            self._json_ok({"summary": summary})
        except Exception as e:
            self._json_error(500, str(e))

    def _call_claude(self, url):
        payload = json.dumps({
            "model": "claude-sonnet-4-6",
            "max_tokens": 1000,
            "tools": [{"type": "web_search_20250305", "name": "web_search"}],
            "system": (
                "You are a helpful assistant. When given a URL, use your web search "
                "capability to fetch and read the content at that URL, then provide a "
                "clear, concise summary in 3-5 sentences covering the main topic, key "
                "points, and any important conclusions. Be factual and direct."
            ),
            "messages": [
                {"role": "user", "content": f"Please read and summarize the content at this URL: {url}"}
            ]
        }).encode()

        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": API_KEY,
                "anthropic-version": "2023-06-01",
                "anthropic-beta": "web-search-2025-03-05",
            },
            method="POST"
        )

        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())

        text = " ".join(
            block["text"]
            for block in result.get("content", [])
            if block.get("type") == "text"
        ).strip()

        if not text:
            raise ValueError("Claude returned no summary. The page may be inaccessible.")

        return text

    def _json_ok(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def _json_error(self, code, message):
        body = json.dumps({"error": message}).encode()
        self.send_response(code)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    print(f"\n  Link Summarizer running on port {port}")
    print("  Press Ctrl+C to stop.\n")
    HTTPServer(("", port), Handler).serve_forever()
