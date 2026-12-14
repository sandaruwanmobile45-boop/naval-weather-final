from flask import Flask, jsonify, render_template, request
import requests, time, threading

app = Flask(__name__)

# Sensor walin ena value witharak - API eken temp ganne NA
sensors = {
    "NMA": {"temp": 0, "hum": 0, "pressure": 0, "lux": 0, "rain": 0, "rain_analog": 0, "last_update": "Never"},
    "RANGALLA": {"temp": 0, "hum": 0, "pressure": 0, "lux": 0, "rain": 0, "rain_analog": 0, "last_update": "Never"},
    "DAKSHINA": {"temp": 0, "hum": 0, "pressure": 0, "lux": 0, "rain": 0, "rain_analog": 0, "last_update": "Never"},
}
history = {"NMA": [], "RANGALLA": [], "DAKSHINA": []}
last_seen = {"NMA": 0, "RANGALLA": 0, "DAKSHINA": 0}

# ESP32 eken data - /api/data + /api/update dekama
@app.route('/api/update', methods=['POST'])
@app.route('/api/data', methods=['POST'])
def update():
    d = request.json
    if not d:
        return jsonify({"status": "no data"})
    loc = d.get("location", "NMA")
    if loc not in sensors:
        loc = "NMA"
    # Sensor eken awa kiyala mark karanna
    last_seen[loc] = time.time()
    sensors[loc]["temp"] = d.get("temp", 0)
    sensors[loc]["hum"] = d.get("hum", 0)
    sensors[loc]["lux"] = d.get("lux", 0)
    sensors[loc]["rain"] = d.get("rain", 0)
    sensors[loc]["rain_analog"] = d.get("rain_analog", 0)
    sensors[loc]["last_update"] = time.strftime("%H:%M:%S")
    history[loc].append({"time": time.strftime("%H:%M"), "temp": d.get("temp", 0), "hum": d.get("hum", 0), "pressure": sensors[loc]["pressure"], "lux": d.get("lux", 0), "rain": d.get("rain", 0)})
    if len(history[loc]) > 24:
        history[loc].pop(0)
    print(f"DATA {loc}: Temp={d.get('temp')} Hum={d.get('hum')}")
    return jsonify({"status": "ok"})

# Pressure witharak API eken - Sensor ON nam witharak
def get_pressure_only():
    while True:
        try:
            r = requests.get("https://api.open-meteo.com/v1/forecast?latitude=8.562&longitude=81.235&current=pressure_msl", timeout=10)
            p = r.json()["current"]["pressure_msl"]
            # Sensor ON nam witharak pressure danna
            if time.time() - last_seen.get("NMA", 0) < 30:
                sensors["NMA"]["pressure"] = round(p, 1)
        except:
            pass
        time.sleep(600)

threading.Thread(target=get_pressure_only, daemon=True).start()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/live')
def live():
    # Sensor galaunoth / ESP32 off unoth - 30 sec walin okkoma 0 karanna
    for loc in sensors:
        if last_seen.get(loc, 0) == 0:
            continue
        if time.time() - last_seen.get(loc, 0) > 30:
            sensors[loc]["temp"] = 0
            sensors[loc]["hum"] = 0
            sensors[loc]["pressure"] = 0
            sensors[loc]["lux"] = 0
            sensors[loc]["rain"] = 0
            sensors[loc]["rain_analog"] = 0
            sensors[loc]["last_update"] = "OFFLINE - SENSOR DISCONNECTED"
    return jsonify({"sensors": sensors})

@app.route('/api/history/<loc>')
def hist(loc):
    return jsonify(history.get(loc, []))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)