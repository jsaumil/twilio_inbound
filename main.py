import datetime
from flask import Flask, request, jsonify, Response
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.rest import Client
from twilio.request_validator import RequestValidator
from langdetect import detect
import os
import logging
import requests
import json

from model import summarize, is_bye, want_admission, is_yes, detect_language
# from elevenlab import generate_speech
# from rag import setup_rag_system
# from chain import ConversationalRAGChain
# from google_tts import GoogleCloudTTS
from utils.store import update_call

CALLS_JSON = r"calls.json"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('webhook.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


app = Flask(__name__)

# This route is your webhook
@app.route("/voice", methods=["POST"])
def incoming_call():
    # Create TwiML response
    resp = VoiceResponse()
    resp.say("Hello! Welcome to the City Complaint Helpline.")
    resp.redirect('ask_number')
    return Response(str(resp), mimetype='text/xml')

# To ask Number
@app.route('/ask_number', methods=['POST'])
def ask_number():
    """Ask user for their phone number"""
    resp = VoiceResponse()
    resp.say("before we proceed, would you like to share your phone number?")
    gather = Gather(
        input='speech',
        num_digits=10,
        action='/respone_about_number',
        method='POST'
        )
    resp.append(gather)
    resp.say("We didn't receive any input. Goodbye!")
    resp.redirect('/question')
    return str(resp)

# To get the number 
@app.route('/respone_about_number', methods=['GET','POST'])
def response_about_number():
    """Handle the phone number response"""
    user_response = request.values.get('SpeechResult', '')
    logger.info(f"User input phone number: {user_response}")
    resp = VoiceResponse()

    if is_yes(user_response):
        resp.say("Please enter your 10-digit phone number using the keypad.")
        gather = Gather(
            input='dtmf',
            num_digits=10,
            action='/collect_phone',
            method='POST',
            timeout=15
        )
        resp.append(gather)
    else:
        call_sid = request.form.get("CallSid", "")
        caller_number = request.form.get("From", "")
        twilio_number = request.form.get("To", "")

        update_call(call_sid, caller_number=caller_number, twilio_number=twilio_number)

        resp.say("Thank you for your response. We will proceed which course you are interested in.")

    resp.redirect('/ask_name')
    
    return str(resp)

# To collect numbers
@app.route('/collect_phone', methods=['POST'])
def collect_phone():
    call_sid = request.form.get("CallSid", "")
    twilio_number = request.form.get("To", "")
    response = VoiceResponse()
    digits = request.form.get('Digits', '')

    print(f"Received digits: '{digits}', length: {len(digits)}")

    if len(digits) == 10 and digits.isdigit():
        try:
            update_call(call_sid, caller_number=digits,twilio_number=twilio_number)

            print(f"Successfully saved phone number: {digits}")

        except Exception as e:
            print(f"Error saving phone number: {e}")
            # Continue even if saving fails

        response.say("Thank you. Your phone number has been recorded successfully.")
        response.redirect('/ask_name')

    else:
        response.say("That doesn't appear to be a valid 10-digit phone number.")

        gather = response.gather(
            input='dtmf',
            timeout=10,
            num_digits=10,
            action='/collect_phone',
            method='POST'
        )
        gather.say("Please enter your 10-digit mobile number now.")

    return str(response)

@app.route("/ask_name", methods=["POST"])
def ask_name():
    """Ask the caller to say their name"""
    resp = VoiceResponse()

    gather = Gather(
        input='speech',
        speechModel="deepgram_nova-2",
        language = "hi",
        timeout=5,
        action='/collect_name',
        method='POST'
    )
    gather.say("Please say your full name after the beep.")
    resp.append(gather)

    # If no speech detected, repeat
    resp.say("I did not hear anything. Let's try again.")
    resp.redirect('/ask_name')

    return str(resp)

@app.route("/collect_name", methods=["POST"])
def collect_name():
    caller_name = request.form.get('SpeechResult', '')
    call_sid = request.form.get('CallSid', '')

    print(f"Caller Name: {caller_name}, Number: {caller_name}")

    update_call(call_sid,caller_name=caller_name)

    resp = VoiceResponse()
    resp.say(f"Thank you {caller_name}, your name has been recorded")
    resp.redirect('/get-complaint')
    return str(resp)

@app.route("/get-complaint",methods=["POST"])
def get_complaint():
    resp = VoiceResponse()

    resp.say("Tell your complaint")
    gather = Gather(
        input='speech',
        speechModel="deepgram_nova-2",
        language = "hi",
        timeout=5,
        action='/store-complaint',
        method='POST'
    )
    resp.append(gather)

    return str(resp)

@app.route("/store-complaint",methods=["GET","POST"])
def store_complaint():
    call_sid = request.form.get("CallSid", "")
    complaint = request.values.get('SpeechResult', '')
    logger.info(f"User input speech: {complaint}")

    resp = VoiceResponse()

    resp.say(f"your complaint is {complaint}")

    update_call(call_sid,complaint=complaint)
    resp.say("We resolve your problem as soon as possible")
    resp.hangup()

    return str(resp)



@app.route('/status', methods=['POST'])
def call_status():
    """Handle call status updates"""
    try:
        # Get call details
        call_sid = request.values.get('CallSid')
        call_status = request.values.get('CallStatus')
        call_duration = request.values.get('CallDuration')
        
        # Log the status update
        logger.info(
            f"Call Status Update - SID: {call_sid}, "
            f"Status: {call_status}, "
            f"Duration: {call_duration} seconds"
        )
        
        return '', 200
        
    except Exception as e:
        logger.error(f"Error in status callback: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    })

if __name__ == "__main__":
    app.run(
        port=5000,
        debug=True
    )
