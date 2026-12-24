import json
import os
import time

import boto3
from botocore.exceptions import BotoCoreError, ClientError


SNS = boto3.client("sns")
SSM = boto3.client("ssm")


def _subject(value):
    value = value or "AWS notification"
    return value[:99]


def _alarm_message(payload):
    alarm = payload.get("AlarmName", "Unknown alarm")
    state = payload.get("NewStateValue", "UNKNOWN")
    changed = payload.get("StateChangeTime", "Unknown time")
    reason = payload.get("NewStateReason", "No reason provided")
    description = payload.get("AlarmDescription", "")

    subject = f"[{state}] {alarm}"[:99]
    lines = [
        f"Alarm: {alarm}",
        f"State: {state}",
        f"Time: {changed}",
        f"Reason: {reason}",
    ]
    if description:
        lines.append(f"Description: {description}")
    return subject, "\n".join(lines)


def _alarm_cooldown(payload):
    alarm = payload["AlarmName"]
    state = payload.get("NewStateValue", "UNKNOWN")
    name_prefix = os.environ["NAME_PREFIX"]
    parameter_name = f"/{name_prefix}/alarm-last/{alarm}-{state}"

    try:
        response = SSM.get_parameter(Name=parameter_name)
        last_send = float(response["Parameter"]["Value"])
        cooldown = int(os.environ.get("COOLDOWN_SECONDS", "300"))
        if time.time() - last_send < cooldown:
            return False, parameter_name
    except (BotoCoreError, ClientError, KeyError, ValueError):
        pass

    return True, parameter_name


def lambda_handler(event, context):
    alerts_topic_arn = os.environ["ALERTS_TOPIC_ARN"]

    for record in event.get("Records", []):
        sns = record.get("Sns", {})
        subject = sns.get("Subject") or "AWS notification"
        message = sns.get("Message", "")

        payload = None
        try:
            parsed = json.loads(message)
            if isinstance(parsed, dict) and parsed.get("AlarmName"):
                payload = parsed
        except (json.JSONDecodeError, TypeError):
            pass

        if payload:
            subject, body = _alarm_message(payload)
            should_send, parameter_name = _alarm_cooldown(payload)
            if not should_send:
                print(f"skipped alarm={payload['AlarmName']} state={payload.get('NewStateValue', 'UNKNOWN')} parameter={parameter_name}")
                continue
        else:
            subject = _subject(subject)
            body = message

        SNS.publish(TopicArn=alerts_topic_arn, Subject=_subject(subject), Message=body)
        if payload:
            try:
                SSM.put_parameter(
                    Name=parameter_name,
                    Value=str(time.time()),
                    Type="String",
                    Overwrite=True,
                )
            except (BotoCoreError, ClientError):
                pass
        print("sent")

    return {"statusCode": 200}
