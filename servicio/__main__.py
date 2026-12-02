"""Arranque local seguro por defecto: sin access log crudo."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("servicio.main:app", host="127.0.0.1", port=8000, access_log=False)
