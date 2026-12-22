# Secure MQTT IoT Telemetry: Security Analysis and Benchmark

A small Linux project that sends simulated sensor data over MQTT, shows what an attacker can see on an insecure broker, locks the broker down with authentication and topic rules, and measures throughput, packet loss and latency with a Python benchmark.

**Built by:** Prakruthi M, final-year Electronics & Telecommunication Engineering student (JNNCE)
**Environment:** Ubuntu on WSL2, Mosquitto 2.0.22, Python 3 with paho-mqtt 2.2.0, tshark 4.6.4

## Architecture

```
publisher.py  --->  Mosquitto broker (localhost:1883)  --->  benchmark.py (subscriber)
 (simulated                    ^
  temp sensor)                 |
                       tshark capture on loopback (lo)
```

- `publisher.py` sends a JSON reading (`id`, `seq`, `temp`, `ts`) every second to `sensors/temp1`.
- `benchmark.py` publishes numbered messages at a chosen rate, receives them on a subscriber, and reports messages received, loss %, throughput and average latency.
- Traffic was captured with tshark on the loopback interface and analysed offline.

## What I did

1. **Insecure baseline:** ran the broker with anonymous access and captured the traffic.
2. **Secured the broker:** disabled anonymous access, added a username and password (`mosquitto_passwd`), restricted the user to `sensors/#` with an ACL file, and bound the listener to `127.0.0.1`.
3. **Verified the security:** a client with no login receives nothing; a client with the login works.
4. **Benchmarked** both setups at 10, 100 and 1000 messages per second (QoS 0).
5. **Captured the secure setup** to check what is still visible on the network.

## Results

### Benchmark (QoS 0, 3 seconds of traffic at each rate)

| Rate (msg/s) | Setup | Loss | Throughput (msg/s) | Avg latency |
|---|---|---|---|---|
| 10 | Insecure | 0% | 10 | ~20 ms |
| 10 | Secure | 0% | 10 | ~20 ms |
| 100 | Insecure | 0% | 99 | ~24 ms |
| 100 | Secure | 0% | 99 | ~24 ms |
| 1000 | Insecure | 0% | 857 | ~1707 ms |
| 1000 | Secure | 0% | 882 | ~1739 ms |

Raw output: `results.txt` (insecure) and `results_secure.txt` (secure).

### Security checks

| Test | Result |
|---|---|
| Insecure broker, packet capture | Topic and sensor JSON readable in plain text (`insecure_capture.txt`) |
| Secure broker, client with no login | 100% loss, so the broker refuses unauthenticated clients |
| Secure broker, client with login | 0% loss, works normally |
| Secure broker, packet capture | The username and password still appear in plain text in the MQTT CONNECT packet (`secure_capture.txt`) |

## Key findings

- **Authentication blocks unauthorised clients, but it does not protect data in transit.** Without encryption, anyone who can sniff the network can read the sensor data and the credentials. The fix is TLS.
- **Security settings made no measurable difference to speed** on this local setup (rows are nearly identical for the secure and insecure cases).
- **At 1000 msg/s, no messages were lost, but latency rose to about 1.7 s** and throughput stayed below the 1000 msg/s target. The likely cause is queueing in the single-process Python benchmark rather than the broker, but I have not tested this yet.

## How to run

```bash
sudo apt install mosquitto mosquitto-clients tshark python3-pip
pip install paho-mqtt --break-system-packages

# Insecure run
sudo service mosquitto start
python3 benchmark.py --rate 100 --count 300
python3 publisher.py

# Secure broker: create a user, an ACL and a config
sudo mosquitto_passwd -c /etc/mosquitto/passwd tester
printf 'user tester\ntopic readwrite sensors/#\n' | sudo tee /etc/mosquitto/acl
sudo tee /etc/mosquitto/conf.d/secure.conf <<'EOF'
listener 1883 127.0.0.1
allow_anonymous false
password_file /etc/mosquitto/passwd
acl_file /etc/mosquitto/acl
EOF
sudo service mosquitto restart

# Secure run
python3 benchmark.py --user tester --password <password> --rate 100 --count 300
```

The password in the captures is a throwaway demo value used only on a local test broker.

## Files

| File | Purpose |
|---|---|
| `publisher.py` | Simulated sensor publisher |
| `benchmark.py` | Throughput, loss and latency benchmark |
| `results.txt`, `results_secure.txt` | Benchmark output |
| `insecure_capture.txt` | Decoded readable traffic from the insecure capture |
| `secure_capture.txt` | Credentials visible in the secure-broker capture |

## Limitations

- Everything runs on one machine over the loopback interface, so real network loss and delay are not represented.
- Only QoS 0 was benchmarked.
- The sensor is simulated.

## Planned improvements

- Add TLS (port 8883) and confirm in tshark that payloads and credentials are encrypted.
- Test whether running the publisher and subscriber as separate processes reduces latency at 1000 msg/s.
- Replace the simulated sensor with an ESP32.
- Benchmark QoS 1.
