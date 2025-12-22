#!/usr/bin/env python3
"""
SUPER SIMPLE START SCRIPT
Kills old processes, starts Flask + ngrok + Bot
"""
import os, sys, time, subprocess, signal

def cleanup():
    print("\n[+] Cleaning up...")
    os.system("taskkill /F /IM python.exe 2>nul")
    os.system("taskkill /F /IM ngrok.exe 2>nul")

def main():
    cleanup()
    time.sleep(1)
    
    print("="*60)
    print("STARTING ALL SERVICES")
    print("="*60)
    
    # Start Flask
    print("\n[1/3] Starting Flask...")
    flask_proc = subprocess.Popen(
        [sys.executable, "pyton/webapp_server.py"],
        cwd=os.getcwd()
    )
    time.sleep(3)
    
    # Start ngrok  
    print("\n[2/3] Starting ngrok...")
    ngrok_proc = subprocess.Popen(
        ["ngrok_v3/ngrok.exe", "http", "8081"],
        cwd=os.getcwd()
    )
    time.sleep(5)
    
    # Get ngrok URL
    try:
        import requests
        r = requests.get("http://127.0.0.1:4040/api/tunnels", timeout=5)
        url = r.json()['tunnels'][0]['public_url']
        if url.startswith('http://'):
            url = url.replace('http://', 'https://')
        webapp_url = f"{url}/order_confirmation.html"
        print(f"   Tunnel: {webapp_url}")
        
        # Update .env
        env_path = ".env"
        with open(env_path, 'r') as f:
            lines = f.readlines()
        with open(env_path, 'w') as f:
            for line in lines:
                if line.strip().startswith('WEBAPP_URL='):
                    f.write(f'WEBAPP_URL={webapp_url}\n')
                else:
                    f.write(line)
        print("   .env updated!")
    except Exception as e:
        print(f"   Could not get ngrok URL: {e}")
        print("   Check ngrok window manually")
    
    # Start bot
    print("\n[3/3] Starting bot...")
    bot_proc = subprocess.Popen(
        [sys.executable, "pyton/bot_with_db.py"],
        cwd=os.getcwd()
    )
    time.sleep(2)
    
    print("\n" + "="*60)
    print("✓ ALL RUNNING!")
    print("="*60)
    print("\nFlask:  http://127.0.0.1:8081")
    print("Ngrok:  Check terminal")
    print("Bot:    Ready")
    print("\nTest: /ordertelegrem_bot hwzf 4000 200")
    print("\nPress CTRL+C to stop")
    print("="*60 + "\n")
    
    try:
        while True:
            time.sleep(5)
            if flask_proc.poll() is not None:
                print("[!] Flask died!")
                break
            if bot_proc.poll() is not None:
                print("[!] Bot died!")
                break
            if ngrok_proc.poll() is not None:
                print("[!] ngrok died!")
                break
    except KeyboardInterrupt:
        print("\n[+] Stopping...")
    
    cleanup()
    print("[+] Done!")

if __name__ == '__main__':
    main()
