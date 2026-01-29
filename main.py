import logging
import json
from fastapi import FastAPI, Request
import uvicorn

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger("sre-agent")

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/webhook/alertmanager")
async def receive_alert(request: Request):
    """
    Receives webhook alerts from Alertmanager.
    """
    try:
        payload = await request.json()
        
        # Log the raw payload for verification (Deliverable: confirm payload arriving)
        logger.info("📢 ALERT RECEIVED 📢")
        logger.info(json.dumps(payload, indent=2))
        
        # In a real agent, we would extract 'alerts', 'status', etc.
        # for alert in payload.get('alerts', []):
        #     logger.info(f"Alert: {alert['labels'].get('alertname')} - {alert['status']}")
            
        return {"status": "received", "payload_size": len(payload)}
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
