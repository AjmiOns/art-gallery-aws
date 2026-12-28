#!/usr/bin/env python3
"""Mesure du RPO de la base RDS.

python3 rpo_check.py             mesure seule (lecture, ne modifie rien)
python3 rpo_check.py --restore   restaure aussi une instance temporaire, puis la supprime
"""
import sys
import time
from datetime import datetime, timezone

import boto3

DB_ID = "art-gallery-db"
TEMP_ID = "art-gallery-db-pitr"
rds = boto3.client("rds", region_name="us-east-1")


def info(db_id):
    return rds.describe_db_instances(DBInstanceIdentifier=db_id)["DBInstances"][0]


def measure(samples=10, pause=60):
    worst = 0
    for i in range(samples):
        latest = info(DB_ID).get("LatestRestorableTime")
        if latest is None:
            sys.exit("Aucun point de restauration : sauvegardes désactivées ou trop récentes.")
        lag = (datetime.now(timezone.utc) - latest).total_seconds()
        worst = max(worst, lag)
        print(f"Mesure {i + 1}/{samples} : {lag:.0f} s")
        if i < samples - 1:
            time.sleep(pause)
    verdict = "atteint" if worst <= 600 else "non atteint"
    print(f"RPO maximal observé : {worst / 60:.1f} min (objectif 10 min : {verdict})")

def restore():
    src = info(DB_ID)
    rds.restore_db_instance_to_point_in_time(
        SourceDBInstanceIdentifier=DB_ID,
        TargetDBInstanceIdentifier=TEMP_ID,
        UseLatestRestorableTime=True,
        DBInstanceClass=src["DBInstanceClass"],
        DBSubnetGroupName=src["DBSubnetGroup"]["DBSubnetGroupName"],
        DBParameterGroupName=src["DBParameterGroups"][0]["DBParameterGroupName"],
        VpcSecurityGroupIds=[g["VpcSecurityGroupId"] for g in src["VpcSecurityGroups"]],
        PubliclyAccessible=False,
        MultiAZ=False,
    )
    try:
        print("Restauration en cours (long)...")
        rds.get_waiter("db_instance_available").wait(
            DBInstanceIdentifier=TEMP_ID, WaiterConfig={"Delay": 30, "MaxAttempts": 80})
        print("Instance restaurée :", info(TEMP_ID)["Endpoint"]["Address"])
        input("Vérifiez les données depuis une instance applicative, puis Entrée pour supprimer.")
    finally:
        print("Suppression de l'instance temporaire...")
        for _ in range(80):
            try:
                rds.delete_db_instance(DBInstanceIdentifier=TEMP_ID,
                                       SkipFinalSnapshot=True,
                                       DeleteAutomatedBackups=True)
                break
            except rds.exceptions.InvalidDBInstanceStateFault:
                time.sleep(30)
        else:
            sys.exit(f"Supprimez {TEMP_ID} à la main dans la console RDS.")
        rds.get_waiter("db_instance_deleted").wait(
            DBInstanceIdentifier=TEMP_ID, WaiterConfig={"Delay": 30, "MaxAttempts": 80})
        print("Instance temporaire supprimée.")


if __name__ == "__main__":
    measure()
    if "--restore" in sys.argv:
        restore()
