#!/usr/bin/env python3
"""État ASG / ALB / RDS / application, et remplacement des instances une par une.

python3 health_watch.py http(s)://<site>/api/artworks              état seul
python3 health_watch.py http(s)://<site>/api/artworks --terminate  résilie les instances
"""
import sys
import time
import urllib.request

import boto3

REGION = "us-east-1"
ASG, TG, DB = "art-gallery-asg", "art-gallery-tg", "art-gallery-db"
asg = boto3.client("autoscaling", region_name=REGION)
elb = boto3.client("elbv2", region_name=REGION)
rds = boto3.client("rds", region_name=REGION)


def group():
    return asg.describe_auto_scaling_groups(AutoScalingGroupNames=[ASG])["AutoScalingGroups"][0]


def targets():
    arn = elb.describe_target_groups(Names=[TG])["TargetGroups"][0]["TargetGroupArn"]
    result = elb.describe_target_health(TargetGroupArn=arn)["TargetHealthDescriptions"]
    return {t["Target"]["Id"]: t["TargetHealth"]["State"] for t in result}


def app_ok(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return r.status == 200
    except OSError:
        return False


def show(url):
    g, states = group(), targets()
    print(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')}  ASG voulu : {g['DesiredCapacity']}")
    for i in g["Instances"]:
        print(f"  EC2 {i['InstanceId']}  {i['AvailabilityZone']}  {i['LifecycleState']}"
              f"  ALB : {states.get(i['InstanceId'], 'absent')}")
    print("  RDS :", rds.describe_db_instances(DBInstanceIdentifier=DB)
          ["DBInstances"][0]["DBInstanceStatus"])
    print("  Application :", "OK" if app_ok(url) else "KO")


def healthy_ids():
    states = targets()
    return {i["InstanceId"] for i in group()["Instances"]
            if i["LifecycleState"] == "InService" and states.get(i["InstanceId"]) == "healthy"}


def replace(old_id, url, timeout=900):
    wanted = group()["DesiredCapacity"]
    before = healthy_ids()
    if old_id not in before or len(before) < max(wanted, 2):
        sys.exit("Arrêt : il faut au moins 2 instances, toutes saines.")
    print(f"\nRésiliation de {old_id}...")
    asg.terminate_instance_in_auto_scaling_group(
        InstanceId=old_id, ShouldDecrementDesiredCapacity=False)
    start, failures, checks = time.time(), 0, 0
    while time.time() - start < timeout:
        checks += 1
        failures += not app_ok(url)
        now = healthy_ids()
        new = now - before
        if new and old_id not in now and len(now) >= wanted:
            new_id = ", ".join(sorted(new))
            print(f"Remplacée en {time.time() - start:.0f} s. "
                  f"Échecs HTTP : {failures}/{checks}")
            return new_id
        time.sleep(5)
    sys.exit("Arrêt : pas de remplaçante saine après 15 minutes.")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    url = sys.argv[1]
    show(url)
    if "--terminate" not in sys.argv:
        return
    originals = sorted(healthy_ids())
    if input(f"\nRésilier une par une {originals} ? (oui/non) ") != "oui":
        return
    done = []
    for old_id in originals:
        done.append((old_id, replace(old_id, url)))
        show(url)
    print("\nAncienne instance -> nouvelle instance")
    for old_id, new_id in done:
        print(f"  {old_id} -> {new_id}")


if __name__ == "__main__":
    main()
