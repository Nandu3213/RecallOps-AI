# RecallOps AI | Shift handover
A local, single-user training prototype for Hack With Hyderabad 4.0. Use fictional data only. No machinery control or validated diagnosis.

## Windows • Python 3.12 • VS Code PowerShell
Open the folder containing main.py. Run once:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```
Fill the two key values after the equals signs, save and close. Never commit .env or log.db. Use a Gemini model ID available to your project. Verify HINDSIGHT_API_URL matches the official endpoint in your account. Restart after changes.
```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app
```
Visit http://127.0.0.1:8000 and stop with Ctrl+C. Keep it on localhost. There is no authentication.

## One-minute demonstration
1. Load example. Use a fresh machine ID. Click Review incident and show the initial brief.
2. Expand technician feedback, check the fictional resolution and save it. Confirm Hindsight appears in the log.
3. Review again. Compare the previous brief, the new question and the retrieved evidence. Allow time for indexing if necessary.
4. Reload and enter the same machine ID and symptoms to show persistence. Change the ID to test isolation.

Each configured review calls Hindsight recall and sends symptoms plus up to five retrieved excerpts to Gemini. Saving feedback calls retain and writes a local SQLite audit row. Each asset uses a separate bank, e.g. recallops-m-102. If your workspace requires pre-created banks, create that exact bank ID before testing. The header shows configuration only. Cloud calls can use credits. Check dashboard usage. HTTP 401/403 suggests permissions or key issues, 404 may indicate the model, endpoint or bank, and 429 indicates a limit.

With no Hindsight key the app lists recent local records by asset. They do not automatically sync later. With no Gemini key it provides manual review only. Local practice cannot demonstrate the required Hindsight integration.

## Verification
Run `.\.venv\Scripts\python.exe -m unittest -v`. The four tests isolate SQLite and mock external services. Live API access, Windows compatibility and browser layout need verification on the demo machine.

## Band AI and submission
Use Band AI Desktop with a fictional report to review the handover. Example prompt: "Compare these two shift briefs against the technician record. Identify unsupported claims and suggest one verification question." Paste only synthetic briefs and evidence. Review the result and document what you changed. This is a separate workflow, not an embedded integration.
Record a real cloud demo and document memory usage. Check the official content guide for each member's article, post and video before the single team submission.
