import os
import anthropic

client = anthropic.Anthropic()

try:
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=200,
        messages=[
            {"role": "user", "content": "Say hello and confirm you're connected, in one sentence."}
        ]
    )
    print(response.content[0].text)
except anthropic.APIStatusError as e:
    print("STATUS:", e.status_code)
    print("RAW RESPONSE OBJECT:", repr(e.response))
    try:
        print("JSON BODY:", e.response.json())
    except Exception as inner:
        print("Could not parse JSON:", inner)
        print("RAW TEXT ATTEMPT:", e.response.content)
