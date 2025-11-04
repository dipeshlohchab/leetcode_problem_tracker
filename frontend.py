import gradio as gr
import pandas as pd
import requests
import io
import re
import tempfile

# -------------------------------
# ⚙️ Config
# -------------------------------
GITHUB_USER = "liquidslr"
REPO_NAME = "leetcode-company-wise-problems"
BASE_RAW = f"https://raw.githubusercontent.com/{GITHUB_USER}/{REPO_NAME}/main"

CSV_MAPPING = {
    "Last 30 Days": "1. Thirty Days.csv",
    "Last 3 Months": "2. Three Months.csv",
    "Last 6 Months": "3. Six Months.csv",
    "More Than 6 Months": "4. More Than Six Months.csv",
    "All Time": "5. All.csv",
}

# -------------------------------
# 🧩 Utility Functions
# -------------------------------
def get_company_list():
    """Fetch company folder names from GitHub repo."""
    url = f"https://api.github.com/repos/{GITHUB_USER}/{REPO_NAME}/contents/"
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code != 200:
            return []
        data = resp.json()
        return [item["name"] for item in data if item["type"] == "dir"]
    except Exception:
        return []

def load_csv_from_github(company, csv_filename):
    """Load CSV from GitHub raw link."""
    raw_url = f"{BASE_RAW}/{company}/{csv_filename}"
    try:
        resp = requests.get(raw_url, timeout=10)
        if resp.status_code != 200:
            return pd.DataFrame()
        df = pd.read_csv(io.StringIO(resp.text))
        df.columns = [c.strip() for c in df.columns]
        df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
        return df
    except Exception:
        return pd.DataFrame()

def color_badge(difficulty):
    """Return colored HTML badge for difficulty level."""
    if not isinstance(difficulty, str):
        return ""
    diff = difficulty.strip().lower()
    if diff.startswith("easy"):
        color = "#22c55e"  # green
    elif diff.startswith("medium"):
        color = "#facc15"  # yellow
    elif diff.startswith("hard"):
        color = "#ef4444"  # red
    else:
        color = "#9ca3af"  # gray
    return f"<span style='background:{color}; color:white; padding:2px 6px; border-radius:6px; font-size:12px;'>{difficulty}</span>"

def format_topics(topics):
    """Render comma-separated topics as colored chips."""
    if not isinstance(topics, str) or not topics.strip():
        return ""
    tags = re.split(r"[,;/|]", topics)
    html_tags = "".join(
        f"<span style='background:#3b82f6; color:white; padding:2px 6px; border-radius:6px; margin-right:4px; font-size:12px;'>{t.strip()}</span>"
        for t in tags if t.strip()
    )
    return html_tags

def filter_data(company, time_range, search):
    """Return HTML table for Gradio output."""
    df = load_csv_from_github(company, CSV_MAPPING[time_range])
    if df.empty:
        return "<p style='color:red;'>⚠️ No data found or unable to fetch from GitHub.</p>"

    # Apply search
    if search:
        mask = df.apply(lambda x: x.astype(str).str.contains(search, case=False)).any(axis=1)
        df = df[mask]

    # Detect main columns
    link_cols = [c for c in df.columns if "link" in c.lower() or "url" in c.lower()]
    diff_cols = [c for c in df.columns if "difficulty" in c.lower()]
    topic_cols = [c for c in df.columns if "topic" in c.lower() or "tag" in c.lower()]

    # Format difficulty
    if diff_cols:
        diff_col = diff_cols[0]
        df[diff_col] = df[diff_col].apply(color_badge)

    # Format topics
    if topic_cols:
        topic_col = topic_cols[0]
        df[topic_col] = df[topic_col].apply(format_topics)

    # Convert links to clickable format
    if link_cols:
        link_col = link_cols[0]
        df[link_col] = df[link_col].apply(
            lambda x: f"<a href='{x}' target='_blank'>🔗 Link</a>" if isinstance(x, str) and x.startswith("http") else x
        )

    # Render table
    return df.to_html(escape=False, index=False)

def download_csv(company, time_range, search):
    """Return filtered CSV bytes."""
    df = load_csv_from_github(company, CSV_MAPPING[time_range])
    if df.empty:
        return None
    if search:
        mask = df.apply(lambda x: x.astype(str).str.contains(search, case=False)).any(axis=1)
        df = df[mask]
    return df.to_csv(index=False).encode("utf-8")

# -------------------------------
# 🎨 Gradio Interface
# -------------------------------
companies = get_company_list()
companies.sort()

with gr.Blocks(title="LeetCode Company Tracker") as demo:
    gr.Markdown("## 🏢 LeetCode Company-Wise Problem Tracker")
    gr.Markdown("Curated lists of LeetCode questions grouped by company and time range *(auto-synced with GitHub)*")

    with gr.Row():
        company = gr.Dropdown(label="Company", choices=companies, value=companies[0] if companies else None)
        time_range = gr.Dropdown(label="Time Range", choices=list(CSV_MAPPING.keys()), value="All Time")
        search = gr.Textbox(label="Search", placeholder="Type keywords like DP, Array, Hard, etc.")

    btn = gr.Button("🔍 Search / Refresh")

    output = gr.HTML(label="Results")
    download_btn = gr.File(label="⬇️ Download Filtered CSV")

    def on_click(company, time_range, search):
        html_table = filter_data(company, time_range, search)
        csv_data = download_csv(company, time_range, search)

        if csv_data is None:
            return html_table, None

        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
            tmp.write(csv_data)
            tmp_path = tmp.name

        return html_table, tmp_path

    btn.click(fn=on_click, inputs=[company, time_range, search], outputs=[output, download_btn])

# Expose Gradio app for FastAPI
app = demo
