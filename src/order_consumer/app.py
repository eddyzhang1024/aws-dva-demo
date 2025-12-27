import json

def lambda_handler(event, context):
    for record in event["Records"]:
        body = json.loads(record["body"])
        print("Received order event:", body)

    return {"status": "ok"}

