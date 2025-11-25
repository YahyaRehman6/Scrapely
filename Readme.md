# Scrapely - Anti-Bot Browser Automation Service

![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.7+-blue.svg)
![Docker](https://img.shields.io/badge/docker-ready-brightgreen.svg)

**Scrapely** is a powerful, browser automation service built on Botasaurus that bypasses CAPTCHAs and anti-bot detection mechanisms. No more expensive third-party CAPTCHA solving services - deploy your own automation server and control it through our Python client.

## 🌟 Why Scrapely?

Traditional web automation tools like Selenium are easily detected by modern anti-bot systems. Third-party CAPTCHA solving services can cost $50-200 per month. Scrapely solves both problems:

- **✅ Completely Free** - No subscription fees or API costs
- **🛡️ Anti-Bot Bypass** - Built on Botasaurus to naturally evade detection
- **🔒 Self-Hosted** - Full control over your automation infrastructure  
- **⚡ WebSocket Architecture** - Real-time, efficient communication
- **🐳 Docker Ready** - Deploy anywhere in minutes
- **📦 Python Client** - Clean API via [scrapely-client](https://pypi.org/project/scrapely-client/)
- **🔄 Batch Operations** - Execute multiple actions efficiently

## 🎯 Perfect For

- **Web Scraping** - Collect data from protected websites without interruption
- **Automated Testing** - Test applications behind anti-bot protection
- **E-commerce Monitoring** - Track prices and inventory across multiple sites
- **Research & Data Collection** - Gather public data at scale
- **Form Automation** - Automate repetitive data entry tasks
- **Social Media Analysis** - Extract insights from social platforms

## 🚀 Quick Start

### Step 1: Clone the Repository

```bash
git clone https://github.com/YahyaRehman6/scrapely.git
cd scrapely
```

### Step 2: Run with Docker

```bash
# Build and run using Docker
docker build -t scrapely .
docker run -d \
  --name scrapely-server \
  -p 5050:5050 \
  -v scrapely_logs:/app/logs \
  --restart unless-stopped \
  scrapely
```

### Step 3: Install the Python Client

```bash
pip install scrapely-client
```

### Step 4: Start Automating

```python
from scrapely import Scrapely

# Connect to your local Scrapely server
with Scrapely("ws://localhost:5050/connect") as browser:
    # Navigate to any website
    browser.goto("https://example.com")
    
    # Find and interact with elements
    search_box = browser.find("#search-input")
    search_box.type("web automation")
    
    # Click buttons
    browser.click("#search-button")
    
    # Extract data
    results = browser.find_all(".search-result")
    for result in results:
        title = result.get_text()
        link = result.get_attr("href")
        print(f"{title}: {link}")
```

That's it! Your own anti-bot automation service is running.

## 📦 Installation Methods

### Method 1: Docker (Recommended)

The fastest way to get Scrapely running:

```bash
# Clone the repository
git clone https://github.com/YahyaRehman6/scrapely.git
cd scrapely

# Build the Docker image
docker build -t scrapely .

# Run the container
docker run -d \
  --name scrapely-server \
  -p 5050:5050 \
  -v $(pwd)/logs:/app/logs \
  --restart unless-stopped \
  scrapely
```

**Verify it's running:**

```bash
docker logs scrapely-server
```

You should see: `WebSocket connection accepted`

### Method 2: Manual Installation

For development or customization:

```bash
# Clone the repository
git clone https://github.com/YahyaRehman6/scrapely.git
cd scrapely

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the service
uvicorn app.main:app --host 0.0.0.0 --port 5050 --reload
```

## 🎮 Using the Python Client

### Installation

```bash
pip install scrapely-client
```

### Basic Usage

```python
from scrapely import Scrapely

# Connect to your Scrapely server
with Scrapely("ws://localhost:5050/connect") as browser:
    # Navigate to a website
    browser.goto("https://news.ycombinator.com")
    
    # Find all story titles
    stories = browser.find_all(".titleline > a")
    
    # Extract data
    for story in stories:
        title = story.get_text()
        url = story.get_attr("href")
        print(f"📰 {title}")
        print(f"   🔗 {url}\n")
```

### Advanced Example: E-commerce Scraping

```python
from scrapely import Scrapely
import json

with Scrapely("ws://localhost:5050/connect") as browser:
    # Navigate to product page
    browser.goto("https://shop.example.com/laptops")
    
    # Wait for products to load
    browser.scroll_to(".product-list")
    
    # Extract product information
    products = []
    product_cards = browser.find_all(".product-card")
    
    for card in product_cards:
        product = {
            "name": card.find(".product-name").get_text(),
            "price": card.find(".price").get_text(),
            "rating": card.find(".rating").get_attr("data-rating"),
            "image": card.find("img").get_attr("src"),
            "url": card.find("a").get_attr("href")
        }
        products.append(product)
    
    # Save results
    with open("products.json", "w") as f:
        json.dump(products, f, indent=2)
    
    print(f"✅ Scraped {len(products)} products")
```

### Form Automation Example

```python
from scrapely import Scrapely

with Scrapely("ws://localhost:5050/connect") as browser:
    # Navigate to form
    browser.goto("https://forms.example.com/contact")
    
    # Fill out the form
    browser.type("John Doe", "#name")
    browser.type("john@example.com", "#email")
    browser.type("Hello, I'm interested in your services!", "#message")
    
    # Select from dropdown
    browser.select_option("#country", value="us")
    
    # Check agreement checkbox
    browser.click("#terms")
    
    # Submit form
    browser.click("#submit-button")
    
    # Wait for confirmation
    confirmation = browser.get_text(".success-message")
    print(f"✅ {confirmation}")
```

### Batch Operations for Efficiency

Execute multiple actions in a single request:

```python
from scrapely import Scrapely

browser = Scrapely("ws://localhost:5050/connect")
browser.connect()

# Define batch operations
operations = [
    {
        "method": "goto",
        "kwargs": {"url": "https://example.com"},
        "description": "Navigate to homepage"
    },
    {
        "method": "type",
        "kwargs": {
            "selector": "#username",
            "text": "user@example.com"
        },
        "description": "Enter username"
    },
    {
        "method": "type",
        "kwargs": {
            "selector": "#password",
            "text": "secure_password"
        },
        "description": "Enter password"
    },
    {
        "method": "click",
        "kwargs": {"selector": "#login-btn"},
        "description": "Click login"
    }
]

# Execute batch
results = browser.batch_operations(operations)

# Process results
for result in results:
    status = "✅" if result['status'] else "❌"
    print(f"{status} {result.get('description', 'Operation')}")

browser.close()
```

**📚 For complete client documentation and more examples, visit: [scrapely-client on PyPI](https://pypi.org/project/scrapely-client/)**

## 🏗️ How It Works

Scrapely uses a layered architecture to provide robust browser automation:

```
┌─────────────────────┐
│   Python Client     │  ← scrapely-client
│  (scrapely-client)  │
└──────────┬──────────┘
           │ WebSocket Connection
           │ (Real-time bidirectional)
           │
┌──────────▼──────────┐
│   FastAPI Server    │  ← WebSocket endpoint handler
│  Request Validator  │     Batch operation processor
│   Error Handler     │     Element cache manager
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│   Botasaurus Core   │  ← Anti-bot browser engine
│  Smart Navigation   │     CAPTCHA handling
│  Element Detection  │     Human-like behavior
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│  Target Websites    │  ← Successfully automated
│ (Protected Content) │
└─────────────────────┘
```

### Key Components

1. **WebSocket Server (FastAPI)**: Handles client connections, validates requests, and manages browser instances
2. **Botasaurus Browser Engine**: Provides anti-bot capabilities and natural browsing behavior
3. **Element Cache**: Stores frequently accessed elements for improved performance
4. **Batch Processor**: Executes multiple operations efficiently with error recovery

## 📊 Monitoring & Debugging

### Viewing Logs

Logs are automatically generated with timestamps and log levels:

```bash
# Docker container logs
docker logs -f scrapely-server

# File-based logs (mounted volume)
tail -f logs/scrapely-$(date +%Y-%m-%d).log

# Search for errors
grep "ERROR" logs/scrapely-*.log
```

### Log Levels

- **DEBUG**: Detailed execution information (enabled with `DEBUG=true`)
- **INFO**: Successful operations and important events
- **WARNING**: Non-critical issues (optional operation failures)
- **ERROR**: Critical failures requiring attention

### Contributing

Contributions are welcome! Here's how to get started:

1. **Fork the repository**
   ```bash
   git clone https://github.com/YahyaRehman6/scrapely.git
   cd scrapely
   ```

2. **Create a feature branch**
   ```bash
   git checkout -b feature/amazing-feature
   ```

3. **Make your changes**
   - Write clean, documented code
   - Add tests for new features
   - Update documentation

4. **Commit and push**
   ```bash
   git commit -m "Add amazing feature"
   git push origin feature/amazing-feature
   ```

5. **Open a Pull Request**
## 🔍 API Reference

### Available Methods

All methods can be called through the Python client. Here's the complete list:

#### Navigation
- `goto(url, timeout, wait_for_load)` - Navigate to URL
- `wait_for_page(url, timeout)` - Wait for specific page
- `current_url()` - Get current URL

#### Element Finding
- `find(selector, element_id, timeout, multiple)` - Find element(s)
- `exists(selector, element_id)` - Check if element exists

#### Interactions
- `click(selector, element_id, timeout)` - Click element
- `type(text, selector, element_id, timeout, clear)` - Type text
- `scroll_to(selector, element_id, timeout)` - Scroll to element

#### Data Extraction
- `get_text(selector, element_id, timeout)` - Get text content
- `get_attr(attribute, selector, element_id, timeout)` - Get attribute

#### Advanced
- `run_js(script, *args)` - Execute JavaScript
- `run_js_on_element(script, selector, element_id)` - Run JS on element
- `click_xpath(xpath)` - Click using XPath
- `select_option(selector, index, value, timeout)` - Select dropdown option
- `get_shadow_root(selector, element_id, timeout)` - Access Shadow DOM
- `drag_and_drop_to(draggable, droppable, timeout)` - Drag and drop

### Request Format

Single operation via WebSocket:

```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "method": "click",
  "kwargs": {
    "selector": "#submit-button",
    "timeout": 10
  },
  "ignore_errors": false,
  "description": "Click submit button",
  "retry_count": 2,
  "retry_delay": 1.0
}
```

Response format:

```json
{
  "status": true,
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "operation_status": "success",
  "message": null,
  "data": null,
  "method": "click",
  "description": "Click submit button"
}
```

## ❓ FAQ

### Why use Scrapely instead of Selenium?

Selenium is easily detected by modern anti-bot systems. Scrapely uses Botasaurus which mimics human behavior and avoids detection patterns.

### Is this legal?

Yes. Scrapely automates publicly accessible content, just like a web browser. Always respect websites' terms of service and robots.txt.

### Can I use this in production?

Absolutely. Scrapely is production-ready with proper error handling, logging, and resource management.

### How do I handle CAPTCHAs?

Botasaurus includes built-in CAPTCHA handling that works naturally without external services.

### Can I scale horizontally?

Yes. Run multiple Scrapely instances behind a load balancer for high-volume operations.

### What about rate limiting?

Implement rate limiting at the client level or use a reverse proxy with rate limiting capabilities.

## 🤝 Support & Community

- **GitHub Issues**: [Report bugs or request features](https://github.com/YahyaRehman6/scrapely/issues)
- **GitHub Discussions**: [Ask questions and share ideas](https://github.com/YahyaRehman6/scrapely/discussions)
- **Documentation**: [Client library docs](https://pypi.org/project/scrapely/)

## 📝 License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [Botasaurus](https://github.com/omkarcloud/botasaurus) for intelligent anti-bot bypass
- [FastAPI](https://fastapi.tiangolo.com/) for high-performance WebSocket handling
- Inspired by the need for accessible, free automation tools

## 🔗 Links

- **PyPI Package**: [scrapely-client](https://pypi.org/project/scrapely-client/)
- **Scrapely Repository**: [YahyaRehman6/scrapely](https://github.com/YahyaRehman6/scrapely)

---

**⭐ If Scrapely helps you, consider starring the repository!**

**Made with ❤️ for developers who deserve better automation tools**