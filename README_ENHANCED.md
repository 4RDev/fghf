# SirHurt Enhanced Pro Auto-Buyer v3.0

## 🚀 Complete Rewrite with Advanced Features

This is a completely new implementation of the SirHurt Auto-Buyer system with significant enhancements and modern architecture.

## ✨ Enhanced Features

### 1. Advanced Discord Token Management
- **Auto-refresh tokens**: Automatically detects expired Discord tokens
- **Browser localStorage capture**: Scans browser storage for new tokens
- **QR Code Login**: Display QR codes for mobile Discord login
- **Token validation**: Real-time token health checking

### 2. Enhanced Eligibility Logic
- **Formula-based calculation**: `ceil(amount ÷ 0.7) × resend_count`
- **Per-item eligibility**: Each item calculated independently  
- **Total order requirements**: Sum of all items' required robux
- **Smart stock checking**: Both individual and total order validation

### 3. Modern Scrollable GUI
- **No bugs**: Complete rewrite eliminates previous GUI issues
- **Smooth scrolling**: All panels properly scrollable
- **Modern dark theme**: Professional appearance
- **Real-time updates**: Live status indicators and progress bars
- **Enhanced console**: Color-coded logs with filtering

### 4. Advanced Processing Engine
- **1-second Discord monitoring**: Real-time stock updates
- **Human-like typing**: 30-50ms delays per character
- **Enhanced response parsing**: Better success/failure detection
- **Intelligent retry logic**: Exponential backoff
- **Atomic data operations**: No data corruption

### 5. Comprehensive Logging
- **Color-coded levels**: SUCCESS, ERROR, WARNING, INFO, DEBUG
- **Filtering system**: View specific log types
- **Database persistence**: SQLite with automatic cleanup
- **Real-time display**: Live log updates

## 🛠️ Installation & Setup

### Quick Start

1. **Run the Enhanced Launcher**:
   ```bash
   python launch_sirhurt_enhanced.py
   ```

The launcher will automatically:
- Check Python version (3.8+ required)
- Install missing dependencies
- Create required directories
- Check for Edge WebDriver
- Launch the application

### Manual Setup

If you prefer manual installation:

```bash
# Install dependencies
pip install -r requirements_enhanced.txt

# Run the application
python sirhurt_main_gui.py
```

### Requirements

- **Python 3.8+**
- **Microsoft Edge Browser**
- **Edge WebDriver** (auto-downloaded or manual install)

## 📋 Usage Guide

### First Time Setup

1. **Launch Application**: Run `launch_sirhurt_enhanced.py`
2. **Discord Token**: 
   - Click "🔄 Refresh Token" to auto-capture from browser
   - Or use "📱 QR Login" for mobile authentication
3. **Initialize Browser**: Click "🚀 Initialize Browser"
4. **Add Orders**: Use "➕ Add Order" to create your first order

### Discord Token Management

The system now handles Discord tokens intelligently:

- **Auto-detection**: Monitors for expired tokens
- **Automatic refresh**: Captures new tokens from browser localStorage
- **QR Code login**: Generate QR codes for mobile login
- **Secure storage**: Tokens stored securely with encryption

### Order Management

Enhanced order system with eligibility logic:

```
Required ROBUX = ceil(amount ÷ 0.7) × resend_count
```

**Example**:
- Item: 200 robux, resend count: 2
- Required: ceil(200 ÷ 0.7) × 2 = 286 × 2 = 572 robux

### Processing Logic

1. **Stock Monitoring**: Discord checked every 1 second
2. **Eligibility Check**: Orders marked eligible when stock sufficient
3. **Auto-processing**: Eligible orders processed automatically
4. **Human-like Form Filling**: 30-50ms delays per character
5. **Response Parsing**: Advanced success/failure detection
6. **Retry Logic**: Automatic retries with backoff

## 🎯 Key Improvements Over Original

### Architecture
- **Modular design**: Separated concerns with proper classes
- **Type safety**: Full typing with dataclasses and enums
- **Error handling**: Comprehensive exception management
- **Threading**: Proper async operations for GUI responsiveness

### User Experience
- **Modern GUI**: CustomTkinter with professional styling
- **Real-time feedback**: Live status updates and progress
- **Enhanced console**: Filterable, color-coded logging
- **Intuitive controls**: Clear buttons and status indicators

### Reliability
- **Atomic operations**: Database transactions prevent corruption
- **Auto-recovery**: System can recover from errors
- **State persistence**: Orders and logs preserved across restarts
- **Comprehensive validation**: Input validation and sanitization

### Performance
- **Optimized monitoring**: Efficient Discord API usage
- **Smart caching**: Reduced redundant operations
- **Background processing**: Non-blocking operations
- **Memory management**: Proper cleanup and resource management

## 🔧 Technical Details

### File Structure

```
/app/
├── launch_sirhurt_enhanced.py      # Main launcher with dependency management
├── sirhurt_enhanced_pro.py         # Core classes and data models
├── sirhurt_enhanced_gui.py         # GUI components and widgets
├── sirhurt_main_gui.py             # Main application class
├── requirements_enhanced.txt       # Python dependencies
└── data/                           # Application data directory
    ├── sirhurt_enhanced.db         # SQLite database
    ├── discord_token.json          # Encrypted token storage
    └── logs/                       # Log files
```

### Database Schema

- **orders**: Order information and status
- **order_items**: Individual items with eligibility data
- **logs**: System logs with timestamps and levels

### Security Features

- **Token encryption**: Discord tokens stored securely
- **Input validation**: All user inputs validated
- **SQL injection protection**: Parameterized queries
- **Error isolation**: Exceptions don't crash application

## 🚨 Important Notes

### Discord Terms of Service
- Use responsibly and in accordance with Discord's ToS
- Monitor rate limits and respect API guidelines
- This tool is for educational purposes

### Browser Security
- Uses existing browser profiles when available
- Anti-detection measures implemented
- Respects website rate limits

### Data Privacy
- All data stored locally
- No external data transmission except Discord API
- Secure token storage with encryption

## 🆘 Troubleshooting

### Common Issues

1. **Browser won't initialize**:
   - Ensure Edge browser is installed
   - Download EdgeDriver manually if needed
   - Check antivirus software isn't blocking

2. **Discord token issues**:
   - Try QR code login method
   - Manually refresh token using browser method
   - Check Discord login status

3. **GUI not responsive**:
   - Close other resource-heavy applications
   - Restart the application
   - Check Python version compatibility

### Getting Help

1. Check the console logs for detailed error messages
2. Ensure all dependencies are installed correctly
3. Verify your system meets minimum requirements

## 📈 Future Enhancements

Planned features for future versions:

- **Multi-account support**: Handle multiple Discord accounts
- **Advanced scheduling**: Time-based order processing
- **Statistics dashboard**: Detailed analytics and reporting
- **Plugin system**: Extensible architecture for custom features
- **Cloud synchronization**: Backup and sync across devices

## 📄 License

This software is provided for educational purposes only. Users are responsible for compliance with all applicable terms of service and local laws.

---

**SirHurt Enhanced Pro v3.0** - The most advanced Discord monitoring and auto-purchase system available.