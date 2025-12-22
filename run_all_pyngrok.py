import os, time, subprocess, sys, re
import urllib.request
from pyngrok import ngrok
from dotenv import load_dotenv

def update_env(webapp_url: str, env_path: str):
    lines = []
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    found = False
    for i,l in enumerate(lines):
        if l.strip().startswith('WEBAPP_URL='):
            lines[i] = f'WEBAPP_URL={webapp_url}\n'
            found = True
    if not found:
        lines.append(f'WEBAPP_URL={webapp_url}\n')
    with open(env_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)


def start_flask():
    # use venv python if possible
    py = sys.executable
    return subprocess.Popen([py, 'pyton/webapp_server.py'], cwd=os.getcwd())

def start_bot():
    py = sys.executable
    return subprocess.Popen([py, 'pyton/bot_with_db.py'], cwd=os.getcwd())


def main():
    # Load .env first so TELEGRAM_BOT_TOKEN is present
    load_dotenv()
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print('[ERROR] TELEGRAM_BOT_TOKEN not set in environment or .env (load manually before running).')
        return
    print('[+] Starting local Flask server (port 8081)...')
    flask_proc = start_flask()
    # Ждем, пока сервер действительно начнет слушать 127.0.0.1:8081
    def _ping(url: str, timeout=1.5):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.status == 200 or r.status == 304
        except Exception:
            return False
    for i in range(20):
        if flask_proc.poll() is not None:
            break
        if _ping('http://127.0.0.1:8081/order_confirmation.html'):
            print('[+] Flask server is reachable on 127.0.0.1:8081')
            break
        time.sleep(0.5)
    if flask_proc.poll() is not None:
        print('[WARN] Flask exited early; check server logs.')
    print('[+] Cleaning existing ngrok tunnels (if any)...')
    try:
        for t in ngrok.get_tunnels():
            try:
                ngrok.disconnect(t.public_url)
            except Exception:
                pass
        # also kill background daemon
        ngrok.kill()
    except Exception:
        pass
    print('[+] Creating ngrok tunnel for http://127.0.0.1:8081 ...')
    try:
        # Явно указываем адрес 127.0.0.1 через именованный параметр addr,
        # чтобы агент не подменял на localhost (::1)
        tunnel = ngrok.connect(addr="http://127.0.0.1:8081", proto='http')
    except Exception as e:
        print('[WARN] ngrok.connect failed, retrying after kill...')
        try:
            ngrok.kill()
            time.sleep(1)
            tunnel = ngrok.connect(addr="http://127.0.0.1:8081", proto='http')
        except Exception as e2:
            msg = str(e2)
            if 'already online' in msg:
                # Extract existing endpoint URL from error text
                m = re.search(r'https://[A-Za-z0-9\-]+\.ngrok-free\.dev', msg)
                existing_url = m.group(0) if m else os.getenv('WEBAPP_URL','').split('/order_confirmation.html')[0]
                if existing_url:
                    print('[INFO] Reusing existing active endpoint:', existing_url)
                    class DummyTunnel:  # minimal object with public_url
                        def __init__(self, u):
                            self.public_url = existing_url
                    tunnel = DummyTunnel(existing_url)
                else:
                    print('[ERROR] Could not parse existing endpoint URL from error.')
                    return
            else:
                print('[ERROR] Unable to establish ngrok tunnel:', e2)
                return
    public_url = tunnel.public_url
    # ensure https
    if public_url.startswith('http://'):
        https_url = public_url.replace('http://','https://')
    else:
        https_url = public_url
    webapp_full = https_url + '/order_confirmation.html'
    print(f'[+] Tunnel established: {webapp_full}')
    update_env(webapp_full, os.path.join(os.getcwd(), '.env'))
    print('[+] .env updated with WEBAPP_URL')
    print('[+] Starting Telegram bot...')
    bot_proc = start_bot()
    time.sleep(3)
    if bot_proc.poll() is not None:
        print('[ERROR] Bot exited — view its output for details.')
    print('\n===== RUNTIME INFO =====')
    print('WEBAPP_URL =', webapp_full)
    print('Use command in Telegram: /ordertelegrem_bot hwzf 4000 200')
    print('Press CTRL+C to stop all.')
    try:
        while True:
            time.sleep(5)
            if flask_proc.poll() is not None:
                print('[WARN] Flask server stopped.')
            if bot_proc.poll() is not None:
                print('[WARN] Bot process stopped.')
    except KeyboardInterrupt:
        print('\n[+] Shutting down...')
        ngrok.disconnect(tunnel.public_url)
        ngrok.kill()
        for p in (flask_proc, bot_proc):
            try:
                if p and p.poll() is None:
                    p.terminate()
            except Exception:
                pass
        print('[+] Done.')

if __name__ == '__main__':
    main()
