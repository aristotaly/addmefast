# 💰 Investment & Trading Profit Tracker

A modern, user-friendly Python Tkinter application for tracking your investments and daily trading profits.

## Features

- **📊 Trade Tracking**: Record your buy and sell transactions
- **💵 Profit Calculation**: Automatic profit/loss calculation for each trade
- **📈 Daily Statistics**: Track your daily earnings at a glance
- **🎯 Win Rate Analysis**: Monitor your trading success rate
- **💾 Data Persistence**: Automatically saves your data to JSON
- **🎨 Modern UI**: Clean, professional interface with color-coded profit/loss

## Screenshots

The application features:
- Dashboard with key statistics (Total Trades, Total Profit, Today's Profit, Win Rate)
- Easy-to-use trade entry form
- Comprehensive trade history table with color-coded profits/losses
- Quick action buttons for data management

## Requirements

- Python 3.8 or higher
- Tkinter (included with Python)

## Installation

1. Clone or download this repository
2. Ensure Python 3.8+ is installed on your system

```bash
# Check Python version
python3 --version
```

## Usage

Run the application:

```bash
python3 investment_tracker.py
```

### Adding a Trade

1. Enter the asset name (e.g., BTC, AAPL, ETH)
2. Enter the buy price
3. Enter the sell price
4. Enter the quantity traded
5. Optionally modify the date
6. Click "Add Trade"

### Managing Trades

- **Delete Selected**: Select a trade in the table and click to delete
- **Clear All**: Remove all trade records
- **Generate Sample Data**: Create demo trades for testing
- **Save Data**: Manually save (auto-saves on each change)

## Data Storage

Trades are automatically saved to `trades_data.json` in the application directory. The data persists between sessions.

## Statistics Explained

| Statistic | Description |
|-----------|-------------|
| Total Trades | Number of recorded trades |
| Total Profit | Sum of all trade profits/losses |
| Today's Profit | Profit from trades dated today |
| Win Rate | Percentage of profitable trades |

## Color Coding

- **Green**: Profitable trades (positive returns)
- **Red**: Losing trades (negative returns)

## Tips for Best Results

1. **Record trades promptly**: Enter trades as soon as they complete
2. **Be consistent**: Use the same asset naming conventions
3. **Review regularly**: Check your win rate and adjust strategies
4. **Backup data**: Periodically copy `trades_data.json` for safekeeping

## License

This project is open source and available for personal and educational use.

## Contributing

Contributions are welcome! Feel free to submit issues and pull requests.

---

*Happy Trading! 📈*
