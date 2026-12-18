"""RecallOps private M-102 demo. Run beside handover.py in a separate terminal."""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from uuid import UUID

import httpx
from dotenv import load_dotenv
from websockets.sync.client import connect

load_dotenv(Path(__file__).with_name(".env"))
AGENT = os.getenv("BAND_AGENT_ID", "c4fc642a-27b5-452d-8e13-4f7163e1f970").strip()
KEY = os.getenv("BAND_API_KEY", "").strip()
CHATS = "/api/v1/agent/chats"
WS = "wss://app.band.ai/api/v1/socket/websocket"
DEMO = {"asset":"M-102","issue":"Motor temperature rises after 20 minutes under load. Vibration increases."}


def brief():
    # No Band credentials or arbitrary messages are forwarded to FastAPI.
    with httpx.Client(base_url="http://127.0.0.1:8001", trust_env=False, timeout=180) as local:
        data = local.post("/review", json=DEMO).raise_for_status().json()
    answer = data["answer"]
    if not answer.startswith("M-102 · Current report"):
        raise ValueError("Wrong backend")
    return "RecallOps AI | Training demo\n" + answer


def reason(exc):
    response = getattr(exc, "response", None)
    code = getattr(response, "status_code", None)
    return f"HTTP {code}" if code else type(exc).__name__


def respond(rest, room, msg):
    base = f"{CHATS}/{room}/messages"
    item = base + "/" + str(UUID(msg["id"]))
    claim = rest.post(item + "/processing").raise_for_status()
    if claim.status_code == 204:
        print("Claim declined. No reply sent.")
        return
    try:
        reply = brief()
        body = {"message":{"content":reply, "mentions":[{"id":msg["sender_id"]}]}}
        rest.post(base, json=body).raise_for_status()
    except Exception as exc:
        print("Review or reply failed:", reason(exc), "Check the dashboard and Band room.")
        rest.post(item + "/failed", json={"error":"Demo request failed"}).raise_for_status()
        return
    print("Reply sent. Check the Band room.")
    rest.post(item + "/processed").raise_for_status()


def rooms(rest):
    result = {}
    page = 1
    while True:
        body = rest.get(CHATS, params={"page":page,"page_size":100}).raise_for_status().json()
        for r in body["data"]:
            result[str(UUID(r["id"]))] = r
        if page >= body.get("metadata",{}).get("total_pages",1):
            return list(result.values())
        page += 1


def listen(ws, rest, room):
    channel = "chat_room:" + room
    topics = {"1":"agent_rooms:"+AGENT, "2":channel}
    def join(ref):
        ws.send(json.dumps([ref,ref,topics[ref],"phx_join",{}]))
    join("1")
    seen = set()
    tick = time.monotonic()
    refnum = 2
    ready = False
    job = None
    with ThreadPoolExecutor(max_workers=1) as worker:
        while True:
            if job and job.done():
                job.result()
                job = None
            if time.monotonic() - tick >= 25:
                if not ready:
                    print("Room join timed out. Check agent UUID and membership.")
                    return
                refnum += 1
                ws.send(json.dumps([None,str(refnum),"phoenix","heartbeat",{}]))
                tick = time.monotonic()
            try:
                raw = ws.recv(timeout=1)
            except TimeoutError:
                continue
            _, ref, topic, event, data = json.loads(raw)
            if event == "phx_reply" and ref in topics:
                if data.get("status") != "ok":
                    print("Join rejected. Verify BAND_AGENT_ID and room membership.")
                    return
                if ref == "1":
                    join("2")
                else:
                    ready = True
                    print("READY. Mention RecallOps AI in this room and type: review M-102")
            elif event in ("phx_close","phx_error") or (event=="room_removed" and data.get("id")==room):
                print("Room connection ended. Restart to reconnect.")
                return
            elif ready and topic == channel and event == "message_created":
                mid = data.get("id")
                if not mid or mid in seen or not data.get("sender_id") or data["sender_id"]==AGENT:
                    continue
                if not re.search(r"\breview\s+M-102\s*[.!?]?\s*$", str(data.get("content","")), re.I):
                    print("Ignored. Use the command: review M-102")
                    continue
                if job or len(seen)>=10:
                    print("Busy or 10-review session limit reached. No new request sent.")
                    continue
                seen.add(mid)
                job = worker.submit(respond,rest,room,data)


def main():
    if not KEY:
        print("Missing BAND_API_KEY in .env beside band_bridge.py")
        return
    UUID(AGENT)
    headers = {"X-API-Key":KEY}
    with httpx.Client(base_url="https://app.band.ai",headers=headers,timeout=20) as rest:
        choices = rooms(rest)
        print("Band REST connected. Rooms:",len(choices))
        if not choices:
            print("Create a private room with RecallOps AI in Band, then run again.")
            return
        if "--check" in sys.argv:
            return
        with httpx.Client(trust_env=False,timeout=5) as local:
            local.get("http://127.0.0.1:8001/history").raise_for_status()
        for number,r in enumerate(choices,1):
            name = r.get("name") or r.get("title") or "Unnamed"
            print(number, ascii(name), r["id"])
        print("Choose ONLY your private demo room. New review M-102 mentions will share")
        print("the M-102 brief with everyone there and may use Hindsight/Gemini credits.")
        selection = input("Room number to enable replies (Enter cancels): ").strip()
        if not selection.isdecimal() or not 1 <= int(selection) <= len(choices):
            return
        room = str(UUID(choices[int(selection)-1]["id"]))
        uri = WS + "?" + urlencode({"agent_id":AGENT,"vsn":"2.0.0"})
        with connect(uri, additional_headers=headers) as ws:
            listen(ws,rest,room)


if __name__=="__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("Stopped.")
    except Exception as exc:
        print("Connection stopped:",reason(exc))
        print("Check the dashboard on port 8001, Band credentials and internet connection.")
