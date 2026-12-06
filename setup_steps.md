# Student Prerequisites & Setup Guide (`setup_steps.md`)

Complete all steps below before starting the lessons or running the Streamlit app.

---

## 1. Install uv and the Project Dependencies

Open a terminal in the project root (`Resume_builder_agent/`) and install uv if it is not already available:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Create the environment and install all dependencies from `pyproject.toml` and `uv.lock`:

```powershell
uv sync
uv run playwright install
```

To add a new Python package later, use uv instead of pip:

```powershell
uv add package-name
```

---

## 2. Configure Your LLM API Key

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` and add at least one API key:
   ```env
   OPENAI_API_KEY=your-openai-api-key
   # Optional:
   GEMINI_API_KEY=your-gemini-key-here
   DEFAULT_LLM_PROVIDER=openai
   DEFAULT_MODEL=gpt-4o-mini
   ```
3. Keep `.env`, `credentials.json`, and `token.json` local; do not commit them.
   If a credential is exposed, revoke it with its provider and generate a
   replacement.

---

## 3. Configure Google Cloud & Gmail API (OAuth 2.0)

This project reads Job Alert emails from your Gmail using the official Gmail API (`gmail.readonly` scope).

### Step 3.1: Create a Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Click the project dropdown at the top and select **New Project**.
3. Give it a name (e.g. `resume-builder-agent`) and click **Create**.
4. Make sure the new project is selected in the top dropdown.

### Step 3.2: Enable the Gmail API
1. In the left menu, go to **APIs & Services** → **Library**.
2. Search for **Gmail API**.
3. Click **Gmail API** → **Enable**.

### Step 3.3: Configure the OAuth Consent Screen & Add Yourself as a Test User
> [!IMPORTANT]
> Skipping **Test users** causes `Error 403: access_denied` ("app has not completed the Google verification process") when you try to log in.

1. Go to **Google Auth platform** → **Overview** (or **APIs & Services** → **OAuth consent screen**).
2. Click **Get Started** / **Create**:
   - **App name**: e.g. `Resume Builder Agent`
   - **User support email**: your Gmail address
   - **Audience / User Type**: **External**
   - **Developer contact email**: your Gmail address
3. Go to **Audience** (or **Test users** section) → click **+ Add users**.
4. Enter the **exact Gmail address** you will use to fetch Job Alerts, then click **Save**.

### Step 3.4: Create OAuth Desktop Credentials (`credentials.json`)
1. Go to **APIs & Services** → **Credentials** (or **Clients** in Google Auth platform).
2. Click **+ Create Credentials** → **OAuth client ID**.
3. Set **Application type** to **Desktop app** and give it a name (e.g. `Desktop Client`).
4. Click **Create**, then click **Download JSON**.
5. Rename the downloaded file to `credentials.json` and place it in the **root** of `Resume_builder_agent/`.

### Step 3.5: Generate `token.json`
Run `quickstart.py` once to authorize your Gmail account:

```powershell
uv run python quickstart.py
```

1. A browser window will open—sign in with the **Test user** Gmail account you added in Step 3.3.
2. When Google shows *"Google hasn't verified this app"*, click **Continue** (or **Advanced** → **Go to \<App Name\> (unsafe)**) and grant read-only Gmail access.
3. Once complete, `token.json` will be saved in your project root and your terminal will print your Gmail labels.

---

## 4. Register the `.venv` Jupyter Kernel (For Notebooks)

Register your virtual environment as a Jupyter kernel so all notebooks use `.venv`:

```powershell
uv run python -m ipykernel install --prefix ".\.venv" --name resume_builder_agent --display-name "Python (.venv - Resume Builder Agent)"
```

Open any notebook in `notebooks/` and select **Python (.venv - Resume Builder Agent)** from the kernel picker.

---

## 5. Run the Project

- **Notebooks (Lessons 0–4)**: Start with `notebooks/00_gmail_job_alerts.ipynb` and progress through `04_langgraph_full_pipeline.ipynb`.
- **Streamlit Web App**:
  ```powershell
  python -m streamlit run app.py
  ```
