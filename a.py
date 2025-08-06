from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse

app = Flask(__name__)

# This route is your webhook
@app.route("/voice", methods=["POST"])
def incoming_call():
    # Create TwiML response
    resp = VoiceResponse()
    resp.say("Hello! Welcome to the City Complaint Helpline.")
    return Response(str(resp), mimetype='text/xml')

if __name__ == "__main__":
    app.run(port=5000)
