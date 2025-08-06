import os
import json
from datetime import datetime

CALLS_JSON = "calls.json"

def load_calls():
    """Load existing calls JSON or return empty list."""
    if not os.path.exists(CALLS_JSON):
        return []
    with open(CALLS_JSON, 'r') as f:
        return json.load(f)

def save_calls(calls):
    """Save calls list to JSON."""
    with open(CALLS_JSON, 'w') as f:
        json.dump(calls, f, indent=2)

def update_call(call_sid, **kwargs):
    """
    Update or create a call record using call_sid as unique ID.
    kwargs can include: caller_number, caller_name, twilio_number
    """
    calls = load_calls()

    # Check if this CallSid already exists
    existing_call = next((c for c in calls if c['call_sid'] == call_sid), None)

    if existing_call:
        # Update existing record
        existing_call.update(kwargs)
        existing_call["timestamp"] = datetime.now().isoformat()
    else:
        # Create new record
        new_call = {
            "call_sid": call_sid,
            "timestamp": datetime.now().isoformat(),
            **kwargs
        }
        calls.append(new_call)

    save_calls(calls)
    print(f"✅ Updated call {call_sid} with data: {kwargs}")
