# RecallOps AI

**A shift handover assistant that remembers what technicians found on each machine.**

Built for Hack With Hyderabad 4.0 · Python · FastAPI · Hindsight · Gemini · Band

A technician reports that motor M-102 heats up after 20 minutes under load and starts vibrating. The previous shift already checked cooling, confirmed bearing friction and recorded a return to baseline after service. RecallOps retrieves those findings so the next shift can see what happened and decide what still needs verification.

[Run locally](#run-locally) · [Try the demo](#try-the-demo) · [Connect Band](#connect-band) · [Design limits](#design-limits)

## What changes after feedback?

| Stage | What the technician sees |
| --- | --- |
| First review on a fresh machine ID | Current symptoms and a verification question. If recall returns no results, the brief says so. |
| Feedback saved | The technician records a resolved or unsuccessful outcome and a finding. Hindsight stores the report for that machine. |
| Next review | The brief quotes selected historical evidence alongside the current report. The technician can inspect each numbered source. |

A previous finding is evidence about an earlier incident. The current cause still needs verification.

## How it works

~~~mermaid
flowchart TD
    A[Dashboard] -->|Review| B[FastAPI]
    C[Private Band room] -->|Mention| D[Python bridge]
    D -->|M-102 demo| B
    B -->|Recall by machine ID| E[Hindsight]
    E -->|Up to five excerpts| B
    B -->|Report and excerpts| F[Gemini]
    F -->|Selected IDs and question key| B
    B -->|Cited brief| A
    B -->|Brief| D
    D -->|Reply| C
    A -->|Technician feedback| G[Save outcome]
    G -->|Retain| E
    G -->|Local log| H[SQLite]
~~~

Each machine has a dedicated Hindsight bank. By default, M-102 maps to `recallops-m-102`. Feedback stores the symptoms, outcome and technician note. The next review searches that bank for relevant history.

During development, a generated summary described failed repairs even though the records only mentioned symptoms. To address this, Gemini now selects up to three excerpt IDs and a question from a fixed set. Python validates the selection and displays the retrieved text directly. If the selection is malformed, the dashboard shows the retrieved excerpts with a warning. A cloud request failure surfaces as an error.

## Run locally

Use Python 3.12 and PowerShell on Windows. From a new working directory, run these commands.

~~~powershell
git clone https://github.com/Nandu3213/RecallOps-AI.git
cd RecallOps-AI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
~~~

Set these values in your local `.env`. Keep keys private. Restart the server after changes.

~~~dotenv
HINDSIGHT_API_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
BAND_AGENT_ID=
BAND_API_KEY=
~~~

- **Hindsight** — Use the API endpoint and key from [Hindsight Cloud](https://ui.hindsight.ai). For a dedicated existing M-102 bank, set `HINDSIGHT_BANK_M_102` to its ID.
- **Gemini** — Use a key from [Google AI Studio](https://aistudio.google.com/api-keys) and a model available to your project.
- **Band** — Fill both Band fields with your own remote agent UUID and API key if using the bridge.

Start the dashboard and leave this terminal running.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn handover:app --port 8001
~~~

Open [RecallOps on localhost](http://127.0.0.1:8001). The API explorer is at [localhost/docs](http://127.0.0.1:8001/docs).

## Try the demo

1. Click **Load example**. For a clean baseline, change the machine ID to an unused one before the first review.
2. Click **Review incident**. Check the **Brief** and **Evidence** tabs.
3. Expand **Record technician feedback**, select **Resolved** and enter the fictional finding below.

   > Cooling inspection was normal. The technician confirmed bearing friction. Temperature returned to baseline after service.

4. Click **Save outcome** once. Confirm the log shows Hindsight. Allow time for indexing if needed.
5. Click **Review incident** again without editing the fields. Open **Compare** to see both reviews. **Download brief** saves the report and numbered excerpts as a text file.
6. Review another fresh machine ID to check that M-102 history stays separate.

## Connect Band

Create a remote agent in [Band](https://www.band.ai/), add it to a private demo room and set its credentials in `.env`. Use only fictional records for M-102. Open a second PowerShell terminal in the repository.

~~~powershell
.\.venv\Scripts\python.exe band_bridge.py --check
.\.venv\Scripts\python.exe band_bridge.py
~~~

Select the private room by number. Wait for **READY**, then use the room's mention picker to select your agent and type `review M-102` after the mention.

The bridge listens for new mentions over WebSocket and sends the M-102 brief back through the Band REST API. Everyone in the selected room can read the reply. Keep both terminals running. The bridge supports this fixed demo command only and accepts up to ten matching requests per session.

## Project files

| File | Responsibility |
| --- | --- |
| `handover.py` | FastAPI routes, machine-specific recall, feedback storage and evidence validation |
| `index.html` | Dashboard, machine filters, timeline, review comparison and text export |
| `band_bridge.py` | Private room selection and M-102 replies |
| `requirements.txt` | Python dependencies |
| `.env.example` | Starting configuration for a local installation |

## Design limits

- This is a single-operator training prototype. Keep it on localhost. It has no user authentication or equipment controls.
- Reports are entered manually. The motor illustration is static equipment artwork with an exploded view. It does not display live telemetry.
- Dashboard counters cover the latest 50 local feedback entries. Several Hindsight excerpts can come from one incident.
- Compare retains two reviews in the current tab. Editing the report or refreshing resets the comparison.
- With no Hindsight key, reviews use recent SQLite records for the same asset. Local feedback is not uploaded later. Without a Gemini key, the server uses a template question.
- Cloud services receive report content and may consume credits. Never commit `.env`, keys or `log.db`.
