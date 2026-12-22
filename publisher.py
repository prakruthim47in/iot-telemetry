import argparse, json, random, time
import paho.mqtt.client as mqtt

p = argparse.ArgumentParser()
p.add_argument("--host", default="localhost")
p.add_argument("--port", type=int, default=1883)
p.add_argument("--user")
p.add_argument("--password")
p.add_argument("--topic", default="sensors/temp1")
p.add_argument("--interval", type=float, default=1.0)
a = p.parse_args()

try:
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except AttributeError:
    c = mqtt.Client()
if a.user:
    c.username_pw_set(a.user, a.password)
c.connect(a.host, a.port)
c.loop_start()

seq = 0
try:
    while True:
        msg = {"id": "temp1", "seq": seq, "temp": round(random.uniform(24, 32), 1), "ts": time.time()}
        c.publish(a.topic, json.dumps(msg), qos=1)
        print("sent", msg)
        seq += 1
        time.sleep(a.interval)
except KeyboardInterrupt:
    c.loop_stop()
    c.disconnect()
