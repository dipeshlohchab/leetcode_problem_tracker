# main.py
from fastapi import FastAPI
import gradio as gr
import pandas as pd
import os

app = FastAPI(title="LeetCode Company Tracker")

# load data
DATA_PATH = "companies"

def load_company_data(company):
    file_path = os.path.join(DATA_PATH, f"{company}.csv")
    if not os.path.exists(file_path):
        return pd.DataFrame(columns=["Title", "Link", "Difficulty"])
    df = pd.read_csv(file_path)
    df["Link"] = df["Link"].apply(lambda x: f"[{x}]({x})")
    return df

def filter_data(company, difficulty):
    df = load_company_data(company)
    if difficulty != "All":
        df = df[df["Difficulty"].str.lower() == difficulty.lower()]
    return df

companies = [f.split(".")[0] for f in os.listdir(DATA_PATH) if f.endswith(".csv")]

# Gradio UI
with gr.Blocks(title="LeetCode Company Tracker") as demo:
    gr.Markdown("# LeetCode Company Tracker")
    company = gr.Dropdown(label="Select Company", choices=companies)
    difficulty = gr.Radio(label="Select Difficulty", choices=["All", "Easy", "Medium", "Hard"], value="All")
    output = gr.Dataframe(headers=["Title", "Link", "Difficulty"], interactive=False)
    
    company.change(filter_data, [company, difficulty], output)
    difficulty.change(filter_data, [company, difficulty], output)

# Mount Gradio inside FastAPI
app = gr.mount_gradio_app(app, demo, path="/")
