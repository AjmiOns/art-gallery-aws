#!/usr/bin/env python3
"""Test de bascule RDS Multi-AZ.

Usage : python3 failover_test.py http(s)://<site>/api/artworks
Active Multi-AZ, force une bascule, mesure la coupure, puis remet le mono-AZ.
"""
import sys
import time
import urllib.request

import boto3

DB_ID = "art-gallery-db"
rds = boto3.client("rds", region_name="us-east-1")


def info():
    return rds.describe_db_instances(DBInstanceIdentifier=DB_ID)["DBInstances"][0]


def wait_for(multi_az, timeout=2400):
    end = time.time() + timeout
    while time.time() < end:
        db = info()
        if (db["DBInstanceStatus"] == "available" and db["MultiAZ"] == multi_az
                and not db["PendingModifiedValues"]):
            return db
        time.sleep(20)
    raise TimeoutError("RDS n'est pas revenu à l'état attendu")


def site_ok(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return r.status == 200
    except OSError:
        return False


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    url = sys.argv[1]
    if not site_ok(url):
        sys.exit("Le site ne répond pas avant le test : arrêt.")

    was_multi_az = info()["MultiAZ"]
    try:
        if not was_multi_az:
            print("Activation de Multi-AZ (long)...")
            rds.modify_db_instance(DBInstanceIdentifier=DB_ID, MultiAZ=True,
                                   ApplyImmediately=True)
        before = wait_for(True)
        print("Zone avant :", before["AvailabilityZone"])

        rds.reboot_db_instance(DBInstanceIdentifier=DB_ID, ForceFailover=True)
        start = time.time()
        down = up = None
        failures = 0
        while time.time() - start < 300:
            if not site_ok(url):
                failures += 1
                down = down or time.time()
                up = None
            elif down and not up:
                up = time.time()
            if time.time() - start > 120 and (up or not down):
                break
            time.sleep(1)

        after = wait_for(True)
        print("Zone après :", after["AvailabilityZone"])
        if before["AvailabilityZone"] == after["AvailabilityZone"]:
            print("ÉCHEC : la zone n'a pas changé.")
        elif down is None:
            print("Bascule réussie, aucune coupure observée.")
        elif up:
            print(f"Bascule réussie, coupure d'environ {up - down:.0f} s "
                  f"({failures} requêtes en échec).")
        else:
            print("ÉCHEC : le site n'est pas revenu en 5 minutes.")
    finally:
        if not was_multi_az:
            print("Retour en mono-AZ...")
            wait_for(True)
            rds.modify_db_instance(DBInstanceIdentifier=DB_ID, MultiAZ=False,
                                   ApplyImmediately=True)
            wait_for(False)
            print("Mono-AZ rétabli.")


if __name__ == "__main__":
    main()
