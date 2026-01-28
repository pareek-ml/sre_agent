"""
This is a simple telemetry generator that simulates traffic and logs.
It is used to test the SRE agent. Simply it is a dummy application that generates logs and metrics.
"""

import asyncio
import random
import logging
import json
import time
from fastapi import FastAPI, Response
from prometheus_client import generate_latest, Counter, Histogram, Gauge, CONTENT_TYPE_LATEST

# --- JSON Logger Setup ---
class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name
        }
        # Merge extra fields if they exist
        if hasattr(record, 'custom_fields'):
            log_record.update(record.custom_fields)
        
        return json.dumps(log_record)

logger = logging.getLogger("telemetry-gen")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger.addHandler(handler)
# Prevent duplicate logs if root logger has handlers (uvicorn/fastapi might add some)
logger.propagate = False

# --- Prometheus Metrics ---
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP Requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP Request Duration', ['method', 'endpoint'])
# Renamed from memory_usage_bytes
MEMORY_USAGE = Gauge('app_simulated_memory_bytes', 'Simulated Memory Usage in Bytes')
# New availability metrics
APP_UP = Gauge('app_up', 'Application Up Status (1=Up, 0=Down)')
DEPENDENCY_UP = Gauge('dependency_up', 'Dependency Up Status', ['dep'])

app = FastAPI()

# Global state
INCIDENT_MODE = False

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/incident/{state}")
async def set_incident(state: str):
    global INCIDENT_MODE
    if state.lower() == "on":
        INCIDENT_MODE = True
        logger.warning("Incident mode enabled", extra={"custom_fields": {"event": "incident_start"}})
    else:
        INCIDENT_MODE = False
        logger.info("Incident mode disabled", extra={"custom_fields": {"event": "incident_end"}})
    return {"incident_mode": INCIDENT_MODE}

async def background_traffic_generator():
    """Simulates traffic and logs asynchronously."""
    logger.info("Starting background traffic generator")
    
    # Initialize gauges
    APP_UP.set(1)
    DEPENDENCY_UP.labels(dep="database").set(1)
    DEPENDENCY_UP.labels(dep="cache").set(1)
    
    # Counter for dependency outage simulation
    db_down_counter = 0

    while True:
        try:
            # Determine behavior based on mode
            if INCIDENT_MODE:
                sleep_time = random.uniform(0.1, 0.5)  # High traffic / chaos
                error_rate = 0.5
                latency_base = 2.0
                mem_spike = 100 * 1024 * 1024 # +100MB
                
                # simulate APP_UP toggle (critical crash simulation)
                if random.random() < 0.05:
                    APP_UP.set(0)
                    logger.critical("Application crashed", extra={"custom_fields": {"event": "app_down", "reason": "oom_kill_sim"}})
                    await asyncio.sleep(random.uniform(5, 10))
                    APP_UP.set(1)
                    logger.info("Application recovered", extra={"custom_fields": {"event": "app_up"}})
            else:
                sleep_time = random.uniform(0.5, 2.0)   # Normal traffic
                error_rate = 0.05
                latency_base = 0.1
                mem_spike = 0

            # Simulate requests
            methods = ['GET', 'POST']
            endpoints = ['/api/v1/data', '/api/v1/users', '/health']
            
            method = random.choice(methods)
            endpoint = random.choice(endpoints)
            
            # Simulate latency
            latency = abs(random.gauss(latency_base, 0.1))
            REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(latency)
            
            # Context for JSON log
            log_context = {
                "event": "request",
                "service": "telemetry-gen",
                "method": method,
                "endpoint": endpoint,
                "latency_sec": round(latency, 4),
                "incident_mode": INCIDENT_MODE
            }

            # Simulate status
            if random.random() < error_rate:
                status = 500
                log_context["status"] = 500
                logger.error(f"Request failed", extra={"custom_fields": log_context})
            else:
                status = 200
                log_context["status"] = 200
                logger.info(f"Request processed", extra={"custom_fields": log_context})
                
            REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()
            
            # --- Dependency Simulation (Flapping) ---
            if db_down_counter > 0:
                db_down_counter -= 1
                if db_down_counter == 0:
                     DEPENDENCY_UP.labels(dep="database").set(1)
                     logger.info("Database connection restored", extra={"custom_fields": {"event": "dependency_up", "dep": "database"}})
            else:
                 # Logic to trigger dependency failure
                 if INCIDENT_MODE and random.random() < 0.1:
                      DEPENDENCY_UP.labels(dep="database").set(0)
                      db_down_counter = random.randint(10, 30) # Stay down for 10-30 iterations
                      logger.critical("Database connection lost", extra={"custom_fields": {"event": "dependency_down", "dep": "database"}})

            # Update memory
            base_mem = 50 * 1024 * 1024 # 50MB
            jitter = random.randint(-5*1024*1024, 5*1024*1024)
            current_mem = base_mem + jitter + mem_spike
            MEMORY_USAGE.set(current_mem)
            
            # Additional chaos logs
            if INCIDENT_MODE and random.random() < 0.1:
                 logger.critical("Database connection timeout", extra={"custom_fields": {"event": "error", "error_type": "db_timeout", "severity": "critical"}})

            await asyncio.sleep(sleep_time)
            
        except Exception as e:
            logger.error(f"Generator error: {e}")
            await asyncio.sleep(1)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(background_traffic_generator())
