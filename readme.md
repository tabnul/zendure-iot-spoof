# Introduction

When a zendure battery is blocked from the internet, every 10 minutes it will reset itself and is unavailable for at least 15 seconds. This project provides manual steps to mitigate this behavior.

Thanks to Daan Vervacke for debugging this. <add link to project>


## How it works

The Zendure SolarFlow connects to `mqtteu.zen-iot.com:8883` over TLS. The firmware trusts the public EMQX demo certificate (private key is publicly available on GitHub), so any machine that presents that certificate will be accepted. This container acts as that machine: it listens on port 8883 with the EMQX certs, waits for the device to connect, reads the MQTT CONNECT packet, and logs the username and password.

---

## Prerequisites

- Docker + Docker Compose
- A way to override DNS for `mqtteu.zen-iot.com` at the network level (Pi-hole, AdGuard Home, Unbound, OPNsense, pfSense, OpenWrt, or dnsmasq)
- Your own MQTT broker (mosquitto or any other) running on port 8883 with TLS

---

## Step 1 — Sniff the credentials

### 1a. Start the sniffer

```sh
docker compose up -d --build
```

The container listens on port 8883.

### 1b. Point `mqtteu.zen-iot.com` at this machine

Add a DNS override in your network so that `mqtteu.zen-iot.com` resolves to the IP of the machine running the sniffer.

**Pi-hole / AdGuard Home:** add a custom DNS record:
```
mqtteu.zen-iot.com → <sniffer machine IP>
```

**dnsmasq:**
```
address=/mqtteu.zen-iot.com/<sniffer machine IP>
```

**OPNsense / pfSense / OpenWrt:** add a host override or static DNS entry under Services → DNS.

### 1c. Power-cycle the SolarFlow

Unplug the SolarFlow hub for 10 seconds and plug it back in. It will reconnect and the sniffer logs credentials immediately.
Alternatively, in your firewall block all access for the Zendure except to this broker (kill existing states), this will trigger a re-connect also.

### 1d. Extract the credentials

```sh
docker compose logs zendure-sniff
```

Save the values, Power the sniffer down:

```sh
docker compose down
```

---

## Step 2 — Configure your MQTT broker

### 2a. Get the EMQX demo certs

The SolarFlow only trusts certs signed by the EMQX demo CA. Fetch them onto your broker host:

```sh
CERT_BASE=https://raw.githubusercontent.com/emqx/emqx/v4.4.0/etc/certs

curl -fsSL $CERT_BASE/cacert.pem -o /etc/mosquitto/certs/cacert.pem
curl -fsSL $CERT_BASE/cert.pem   -o /etc/mosquitto/certs/cert.pem
curl -fsSL $CERT_BASE/key.pem    -o /etc/mosquitto/certs/key.pem
chmod 0644 /etc/mosquitto/certs/*.pem
```

### 2b. Add the credentials to mosquitto

```sh
mosquitto_passwd -b /etc/mosquitto/passwd 4d4abc123 "auth-4d4abc123-a1b2c3d4e5f6..."
```

For multiple devices, repeat for each username/password pair.

If the password file does not exist yet:

```sh
touch /etc/mosquitto/passwd
mosquitto_passwd -b /etc/mosquitto/passwd 4d4abc123 "auth-4d4abc123-..."
```

If running in Docker:

```sh
docker compose exec <service> touch /config/passwd
docker compose exec <service> mosquitto_passwd -b /config/passwd 4d4abc123 "auth-4d4abc123-..."
docker compose restart <service>
```

### 2c. mosquitto.conf

```
listener 8883
protocol mqtt
cafile   /etc/mosquitto/certs/cacert.pem
certfile /etc/mosquitto/certs/cert.pem
keyfile  /etc/mosquitto/certs/key.pem
require_certificate false

password_file /etc/mosquitto/passwd
allow_anonymous false
```

Restart mosquitto after any config or password file change.

---

## Step 3 — Point the device at your broker permanently

Update the DNS override to point `mqtteu.zen-iot.com` at your real broker IP instead of the sniffer. Power-cycle the SolarFlow once more.

Verify in your broker logs:

```
New client connected from <device IP> as 4d4abc123
```

---

## Notes

- The EMQX demo certs are public knowledge. Their purpose here is only to satisfy the device's TLS trust chain; they do not protect the connection from a local network attacker who also knows the key.
- `mosquitto.conf` and `sniff_server.py` in this directory are for the sniffer and spoofer only, not for your production broker.
