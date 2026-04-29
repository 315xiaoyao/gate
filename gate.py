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
    from tkinter import font, ttk, messagebox
except ImportError:
    print("需要安装tkinter")
    sys.exit(1)

try:
    import keyboard
    HAS_KEYBOARD = True
except ImportError:
    HAS_KEYBOARD = False
    print("提示: 安装keyboard库可支持全局老板键: pip install keyboard")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

event = threading.Event()
ticker_data = {}
positions = {}
config = {}
config_file = 'config.json'
main_ui = None

DEFAULT_CONFIG = {
    "api_key": "YOUR_API_KEY",
    "api_secret": "YOUR_API_SECRET",
    "transparency": 95,
    "window_x": 100,
    "window_y": 100,
    "positions": []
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


class ConfigDialog:
    def __init__(self, parent):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("配置")
        self.dialog.geometry("520x420")
        self.dialog.configure(bg='#f5f5f5')
        self.dialog.attributes('-topmost', True)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.create_widgets()
        
    def create_widgets(self):
        style = ttk.Style()
        style.configure('Custom.TFrame', background='#f5f5f5')
        style.configure('Custom.TLabel', background='#f5f5f5', font=('Microsoft YaHei UI', 10))
        style.configure('Custom.TButton', font=('Microsoft YaHei UI', 9))
        
        main_frame = ttk.Frame(self.dialog, padding=15, style='Custom.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="透明度 (0-100):", style='Custom.TLabel').grid(row=0, column=0, sticky=tk.W, pady=8)
        self.transparency_var = tk.StringVar(value=str(config.get('transparency', 95)))
        ttk.Entry(main_frame, textvariable=self.transparency_var, width=15, font=('Microsoft YaHei UI', 10)).grid(row=0, column=1, sticky=tk.W, pady=8)
        
        ttk.Label(main_frame, text="API Key:", style='Custom.TLabel').grid(row=1, column=0, sticky=tk.W, pady=8)
        self.api_key_var = tk.StringVar(value=config.get('api_key', ''))
        ttk.Entry(main_frame, textvariable=self.api_key_var, width=45, font=('Microsoft YaHei UI', 10)).grid(row=1, column=1, sticky=tk.W, pady=8)
        
        ttk.Label(main_frame, text="API Secret:", style='Custom.TLabel').grid(row=2, column=0, sticky=tk.W, pady=8)
        self.api_secret_var = tk.StringVar(value=config.get('api_secret', ''))
        ttk.Entry(main_frame, textvariable=self.api_secret_var, width=45, font=('Microsoft YaHei UI', 10)).grid(row=2, column=1, sticky=tk.W, pady=8)
        
        ttk.Label(main_frame, text="持仓配置:", style='Custom.TLabel').grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(20, 8))
        
        columns = ('contract', 'entry_price', 'quantity', 'direction')
        self.tree = ttk.Treeview(main_frame, columns=columns, show='headings', height=8, font=('Microsoft YaHei UI', 9))
        self.tree.heading('contract', text='合约')
        self.tree.heading('entry_price', text='开仓价')
        self.tree.heading('quantity', text='数量')
        self.tree.heading('direction', text='方向')
        self.tree.column('contract', width=120)
        self.tree.column('entry_price', width=100)
        self.tree.column('quantity', width=80)
        self.tree.column('direction', width=60)
        self.tree.grid(row=4, column=0, columnspan=2, pady=5, sticky=tk.EW)
        
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=4, column=2, sticky=tk.NS)
        
        self.load_positions()
        
        btn_frame = ttk.Frame(main_frame, style='Custom.TFrame')
        btn_frame.grid(row=5, column=0, columnspan=2, pady=10)
        
        ttk.Button(btn_frame, text="添加", command=self.add_position, style='Custom.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="编辑", command=self.edit_position, style='Custom.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除", command=self.delete_position, style='Custom.TButton').pack(side=tk.LEFT, padx=5)
        
        save_btn = ttk.Button(main_frame, text="保存并关闭", command=self.save_and_close, style='Custom.TButton')
        save_btn.grid(row=6, column=0, columnspan=2, pady=20)
        
        main_frame.columnconfigure(1, weight=1)
        
    def load_positions(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for pos in config.get('positions', []):
            self.tree.insert('', tk.END, values=(
                pos.get('contract', ''),
                pos.get('entry_price', 0),
                pos.get('quantity', 0),
                pos.get('direction', 'long')
            ))
    
    def add_position(self):
        self.show_position_dialog()
    
    def edit_position(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要编辑的持仓")
            return
        item = self.tree.item(selected[0])
        self.show_position_dialog(item['values'])
    
    def delete_position(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要删除的持仓")
            return
        if messagebox.askyesno("确认", "确定要删除这个持仓吗？"):
            self.tree.delete(selected[0])
    
    def show_position_dialog(self, values=None):
        dialog = tk.Toplevel(self.dialog)
        dialog.title("添加持仓" if values is None else "编辑持仓")
        dialog.geometry("320x200")
        dialog.configure(bg='#f5f5f5')
        dialog.attributes('-topmost', True)
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        frame = ttk.Frame(dialog, padding=15, style='Custom.TFrame')
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="合约 (如 ETH_USDT):", style='Custom.TLabel').grid(row=0, column=0, sticky=tk.W, pady=6)
        contract_var = tk.StringVar(value=values[0] if values else '')
        ttk.Entry(frame, textvariable=contract_var, font=('Microsoft YaHei UI', 10)).grid(row=0, column=1, pady=6)
        
        ttk.Label(frame, text="开仓价格:", style='Custom.TLabel').grid(row=1, column=0, sticky=tk.W, pady=6)
        entry_price_var = tk.StringVar(value=values[1] if values else '0')
        ttk.Entry(frame, textvariable=entry_price_var, font=('Microsoft YaHei UI', 10)).grid(row=1, column=1, pady=6)
        
        ttk.Label(frame, text="数量:", style='Custom.TLabel').grid(row=2, column=0, sticky=tk.W, pady=6)
        quantity_var = tk.StringVar(value=values[2] if values else '0')
        ttk.Entry(frame, textvariable=quantity_var, font=('Microsoft YaHei UI', 10)).grid(row=2, column=1, pady=6)
        
        ttk.Label(frame, text="方向:", style='Custom.TLabel').grid(row=3, column=0, sticky=tk.W, pady=6)
        direction_var = tk.StringVar(value=values[3] if values else 'long')
        ttk.Combobox(frame, textvariable=direction_var, values=['long', 'short'], state='readonly', width=18, font=('Microsoft YaHei UI', 10)).grid(row=3, column=1, pady=6)
        
        def save():
            try:
                contract = contract_var.get().strip()
                entry_price = float(entry_price_var.get())
                quantity = float(quantity_var.get())
                direction = direction_var.get()
                
                if not contract:
                    messagebox.showwarning("提示", "请输入合约名称")
                    return
                
                if values:
                    selected = self.tree.selection()
                    self.tree.item(selected[0], values=(contract, entry_price, quantity, direction))
                else:
                    self.tree.insert('', tk.END, values=(contract, entry_price, quantity, direction))
                
                dialog.destroy()
            except ValueError:
                messagebox.showerror("错误", "请输入有效的数字")
        
        ttk.Button(frame, text="保存", command=save, style='Custom.TButton').grid(row=4, column=0, columnspan=2, pady=20)
    
    def save_and_close(self):
        try:
            config['transparency'] = int(self.transparency_var.get())
            config['api_key'] = self.api_key_var.get()
            config['api_secret'] = self.api_secret_var.get()
            
            config['positions'] = []
            for item in self.tree.get_children():
                values = self.tree.item(item)['values']
                config['positions'].append({
                    'contract': values[0],
                    'entry_price': float(values[1]),
                    'quantity': float(values[2]),
                    'direction': values[3]
                })
            
            global positions
            positions = {p['contract']: p for p in config['positions']}
            
            save_config()
            
            if main_ui:
                main_ui.update_transparency()
                main_ui.resubscribe()
            
            self.dialog.destroy()
            
        except ValueError:
            messagebox.showerror("错误", "请输入有效的数值")


class ProfitMonitorUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Gate Profit Monitor")
        
        self.root.attributes('-topmost', True)
        self.root.overrideredirect(True)
        
        self.transparency = config.get('transparency', 95) / 100.0
        self.root.attributes('-alpha', self.transparency)
        
        self.bg_color = '#2d2d2d'
        self.fg_color = '#ffffff'
        self.profit_color = '#4caf50'
        self.loss_color = '#f44336'
        
        self.frame = tk.Frame(root, bg=self.bg_color, padx=15, pady=8)
        self.frame.pack(fill=tk.BOTH, expand=True)
        
        self.label = tk.Label(
            self.frame, 
            text="启动中...", 
            font=('Microsoft YaHei UI', 11), 
            bg=self.bg_color, 
            fg=self.fg_color
        )
        self.label.pack()
        
        window_x = config.get('window_x', 100)
        window_y = config.get('window_y', 100)
        self.root.geometry(f"+{window_x}+{window_y}")
        
        self.root.bind('<Escape>', self.close_app)
        self.root.bind('<Button-1>', self.start_move)
        self.root.bind('<B1-Motion>', self.do_move)
        self.root.bind('<ButtonRelease-1>', self.stop_move)
        self.root.bind('<Double-Button-1>', self.show_config)
        self.root.bind('<Button-3>', self.show_menu)
        
        self.drag_start_x = 0
        self.drag_start_y = 0
        
        self.visible = True
        
        if HAS_KEYBOARD:
            keyboard.add_hotkey('ctrl+g', self.toggle_visibility)
        
        self.root.update()
        logger.info(f"窗口已创建，位置: ({window_x}, {window_y})")
        
        self.update_ui()

    def start_move(self, event):
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def do_move(self, event):
        x = self.root.winfo_x() + event.x - self.drag_start_x
        y = self.root.winfo_y() + event.y - self.drag_start_y
        self.root.geometry(f"+{x}+{y}")

    def stop_move(self, event):
        config['window_x'] = self.root.winfo_x()
        config['window_y'] = self.root.winfo_y()

    def show_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0, font=('Microsoft YaHei UI', 9))
        menu.add_command(label="⚙ 配置", command=self.show_config)
        menu.add_command(label="👁 隐藏 (Ctrl+G)", command=self.toggle_visibility)
        menu.add_separator()
        menu.add_command(label="✕ 退出", command=self.close_app)
        menu.post(event.x_root, event.y_root)

    def show_config(self, event=None):
        ConfigDialog(self.root)

    def update_transparency(self):
        self.transparency = config.get('transparency', 95) / 100.0
        self.root.attributes('-alpha', self.transparency)

    def resubscribe(self):
        pass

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
                    profit_str = f"{profit:+.2f}"
                    items.append((f"{contract} {price:.2f} {direction} {profit_str}", profit))
                    total_profit += profit
        
        if items:
            total_str = f"Total: {total_profit:+.2f} USDT"
            display_parts = [item[0] for item in items]
            display_text = "  |  ".join(display_parts) + "  |  " + total_str
            fg = self.profit_color if total_profit >= 0 else self.loss_color
        else:
            display_text = "等待数据... (双击配置)"
            fg = self.fg_color
        
        self.label.config(text=display_text, fg=fg)
        
        self.root.after(1000, self.update_ui)

    def toggle_visibility(self):
        self.visible = not self.visible
        if self.visible:
            self.root.deiconify()
            self.root.attributes('-topmost', True)
        else:
            self.root.withdraw()

    def close_app(self, event=None):
        config['window_x'] = self.root.winfo_x()
        config['window_y'] = self.root.winfo_y()
        save_config()
        event.set()
        if HAS_KEYBOARD:
            keyboard.unhook_all()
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
    main_ui = ProfitMonitorUI(root)
    
    ws_thread = threading.Thread(target=start_websocket, daemon=True)
    ws_thread.start()
    
    logger.info("UI已启动")
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        save_config()
        event.set()