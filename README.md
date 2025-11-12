# Inventory Agent System

An AI-powered inventory management system using OpenAI Agents to automate database operations and product sales.

## Features

- **Database Management Agent**: Automates SQLite database creation, table management, and data operations
- **Product Sales Agent**: Handles product sales with automatic inventory updates
- **AI-Powered**: Uses OpenAI GPT-4o model for intelligent task execution
- **Async Operations**: Built with asyncio for efficient concurrent operations

## Project Structure

```
Automated_Inventory_Management/
├── ai_agents/
│   ├── __init__.py
│   ├── database_manager_agent.py    # Database management agent
│   └── product_sales_agent.py        # Product sales agent
├── database/
│   └── inventory.db                  # SQLite database (created at runtime)
├── main.py                           # Main application entry point
├── pyproject.toml                    # Project dependencies
└── README.md                         # This file
```

## Requirements

- Python >= 3.12
- OpenAI API key
- uv (package manager) or pip

## Installation

### Using uv (Recommended)

1. Install uv if you haven't already:
   ```bash
   pip install uv
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

3. Activate the virtual environment:
   ```bash
   # On Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   
   # On macOS/Linux
   source .venv/bin/activate
   ```

### Using pip

1. Create a virtual environment:
   ```bash
   python -m venv venv
   ```

2. Activate the virtual environment:
   ```bash
   # On Windows (PowerShell)
   venv\Scripts\Activate.ps1
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -e .
   ```

## Configuration

1. Create a `.env` file in the project root (optional, if using python-dotenv):
   ```env
   OPENAI_API_KEY=your_api_key_here
   ```

   Alternatively, set the environment variable directly:
   ```bash
   # On Windows (PowerShell)
   $env:OPENAI_API_KEY="your_api_key_here"
   
   # On macOS/Linux
   export OPENAI_API_KEY="your_api_key_here"
   ```

## Usage

Run the main application:

```bash
# Using uv
uv run python main.py

# Or with activated virtual environment
python main.py
```

### Example Scenarios

The application supports three test scenarios (configured in `main.py`):

- **Scenario 1**: Database setup only (create database, table, and test data)
- **Scenario 2**: Product sales only
- **Scenario 3**: Complete workflow (database setup + product sales)

## Agents

### DatabaseManagerAgent

Manages SQLite database operations:
- Create database
- Create products table
- Add test data
- Delete all rows
- Sell products (update inventory)

**Model**: GPT-4o

### ProductSalesAgent

Handles product sales operations:
- Sell products with quantity specification
- Automatically updates inventory through DatabaseManagerAgent

**Model**: GPT-4o

## Database Schema

The `products` table has the following structure:

```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    name VARCHAR(255),
    purchase_price REAL,
    selling_price REAL,
    quantity_on_hand INTEGER
);
```

## Dependencies

- `openai>=1.55.0b0`: OpenAI Python SDK
- `openai-agents>=0.0.23`: OpenAI Agents framework
- `python-dotenv` (optional): For loading environment variables from .env file

## Development

### Running Tests

The main script includes test scenarios. Modify `test_scenario` in `main.py` to test different workflows:

```python
test_scenario = 1  # Database setup only
test_scenario = 2  # Product sales only
test_scenario = 3  # Complete workflow
```

### Adding New Agents

1. Create a new agent file in `ai_agents/`
2. Import `Agent`, `function_tool`, and `Runner` from `agents`
3. Define function tools using `@function_tool` decorator
4. Create an agent class with `run_task` method
5. Import and use in `main.py`
