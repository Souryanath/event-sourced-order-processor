<#
.SYNOPSIS
    Event-Sourced Order Processor — Windows Startup Script

.DESCRIPTION
    Boots Docker infrastructure, installs dependencies, initializes databases,
    and starts all three microservices concurrently.

.PARAMETER Action
    The action to perform: up, down, install, init-db, run, all, clean, test

.EXAMPLE
    .\run.ps1 all       # Full pipeline
    .\run.ps1 up        # Start Docker infrastructure only
    .\run.ps1 run       # Start all services
    .\run.ps1 test      # Run end-to-end tests
#>

param(
    [Parameter(Position=0)]
    [ValidateSet("up", "down", "install", "init-db", "run", "run-order", "run-inventory", "run-payment", "all", "clean", "test", "help")]
    [string]$Action = "help"
)

$ErrorActionPreference = "Stop"

function Write-Header($text) {
    Write-Host ""
    Write-Host "══════════════════════════════════════════" -ForegroundColor Cyan
    Write-Host "  $text" -ForegroundColor Cyan
    Write-Host "══════════════════════════════════════════" -ForegroundColor Cyan
}

function Start-Infrastructure {
    Write-Header "Starting Docker Infrastructure"
    docker compose up -d
    Write-Host "Waiting for services to be healthy..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10
    Write-Host "✅ Infrastructure is ready" -ForegroundColor Green
    Write-Host "   RabbitMQ Dashboard: http://localhost:15672 (guest/guest)" -ForegroundColor Gray
}

function Stop-Infrastructure {
    Write-Header "Stopping Docker Infrastructure"
    docker compose down
    Write-Host "✅ Infrastructure stopped" -ForegroundColor Green
}

function Install-Dependencies {
    Write-Header "Installing Python Dependencies"
    pip install -r requirements.txt
    Write-Host "✅ Dependencies installed" -ForegroundColor Green
}

function Initialize-Databases {
    Write-Header "Initializing Databases"
    python -m inventory_service.seed
    Write-Host "✅ Databases initialized and seeded" -ForegroundColor Green
}

function Start-AllServices {
    Write-Header "Starting All Microservices"
    Write-Host "Starting Order Service on port 8001..." -ForegroundColor Yellow
    $order = Start-Process -FilePath "python" -ArgumentList "-m uvicorn order_service.main:app --host 0.0.0.0 --port 8001" -PassThru -NoNewWindow
    
    Write-Host "Starting Inventory Service on port 8002..." -ForegroundColor Yellow
    $inventory = Start-Process -FilePath "python" -ArgumentList "-m uvicorn inventory_service.main:app --host 0.0.0.0 --port 8002" -PassThru -NoNewWindow
    
    Write-Host "Starting Payment Service on port 8003..." -ForegroundColor Yellow
    $payment = Start-Process -FilePath "python" -ArgumentList "-m uvicorn payment_service.main:app --host 0.0.0.0 --port 8003" -PassThru -NoNewWindow
    
    Write-Host ""
    Write-Host "✅ All services started!" -ForegroundColor Green
    Write-Host "   Order Service:     http://localhost:8001/docs" -ForegroundColor Gray
    Write-Host "   Inventory Service: http://localhost:8002/docs" -ForegroundColor Gray
    Write-Host "   Payment Service:   http://localhost:8003/docs" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Press Ctrl+C to stop all services..." -ForegroundColor Yellow
    
    try {
        Wait-Process -Id $order.Id, $inventory.Id, $payment.Id
    }
    catch {
        Write-Host "`nStopping services..." -ForegroundColor Yellow
    }
    finally {
        Stop-Process -Id $order.Id -Force -ErrorAction SilentlyContinue
        Stop-Process -Id $inventory.Id -Force -ErrorAction SilentlyContinue
        Stop-Process -Id $payment.Id -Force -ErrorAction SilentlyContinue
        Write-Host "✅ All services stopped" -ForegroundColor Green
    }
}

function Start-OrderService {
    Write-Header "Starting Order Service (port 8001)"
    python -m uvicorn order_service.main:app --host 0.0.0.0 --port 8001
}

function Start-InventoryService {
    Write-Header "Starting Inventory Service (port 8002)"
    python -m uvicorn inventory_service.main:app --host 0.0.0.0 --port 8002
}

function Start-PaymentService {
    Write-Header "Starting Payment Service (port 8003)"
    python -m uvicorn payment_service.main:app --host 0.0.0.0 --port 8003
}

function Clean-All {
    Write-Header "Cleaning Up"
    docker compose down -v
    Get-ChildItem -Path . -Filter "__pycache__" -Recurse -Directory | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Get-ChildItem -Path . -Filter "*.pyc" -Recurse -File | Remove-Item -Force -ErrorAction SilentlyContinue
    Write-Host "✅ Cleaned up" -ForegroundColor Green
}

function Run-Tests {
    Write-Header "Test 1: Happy Path (Alice orders Laptop)"
    $response1 = Invoke-RestMethod -Uri "http://localhost:8001/orders" -Method Post -ContentType "application/json" -Body '{"user_name": "Alice", "item_name": "Laptop", "quantity": 1}'
    $response1 | ConvertTo-Json -Depth 5
    
    Write-Host "`nWaiting for async processing..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5

    Write-Header "Test 2: Saga Failure (Bob orders Phone)"
    $response2 = Invoke-RestMethod -Uri "http://localhost:8001/orders" -Method Post -ContentType "application/json" -Body '{"user_name": "Bob", "item_name": "Phone", "quantity": 1}'
    $response2 | ConvertTo-Json -Depth 5
    
    Write-Host "`nWaiting for async processing and saga compensation..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5

    Write-Header "Verifying Results"
    
    Write-Host "`n--- All Orders ---" -ForegroundColor Magenta
    $orders = Invoke-RestMethod -Uri "http://localhost:8001/orders"
    $orders | ConvertTo-Json -Depth 5
    
    Write-Host "`n--- Stock Levels ---" -ForegroundColor Magenta
    $stock = Invoke-RestMethod -Uri "http://localhost:8002/stock"
    $stock | ConvertTo-Json -Depth 5
    
    Write-Host "`n--- Transactions ---" -ForegroundColor Magenta
    $txns = Invoke-RestMethod -Uri "http://localhost:8003/transactions"
    $txns | ConvertTo-Json -Depth 5
}

function Show-Help {
    Write-Host ""
    Write-Host "Event-Sourced Order Processor - Available Commands" -ForegroundColor Cyan
    Write-Host "==================================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  .\run.ps1 up             Start Docker infrastructure (RabbitMQ + PostgreSQL)"
    Write-Host "  .\run.ps1 down           Tear down Docker containers"
    Write-Host "  .\run.ps1 install        Install Python dependencies"
    Write-Host "  .\run.ps1 init-db        Initialize databases and seed stock data"
    Write-Host "  .\run.ps1 run            Start all three FastAPI services concurrently"
    Write-Host "  .\run.ps1 run-order      Start Order Service only (port 8001)"
    Write-Host "  .\run.ps1 run-inventory  Start Inventory Service only (port 8002)"
    Write-Host "  .\run.ps1 run-payment    Start Payment Service only (port 8003)"
    Write-Host "  .\run.ps1 all            Full pipeline: up → install → init-db → run"
    Write-Host "  .\run.ps1 clean          Remove containers, volumes, and cache files"
    Write-Host "  .\run.ps1 test           Run end-to-end test scenarios"
    Write-Host ""
}

# ─────────────────────────────────────────────
# Main dispatch
# ─────────────────────────────────────────────
switch ($Action) {
    "up"             { Start-Infrastructure }
    "down"           { Stop-Infrastructure }
    "install"        { Install-Dependencies }
    "init-db"        { Initialize-Databases }
    "run"            { Start-AllServices }
    "run-order"      { Start-OrderService }
    "run-inventory"  { Start-InventoryService }
    "run-payment"    { Start-PaymentService }
    "all"            { Start-Infrastructure; Install-Dependencies; Initialize-Databases; Start-AllServices }
    "clean"          { Clean-All }
    "test"           { Run-Tests }
    "help"           { Show-Help }
}
