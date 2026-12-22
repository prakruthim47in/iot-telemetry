import argparse, json, time
import paho.mqtt.client as mqtt

p = argparse.ArgumentParser()
p.add_argument("--host", default="localhost")
p.add_argument("--port", type=int, default=1883)
p.add_argument("--user")
p.add_argument("--password")
p.add_argument("--topic", default="sensors/bench")
p.add_argument("--rate", type=int, default=100)
p.add_argument("--count", type=int, default=1000)
p.add_argument("--qos", type=int, default=0, choices=[0, 1])
a = p.parse_args()

received, latencies, seen = 0, [], set()

def on_message(client, userdata, msg):
    global received
    d = json.loads(msg.payload)
    if d["seq"] not in seen:
        seen.add(d["seq"])
        received += 1
        latencies.append(time.time() - d["ts"])

def make_client():
    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:
        c = mqtt.Client()
    if a.user:
        c.username_pw_set(a.user, a.password)
    return c

sub = make_client()
sub.on_message = on_message
sub.connect(a.host, a.port)
sub.subscribe(a.topic, qos=a.qos)
sub.loop_start()

pub = make_client()
pub.max_inflight_messages_set(2000)
pub.max_queued_messages_set(0)
pub.connect(a.host, a.port)
pub.loop_start()
time.sleep(0.5)

start = time.perf_counter()
for i in range(a.count):
    target = start + i / a.rate
    while time.perf_counter() < target:
        pass
    pub.publish(a.topic, json.dumps({"seq": i, "ts": time.time()}), qos=a.qos)

deadline = time.time() + 5
while received < a.count and time.time() < deadline:
    time.sleep(0.05)
total = time.perf_counter() - start

loss = (a.count - received) / a.count * 100
avg_ms = sum(latencies) / len(latencies) * 1000 if latencies else 0
print(f"qos={a.qos} rate={a.rate}/s sent={a.count} received={received} "
      f"loss={loss:.2f}% throughput={received/total:.0f} msg/s avg_latency={avg_ms:.1f} ms")

pub.loop_stop(); sub.loop_stop()
