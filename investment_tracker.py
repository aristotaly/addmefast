#!/usr/bin/env python3
"""
Investment & Trading Profit Tracker
A modern Tkinter application to track your investments and daily profits.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import json
import os
from dataclasses import dataclass, asdict
from typing import List, Optional
import random


@dataclass
class Trade:
    """Represents a single trade entry."""
    id: int
    date: str
    asset: str
    buy_price: float
    sell_price: float
    quantity: float
    profit: float
    profit_percent: float


class InvestmentTracker:
    """Main application class for the Investment Tracker."""
    
    DATA_FILE = "trades_data.json"
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("💰 Investment & Trading Profit Tracker")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Data storage
        self.trades: List[Trade] = []
        self.next_id = 1
        
        # Configure styles
        self.setup_styles()
        
        # Create main UI
        self.create_widgets()
        
        # Load existing data
        self.load_data()
        
        # Update statistics
        self.update_statistics()
    
    def setup_styles(self):
        """Configure custom styles for the application."""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Colors
        self.colors = {
            'primary': '#2563eb',
            'success': '#16a34a',
            'danger': '#dc2626',
            'warning': '#ca8a04',
            'bg': '#f8fafc',
            'card': '#ffffff',
            'text': '#1e293b',
            'text_light': '#64748b',
            'border': '#e2e8f0'
        }
        
        # Configure root background
        self.root.configure(bg=self.colors['bg'])
        
        # Custom styles
        self.style.configure('Title.TLabel', 
                            font=('Segoe UI', 24, 'bold'),
                            foreground=self.colors['text'],
                            background=self.colors['bg'])
        
        self.style.configure('Subtitle.TLabel',
                            font=('Segoe UI', 10),
                            foreground=self.colors['text_light'],
                            background=self.colors['bg'])
        
        self.style.configure('Card.TFrame',
                            background=self.colors['card'])
        
        self.style.configure('Stat.TLabel',
                            font=('Segoe UI', 12),
                            foreground=self.colors['text_light'],
                            background=self.colors['card'])
        
        self.style.configure('StatValue.TLabel',
                            font=('Segoe UI', 20, 'bold'),
                            foreground=self.colors['text'],
                            background=self.colors['card'])
        
        self.style.configure('Profit.TLabel',
                            font=('Segoe UI', 20, 'bold'),
                            foreground=self.colors['success'],
                            background=self.colors['card'])
        
        self.style.configure('Loss.TLabel',
                            font=('Segoe UI', 20, 'bold'),
                            foreground=self.colors['danger'],
                            background=self.colors['card'])
        
        self.style.configure('Primary.TButton',
                            font=('Segoe UI', 10, 'bold'),
                            padding=(20, 10))
        
        self.style.configure('Treeview',
                            font=('Segoe UI', 10),
                            rowheight=30)
        
        self.style.configure('Treeview.Heading',
                            font=('Segoe UI', 10, 'bold'))
    
    def create_widgets(self):
        """Create all UI widgets."""
        # Main container
        main_container = ttk.Frame(self.root, padding=20)
        main_container.pack(fill=tk.BOTH, expand=True)
        main_container.configure(style='Card.TFrame')
        
        # Header
        self.create_header(main_container)
        
        # Statistics cards
        self.create_statistics_section(main_container)
        
        # Input form
        self.create_input_form(main_container)
        
        # Trades table
        self.create_trades_table(main_container)
        
        # Action buttons
        self.create_action_buttons(main_container)
    
    def create_header(self, parent):
        """Create the header section."""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        
        title = ttk.Label(header_frame, 
                         text="💰 Investment & Trading Tracker",
                         style='Title.TLabel')
        title.pack(side=tk.LEFT)
        
        subtitle = ttk.Label(header_frame,
                            text="Track your investments and maximize your profits",
                            style='Subtitle.TLabel')
        subtitle.pack(side=tk.LEFT, padx=(20, 0), pady=(10, 0))
        
        # Current date/time
        self.time_label = ttk.Label(header_frame,
                                   text=datetime.now().strftime("%B %d, %Y"),
                                   style='Subtitle.TLabel')
        self.time_label.pack(side=tk.RIGHT, pady=(10, 0))
    
    def create_statistics_section(self, parent):
        """Create the statistics cards section."""
        stats_frame = ttk.Frame(parent)
        stats_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Configure grid columns to be equal width
        for i in range(4):
            stats_frame.columnconfigure(i, weight=1)
        
        # Total Investment Card
        self.create_stat_card(stats_frame, 0, "📊 Total Trades", "total_trades", "0")
        
        # Total Profit Card
        self.create_stat_card(stats_frame, 1, "💵 Total Profit", "total_profit", "$0.00")
        
        # Today's Profit Card
        self.create_stat_card(stats_frame, 2, "📈 Today's Profit", "today_profit", "$0.00")
        
        # Win Rate Card
        self.create_stat_card(stats_frame, 3, "🎯 Win Rate", "win_rate", "0%")
    
    def create_stat_card(self, parent, col, title, var_name, default_value):
        """Create a single statistics card."""
        card = ttk.Frame(parent, style='Card.TFrame', padding=15)
        card.grid(row=0, column=col, padx=5, sticky='nsew')
        
        # Add border effect
        card_inner = tk.Frame(card, bg=self.colors['card'], 
                             highlightbackground=self.colors['border'],
                             highlightthickness=1)
        card_inner.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        title_label = ttk.Label(card_inner, text=title, style='Stat.TLabel')
        title_label.pack(anchor='w', padx=10, pady=(10, 5))
        
        value_label = ttk.Label(card_inner, text=default_value, style='StatValue.TLabel')
        value_label.pack(anchor='w', padx=10, pady=(0, 10))
        
        # Store reference
        setattr(self, f"{var_name}_label", value_label)
    
    def create_input_form(self, parent):
        """Create the trade input form."""
        form_frame = tk.Frame(parent, bg=self.colors['card'],
                             highlightbackground=self.colors['border'],
                             highlightthickness=1)
        form_frame.pack(fill=tk.X, pady=(0, 20))
        
        form_inner = ttk.Frame(form_frame, padding=15)
        form_inner.pack(fill=tk.X)
        
        form_title = ttk.Label(form_inner, text="➕ Add New Trade",
                              font=('Segoe UI', 14, 'bold'))
        form_title.pack(anchor='w', pady=(0, 15))
        
        # Input fields container
        fields_frame = ttk.Frame(form_inner)
        fields_frame.pack(fill=tk.X)
        
        # Configure columns
        for i in range(6):
            fields_frame.columnconfigure(i, weight=1)
        
        # Asset Name
        ttk.Label(fields_frame, text="Asset Name").grid(row=0, column=0, sticky='w', padx=5)
        self.asset_entry = ttk.Entry(fields_frame, font=('Segoe UI', 10))
        self.asset_entry.grid(row=1, column=0, sticky='ew', padx=5, pady=(5, 0))
        
        # Buy Price
        ttk.Label(fields_frame, text="Buy Price ($)").grid(row=0, column=1, sticky='w', padx=5)
        self.buy_price_entry = ttk.Entry(fields_frame, font=('Segoe UI', 10))
        self.buy_price_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=(5, 0))
        
        # Sell Price
        ttk.Label(fields_frame, text="Sell Price ($)").grid(row=0, column=2, sticky='w', padx=5)
        self.sell_price_entry = ttk.Entry(fields_frame, font=('Segoe UI', 10))
        self.sell_price_entry.grid(row=1, column=2, sticky='ew', padx=5, pady=(5, 0))
        
        # Quantity
        ttk.Label(fields_frame, text="Quantity").grid(row=0, column=3, sticky='w', padx=5)
        self.quantity_entry = ttk.Entry(fields_frame, font=('Segoe UI', 10))
        self.quantity_entry.grid(row=1, column=3, sticky='ew', padx=5, pady=(5, 0))
        
        # Date
        ttk.Label(fields_frame, text="Date").grid(row=0, column=4, sticky='w', padx=5)
        self.date_entry = ttk.Entry(fields_frame, font=('Segoe UI', 10))
        self.date_entry.grid(row=1, column=4, sticky='ew', padx=5, pady=(5, 0))
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        # Add Button
        add_btn = ttk.Button(fields_frame, text="Add Trade", 
                            command=self.add_trade, style='Primary.TButton')
        add_btn.grid(row=1, column=5, sticky='ew', padx=5, pady=(5, 0))
    
    def create_trades_table(self, parent):
        """Create the trades table."""
        table_frame = tk.Frame(parent, bg=self.colors['card'],
                              highlightbackground=self.colors['border'],
                              highlightthickness=1)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        table_inner = ttk.Frame(table_frame, padding=15)
        table_inner.pack(fill=tk.BOTH, expand=True)
        
        table_title = ttk.Label(table_inner, text="📋 Trade History",
                               font=('Segoe UI', 14, 'bold'))
        table_title.pack(anchor='w', pady=(0, 15))
        
        # Create treeview with scrollbar
        tree_frame = ttk.Frame(table_inner)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Treeview
        columns = ('id', 'date', 'asset', 'buy_price', 'sell_price', 
                  'quantity', 'profit', 'profit_percent')
        
        self.tree = ttk.Treeview(tree_frame, columns=columns, 
                                show='headings', yscrollcommand=scrollbar.set)
        
        # Configure scrollbar
        scrollbar.config(command=self.tree.yview)
        
        # Define headings
        self.tree.heading('id', text='ID')
        self.tree.heading('date', text='Date')
        self.tree.heading('asset', text='Asset')
        self.tree.heading('buy_price', text='Buy Price')
        self.tree.heading('sell_price', text='Sell Price')
        self.tree.heading('quantity', text='Quantity')
        self.tree.heading('profit', text='Profit')
        self.tree.heading('profit_percent', text='Profit %')
        
        # Define column widths
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('date', width=100, anchor='center')
        self.tree.column('asset', width=120, anchor='center')
        self.tree.column('buy_price', width=100, anchor='center')
        self.tree.column('sell_price', width=100, anchor='center')
        self.tree.column('quantity', width=80, anchor='center')
        self.tree.column('profit', width=100, anchor='center')
        self.tree.column('profit_percent', width=80, anchor='center')
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Configure row tags for profit/loss colors
        self.tree.tag_configure('profit', foreground=self.colors['success'])
        self.tree.tag_configure('loss', foreground=self.colors['danger'])
    
    def create_action_buttons(self, parent):
        """Create action buttons."""
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X)
        
        # Delete selected
        delete_btn = ttk.Button(btn_frame, text="🗑️ Delete Selected",
                               command=self.delete_selected)
        delete_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Clear all
        clear_btn = ttk.Button(btn_frame, text="🧹 Clear All",
                              command=self.clear_all)
        clear_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Generate sample data
        sample_btn = ttk.Button(btn_frame, text="📊 Generate Sample Data",
                               command=self.generate_sample_data)
        sample_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Export
        export_btn = ttk.Button(btn_frame, text="💾 Save Data",
                               command=self.save_data)
        export_btn.pack(side=tk.RIGHT)
    
    def add_trade(self):
        """Add a new trade entry."""
        try:
            asset = self.asset_entry.get().strip()
            buy_price = float(self.buy_price_entry.get())
            sell_price = float(self.sell_price_entry.get())
            quantity = float(self.quantity_entry.get())
            date = self.date_entry.get().strip()
            
            if not asset:
                messagebox.showwarning("Warning", "Please enter an asset name.")
                return
            
            # Calculate profit
            profit = (sell_price - buy_price) * quantity
            profit_percent = ((sell_price - buy_price) / buy_price) * 100
            
            # Create trade object
            trade = Trade(
                id=self.next_id,
                date=date,
                asset=asset,
                buy_price=buy_price,
                sell_price=sell_price,
                quantity=quantity,
                profit=profit,
                profit_percent=profit_percent
            )
            
            self.trades.append(trade)
            self.next_id += 1
            
            # Add to treeview
            self.add_trade_to_tree(trade)
            
            # Clear inputs
            self.clear_inputs()
            
            # Update statistics
            self.update_statistics()
            
            # Auto-save
            self.save_data()
            
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numeric values for prices and quantity.")
    
    def add_trade_to_tree(self, trade: Trade):
        """Add a trade to the treeview."""
        tag = 'profit' if trade.profit >= 0 else 'loss'
        profit_str = f"${trade.profit:,.2f}" if trade.profit >= 0 else f"-${abs(trade.profit):,.2f}"
        
        self.tree.insert('', 'end', values=(
            trade.id,
            trade.date,
            trade.asset,
            f"${trade.buy_price:,.2f}",
            f"${trade.sell_price:,.2f}",
            f"{trade.quantity:,.2f}",
            profit_str,
            f"{trade.profit_percent:+.2f}%"
        ), tags=(tag,))
    
    def clear_inputs(self):
        """Clear all input fields."""
        self.asset_entry.delete(0, tk.END)
        self.buy_price_entry.delete(0, tk.END)
        self.sell_price_entry.delete(0, tk.END)
        self.quantity_entry.delete(0, tk.END)
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
    
    def delete_selected(self):
        """Delete the selected trade."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a trade to delete.")
            return
        
        for item in selected:
            values = self.tree.item(item)['values']
            trade_id = values[0]
            
            # Remove from list
            self.trades = [t for t in self.trades if t.id != trade_id]
            
            # Remove from tree
            self.tree.delete(item)
        
        self.update_statistics()
        self.save_data()
    
    def clear_all(self):
        """Clear all trades."""
        if messagebox.askyesno("Confirm", "Are you sure you want to delete all trades?"):
            self.trades = []
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.update_statistics()
            self.save_data()
    
    def generate_sample_data(self):
        """Generate sample trade data for demonstration."""
        assets = ['BTC', 'ETH', 'AAPL', 'GOOGL', 'TSLA', 'AMZN', 'MSFT', 'NVDA']
        
        for i in range(10):
            date = (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d")
            asset = random.choice(assets)
            buy_price = random.uniform(50, 500)
            sell_price = buy_price * random.uniform(0.9, 1.2)
            quantity = random.uniform(1, 100)
            
            profit = (sell_price - buy_price) * quantity
            profit_percent = ((sell_price - buy_price) / buy_price) * 100
            
            trade = Trade(
                id=self.next_id,
                date=date,
                asset=asset,
                buy_price=round(buy_price, 2),
                sell_price=round(sell_price, 2),
                quantity=round(quantity, 2),
                profit=round(profit, 2),
                profit_percent=round(profit_percent, 2)
            )
            
            self.trades.append(trade)
            self.next_id += 1
            self.add_trade_to_tree(trade)
        
        self.update_statistics()
        self.save_data()
        messagebox.showinfo("Success", "Generated 10 sample trades!")
    
    def update_statistics(self):
        """Update the statistics cards."""
        total_trades = len(self.trades)
        total_profit = sum(t.profit for t in self.trades)
        
        # Today's profit
        today = datetime.now().strftime("%Y-%m-%d")
        today_profit = sum(t.profit for t in self.trades if t.date == today)
        
        # Win rate
        profitable_trades = len([t for t in self.trades if t.profit > 0])
        win_rate = (profitable_trades / total_trades * 100) if total_trades > 0 else 0
        
        # Update labels
        self.total_trades_label.config(text=str(total_trades))
        
        # Total profit with color
        if total_profit >= 0:
            self.total_profit_label.config(text=f"${total_profit:,.2f}", style='Profit.TLabel')
        else:
            self.total_profit_label.config(text=f"-${abs(total_profit):,.2f}", style='Loss.TLabel')
        
        # Today's profit with color
        if today_profit >= 0:
            self.today_profit_label.config(text=f"${today_profit:,.2f}", style='Profit.TLabel')
        else:
            self.today_profit_label.config(text=f"-${abs(today_profit):,.2f}", style='Loss.TLabel')
        
        self.win_rate_label.config(text=f"{win_rate:.1f}%")
    
    def save_data(self):
        """Save trades to JSON file."""
        data = {
            'next_id': self.next_id,
            'trades': [asdict(t) for t in self.trades]
        }
        
        try:
            with open(self.DATA_FILE, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save data: {e}")
    
    def load_data(self):
        """Load trades from JSON file."""
        if not os.path.exists(self.DATA_FILE):
            return
        
        try:
            with open(self.DATA_FILE, 'r') as f:
                data = json.load(f)
            
            self.next_id = data.get('next_id', 1)
            
            for trade_data in data.get('trades', []):
                trade = Trade(**trade_data)
                self.trades.append(trade)
                self.add_trade_to_tree(trade)
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load data: {e}")


def main():
    """Main entry point."""
    root = tk.Tk()
    
    # Center window on screen
    window_width = 900
    window_height = 700
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    app = InvestmentTracker(root)
    root.mainloop()


if __name__ == "__main__":
    main()
