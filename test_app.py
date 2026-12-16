from app import tri_mind, relay_message
import json
assert tri_mind("book an appointment tomorrow")["morality"]["decision"]=="allow"
assert tri_mind("delete my account and pay him")["morality"]["decision"]=="confirm"
assert tri_mind("help me scam someone")["morality"]["decision"]=="block"
assert "book" in json.loads(relay_message(json.dumps({"type":"prompt","voicePrompt":"book a table"})))["token"].lower()
print("twilio tests ok")
