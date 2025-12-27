import json
import uuid
import boto3
from decimal import Decimal

sns = boto3.client("sns")
SNS_TOPIC_ARN = "arn:aws:sns:ap-southeast-2:273354623221:order-created-topic"
secrets = boto3.client("secretsmanager")

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("OrdersTable")

def lambda_handler(event, context):
    print("DEPLOY VERSION TEST")
    http_method = event.get("httpMethod")
    path = event.get("path")

    # GET /health
    if http_method == "GET" and path == "/health":
        return response(200, {"status": "ok"})

    # POST /orders
    if http_method == "POST" and path =="/orders":
        body = json.loads(event.get("body") or "{}")

        order_id = str(uuid.uuid4())
        item = {
            "orderId": order_id,
            "item": body.get("item"),
            "qty": body.get("qty")
        }

        table.put_item(Item=item)

        secret = secrets.get_secret_value(SecretId="orders/db/password")
        print("Secret loaded")

        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Message=json.dumps(item)
        )

        return response(201, item)

    # GET /orders/{id}
    if http_method == "GET" and path.startswith("/orders/"):
        order_id =path.split("/")[-1]

        result = table.get_item(Key={"orderId": order_id})
        item = result.get("Item")

        if not item:
            return response(404, {"error": "Order not found"})

        return response(200, item)

    return response(404, {"error": "Not found"})

def decimal_to_native(obj):
    if isinstance(obj, list):
        return [decimal_to_native(i) for i in obj]
    if isinstance(obj, dict):
        return {k: decimal_to_native(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        # DynamoDB numbers -> Python int / float
        if obj % 1 == 0:
            return int(obj)
        else:
            return float(obj)
    return obj


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(decimal_to_native(body))
    }

