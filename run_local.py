#!/usr/bin/env python3
"""
Simplified local runner without ngrok.
Use for local testing via LAN or with manual ngrok setup.
"""
import os, time, subprocess, sys
from dotenv import load_dotenv

def start_flask():
    py = sys.executable
    print('[+] Starting Flask server on http://127.0.0.1:8081 ...')
    return subprocess.Popen([py, 'pyton/webapp_server.py'], cwd=os.getcwd())

def start_bot():
    py = sys.executable
    print('[+] Starting Telegram bot...')
    return subprocess.Popen([py, 'pyton/bot_with_db.py'], cwd=os.getcwd())

def main():
    load_dotenv()
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    webapp_url = os.getenv('WEBAPP_URL', 'https://your-ngrok-url.ngrok-free.dev/order_confirmation.html')
    
    if not token:
        print('[ERROR] TELEGRAM_BOT_TOKEN not set in .env')
        return
    
    print('='*60)
    print('LOCAL RUNNER (no ngrok auto-setup)')
    print('='*60)
    print(f'Flask: http://127.0.0.1:8081/order_confirmation.html')
    print(f'Bot WEBAPP_URL: {webapp_url}')
    print('')
    print('MANUAL NGROK SETUP:')
    print('  1. Open terminal: ngrok http 8081')
    print('  2. Copy the https URL (e.g. https://abc-123.ngrok-free.dev)')
    print('  3. Update .env: WEBAPP_URL=https://abc-123.ngrok-free.dev/order_confirmation.html')
    print('  4. Restart this script')
    print('='*60)
    
    flask_proc = start_flask()
    time.sleep(2)
    
    if flask_proc.poll() is not None:
        print('[ERROR] Flask exited immediately. Check for errors.')
        return
    
    bot_proc = start_bot()
    time.sleep(2)
    
    if bot_proc.poll() is not None:
        print('[ERROR] Bot exited immediately. Check for errors.')
        return
    
    print('')
    print('[SUCCESS] Both processes running!')
    print('Press CTRL+C to stop.')
    
    try:
        while True:
            time.sleep(5)
            if flask_proc.poll() is not None:
                print('[WARN] Flask stopped.')
                break
            if bot_proc.poll() is not None:
                print('[WARN] Bot stopped.')
                break
    except KeyboardInterrupt:
        print('\n[+] Stopping...')
    
    for p in (flask_proc, bot_proc):
        try:
            if p and p.poll() is None:
                p.terminate()
                p.wait(timeout=3)
        except Exception:
            pass
    
    print('[+] Done.')

if __name__ == '__main__':
    main()
