import json
import os

def read_json(filename):
    if not os.path.exists(filename):
        with open(filename, "w") as f:
            f.write("[]" if filename.endswith(".json") else "{}")
    with open(filename, "r") as f:
        return json.load(f)

def write_json(filename, data):
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)