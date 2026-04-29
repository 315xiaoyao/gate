# !/usr/bin/env python
# coding: utf-8

import hashlib
import hmac
import json
import logging
import os
import sys
import time
import threading
from websocket import WebSocketApp

try:
    import tkinter as tk
    from tkinter import font
except ImportError:
    print("需要安装tkinter")
    sys.exit(1)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

event = threading.Event()
ticker_data = {}
positions = {}
config = {}
config_file = 'config.json'

DEFAULT_CONFIG = {
    "api_key": "YOUR_API_KEY",
    "api_secret": "YOUR_API_SECRET",
    "transparency": 90,
    "positions": [
        {"contract": "ETH_USDT", "entry_price": 3000, "quantity": 0.1, "direction": "long"},
        {"contract": "BTC_USDT", "entry_price": 60000, "quantity": 0.01, "direction": "short"}
    ]
}


def load_config():
    global config, positions
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            config = DEFAULT_CONFIG.copy()
    else:
        config = DEFAULT_CONFIG.copy()
        save_config()
    
    positions = {p['contract']: p for p in config.get('positions', [])}
    return config


def save_config():
    try:
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        logger.info("配置文件已保存")
    except Exception as e:
        logger.error(f"保存配置文件失败: {e}")


def calculate_profit(contract, current_price):
    if contract not in positions:
        return None
    
    pos = positions[contract]
    entry_price = pos['entry_price']
    quantity = pos['quantity']
    direction = pos['direction']
    
    if direction == 'long':
        profit = (current_price - entry_price) * quantity
    else:
        profit = (entry_price - current_price) * quantity
    
    return profit


class GateWebSocketApp(WebSocketApp):
    def __init__(self, url, api_key, api_secret, **kwargs):
        super(GateWebSocketApp, self).__init__(url, **kwargs)
        self._api_key = api_key
        self._api_secret = api_secret

    def _send_ping(self):
        while not event.wait(10):
            self.last_ping_tm = time.time()
            if self.sock:
                try:
                    self.sock.ping()
                except Exception as ex:
                    logger.warning("send_ping routine terminated: {}".format(ex))
                    break
                try:
                    self._request("futures.ping", auth_required=False)
                except Exception as e:
                    raise e

    def _request(self, channel, event=None, payload=None, auth_required=True):
        current_time = int(time.time())
        data = {
            "time": current_time,
            "channel": channel,
            "event": event,
            "payload": payload,
        }
        if auth_required:
            message = 'channel=%s&event=%s&time=%d' % (channel, event, current_time)
            data['auth'] = {
                "method": "api_key",
                "KEY": self._api_key,
                "SIGN": self.get_sign(message),
            }
        data = json.dumps(data)
        self.send(data)

    def get_sign(self, message):
        h = hmac.new(self._api_secret.encode("utf8"), message.encode("utf8"), hashlib.sha512)
        return h.hexdigest()

    def subscribe(self, channel, payload=None, auth_required=True):
        self._request(channel, "subscribe", payload, auth_required)

    def unsubscribe(self, channel, payload=None, auth_required=True):
        self._request(channel, "unsubscribe", payload, auth_required)


class ProfitMonitorUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Gate Profit Monitor")
        self.root.attributes('-topmost', True)
        self.root.overrideredirect(True)
        
        self.transparency = config.get('transparency', 90) / 100.0
        self.root.attributes('-alpha', self.transparency)
        
        self.label = tk.Label(root, text="", font=font.Font(family='Arial', size=12), bg='#1a1a1a', fg='white')
        self.label.pack(padx=10, pady=5)
        
        self.root.bind('<Control-g>', self.toggle_visibility)
        self.root.bind('<Escape>', self.close_app)
        
        self.visible = True
        
        self.update_ui()

    def update_ui(self):
        items = []
        total_profit = 0
        
        for contract in positions:
            if contract in ticker_data:
                price = ticker_data[contract]
                profit = calculate_profit(contract, price)
                
                if profit is not None:
                    pos = positions[contract]
                    direction = 'L' if pos['direction'] == 'long' else 'S'
                    
                    if profit >= 0:
                        profit_color = '#00ff00'
                    else:
                        profit_color = '#ff0000'
                    
                    profit_str = f"{profit:.2f}"
                    items.append(f"{contract} {price:.2f} {direction} {profit_str}")
                    total_profit += profit
        
        if items:
            total_color = '#00ff00' if total_profit >= 0 else '#ff0000'
            total_str = f"Total: {total_profit:.2f} USDT"
            items.append(total_str)
            
            text = " | ".join(items)
            
            parts = []
            for item in items[:-1]:
                if 'Total:' not in item:
                    parts.append(item)
            
            display_text = " | ".join(parts) + " | " + total_str
        else:
            display_text = "等待数据..."
        
        self.label.config(text=display_text)
        self.root.geometry(f"{self.label.winfo_reqwidth() + 20}x{self.label.winfo_reqheight() + 10}")
        
        self.root.after(1000, self.update_ui)

    def toggle_visibility(self, event=None):
        self.visible = not self.visible
        if self.visible:
            self.root.deiconify()
        else:
            self.root.withdraw()

    def close_app(self, event=None):
        save_config()
        event.set()
        self.root.destroy()


def on_message(ws, message):
    try:
        data = json.loads(message)
        res = data.get('result')
        if res and isinstance(res, list) and len(res) > 0:
            for item in res:
                ticker_data[item['contract']] = float(item['last'])
    except Exception as e:
        logger.error(f"处理消息失败: {e}")


def on_open(ws):
    logger.info('websocket connected')
    symbol_list = list(positions.keys())
    if symbol_list:
        ws.subscribe("futures.tickers", symbol_list, False)


def start_websocket():
    api_key = config.get('api_key', '')
    api_secret = config.get('api_secret', '')
    
    custom_headers = {
        "X-Gate-Size-Decimal": "1"
    }
    
    app = GateWebSocketApp(
        "wss://fx-ws.gateio.ws/v4/ws/usdt",
        api_key,
        api_secret,
        on_open=on_open,
        on_message=on_message,
        header=custom_headers
    )
    
    app.run_forever(ping_interval=5)


if __name__ == "__main__":
    load_config()
    
    root = tk.Tk()
    ui = ProfitMonitorUI(root)
    
    ws_thread = threading.Thread(target=start_websocket, daemon=True)
    ws_thread.start()
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        save_config()
        event.set()