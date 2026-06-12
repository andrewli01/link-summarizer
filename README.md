# Link Summarizer

Paste any public URL and Claude will read the page and return a clear summary.

## Deploy to Railway

1. Push this folder to a GitHub repo
2. Go to railway.app → New Project → Deploy from GitHub repo
3. Select your repo
4. Go to Variables tab → add: ANTHROPIC_API_KEY = sk-ant-...
5. Railway gives you a public URL — share it with anyone!

## Run locally

1. pip install python-dotenv
2. Add your key to .env: ANTHROPIC_API_KEY=sk-ant-...
3. python server.py
4. Open http://localhost:8000
