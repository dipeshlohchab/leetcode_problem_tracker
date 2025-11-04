from fastapi import FastAPI
from frontend import app as gradio_app
from gradio.routes import mount_gradio_app

app = FastAPI(title="LeetCode Company Tracker")
mount_gradio_app(app, gradio_app, path="/")

# Run with: uvicorn main:app --reload
