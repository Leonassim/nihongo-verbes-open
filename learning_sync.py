from copy import deepcopy
import json


def capture(learning, records, now):
    values={"limit":learning["limit"],"priority":learning["priority"]}
    if learning.get("program") is not None: values["program"]=learning["program"]
    values.update({"added|"+key:value for key,value in learning.get("added",{}).items()})
    values.update({"mastery|"+key:value for key,value in learning.get("mastery",{}).items()})
    values.update({"introduced|"+key:value for key,value in learning["introduced"].items()})
    values.update({"review|"+key:value for key,value in learning["reviews"].items()})
    for key,value in values.items():
        previous=records.get(key)
        if previous is None or previous["value"]!=value:
            changed=max(now,previous["changed"]+1) if previous else now
            records[key]={"key":key,"value":deepcopy(value),"changed":changed,"pending":True}


def pending(records):
    return [{key:deepcopy(record[key]) for key in ("key","value","changed")}
            for record in records.values() if record.get("pending")][:400]


def merge(learning, records, incoming):
    def serialized(value):
        return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"))
    for server in incoming:
        key=server["key"]
        local=records.get(key)
        introduced=key.startswith("introduced|")
        newer=(server["value"]<=local["value"] if introduced else
               (server["changed"],serialized(server["value"]))>=(local["changed"],serialized(local["value"]))) if local else True
        if newer: records[key]={**deepcopy(server),"pending":False}
    for key,record in records.items():
        value=deepcopy(record["value"])
        if key in ("limit","priority","program"): learning[key]=value
        elif key.startswith("added|"): learning.setdefault("added",{})[key[6:]]=value
        elif key.startswith("mastery|"): learning.setdefault("mastery",{})[key[8:]]=value
        elif key.startswith("introduced|"): learning["introduced"][key[11:]]=value
        elif key.startswith("review|"): learning["reviews"][key[7:]]=value
