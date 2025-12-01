"""Tiny Flask server to host order_confirmation.html locally.

Use this for Telegram WebApp testing. It serves the file at /order_confirmation.html
and includes a simple index with a demo link showing query parameters the bot will pass.

Usage (Windows PowerShell):
  $env:FLASK_APP = 'webapp_server.py'
  python -m flask run --host=0.0.0.0 --port=8080

Then expose to the internet with ngrok:
  ngrok http 8080

Set WEBAPP_URL in your bot environment to the ngrok HTTPS URL + /order_confirmation.html
Example: https://abcd-1234.ngrok-free.app/order_confirmation.html

"""
from flask import Flask, send_from_directory, render_template_string, request
import os

APP_DIR = os.path.dirname(__file__)
STATIC_DIR = APP_DIR  # order_confirmation.html is in the same folder

app = Flask(__name__, static_folder=STATIC_DIR)

INDEX_HTML = """
<!doctype html>
<title>Local WebApp Server</title>
<h2>Local Telegram WebApp server</h2>
<p>This server serves <code>order_confirmation.html</code> and forwards URL parameters.</p>
<p>Open the demo page (example query params are included):</p>
<ul>
  <li><a href="/order_confirmation.html?seller=testuser&price=5303&commission=265.15&total=5568.15&id=demo123">open demo WebApp page</a></li>
</ul>
<p>When used with the Telegram bot set <code>WEBAPP_URL</code> to the public ngrok HTTPS URL + <code>/order_confirmation.html</code>.</p>
"""

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

@app.route('/order_confirmation.html')
def order_confirmation():
    # Serve the static HTML file which will read query params client-side
    return send_from_directory(STATIC_DIR, 'order_confirmation.html')

if __name__ == '__main__':
    # Default port 8081 for local testing — avoids conflicts with other dev servers
    port = int(os.environ.get('PORT', 8081))
    app.run(host='0.0.0.0', port=port)
