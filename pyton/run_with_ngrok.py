"""Helper script — runs local webapp_server, opens an ngrok tunnel, sets WEBAPP_URL and runs bot_with_db.py.

Usage: set TELEGRAM_BOT_TOKEN in env or in .env, optionally NGROK_AUTHTOKEN.
Script will:
 - start the local server (pyton/webapp_server.py) on port 8081
 - create a public HTTPS tunnel via pyngrok
 - set WEBAPP_URL to <public_url>/order_confirmation.html
 - start the bot (pyton/bot_with_db.py) with that environment

This keeps processes in foreground so you can Ctrl+C to stop everything.
"""
import os
import subprocess
import sys
import time
import signal
from pyngrok import ngrok, conf
from dotenv import load_dotenv

load_dotenv()

PORT = int(os.environ.get('PORT', 8081))
WEBAPP_PATH = '/order_confirmation.html'

def start_local_server():
    # Start webapp_server.py as subprocess
    # Use the current Python interpreter to ensure the same venv/packages are used
    py = sys.executable
    p = subprocess.Popen([py, 'webapp_server.py'], cwd=os.path.dirname(__file__))
    return p


def start_ngrok(port: int):
    # Optionally set authtoken
    authtoken = os.environ.get('NGROK_AUTHTOKEN')
    if authtoken:
        conf.get_default().auth_token = authtoken
        ngrok.set_auth_token(authtoken)

    # Create an HTTPS tunnel
    tunnel = ngrok.connect(port, bind_tls=True)
    return tunnel


def start_bot(env: dict):
    # Start the bot process (it will read TELEGRAM_BOT_TOKEN from env)
    # Use current interpreter
    py = sys.executable
    p = subprocess.Popen([py, 'bot_with_db.py'], cwd=os.path.dirname(__file__), env=env)
    return p


def main():
    print('Starting local webapp server...')
    server_proc = start_local_server()
    time.sleep(0.7)

    print('Creating ngrok tunnel...')
    tunnel = None
    try:
        tunnel = start_ngrok(PORT)
    except Exception as e:
        print('pyngrok error — cannot create tunnel:', e)
        print('Stopping local server...')
        server_proc.terminate()
        server_proc.wait()
        raise

    public_url = tunnel.public_url
    if public_url.endswith('/'):
        public_url = public_url[:-1]

    webapp_url = public_url + WEBAPP_PATH
    print('ngrok public URL ->', public_url)
    print('WEBAPP_URL will be', webapp_url)

    # Prepare environment for bot
    new_env = os.environ.copy()
    new_env['WEBAPP_URL'] = webapp_url

    print('Starting bot...')
    # For debugging - report presence (not value) of TELEGRAM_BOT_TOKEN in the env we will pass
    print('TELEGRAM_BOT_TOKEN present in env?:', bool(new_env.get('TELEGRAM_BOT_TOKEN')))
    bot_proc = start_bot(new_env)

    try:
        # wait for processes to finish (or Ctrl+C)
        while True:
            if server_proc.poll() is not None:
                raise RuntimeError('Local server exited')
            if bot_proc.poll() is not None:
                raise RuntimeError('Bot process exited')
            time.sleep(0.5)
    except KeyboardInterrupt:
        print('\nInterrupted by user. Shutting down...')
    except Exception as e:
        print('Process error:', e)
    finally:
        try:
            print('Stopping bot...')
            bot_proc.terminate()
            bot_proc.wait(timeout=3)
        except Exception:
            pass
        try:
            print('Stopping local server...')
            server_proc.terminate()
            server_proc.wait(timeout=3)
        except Exception:
            pass
        try:
            print('Killing ngrok tunnel...')
            ngrok.kill()
        except Exception:
            pass

if __name__ == '__main__':
    main()
