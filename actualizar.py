import json
import re
from datetime import datetime, timezone, timedelta
import requests
from bs4 import BeautifulSoup

# Hora actual en Argentina (UTC-3)
AR_TZ = timezone(timedelta(hours=-3))
ahora = datetime.now(AR_TZ)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}

PUERTOS_PARANA = [
    "Barranqueras",
    "Corrientes",
    "Paso de la Patria",
    "Itatí",
    "Ituzaingó",
    "Reconquista",
    "Goya",
    "Bella Vista",
]

PUERTOS_PARAGUAY = [
    "Formosa",
    "Puerto Pilcomayo",
    "Isla del Cerrito",
    "Las Palmas",
    "Bermejo",
]


def limpiar_numero(texto):
    if not texto:
        return None
    m = re.search(r"-?\d+[.,]\d+", texto.replace(" ", ""))
    if m:
        return float(m.group(0).replace(",", "."))
    return None


def obtener_prefectura():
    url = "https://contenidosweb.prefecturanaval.gob.ar/alturas/"
    parana = []
    paraguay = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        for tr in soup.find_all("tr"):
            cols = [td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])]
            if len(cols) < 3:
                continue
            puerto = cols[0]
            puerto_lower = puerto.lower()

            es_parana = any(p.lower() in puerto_lower for p in PUERTOS_PARANA)
            es_paraguay = any(p.lower() in puerto_lower for p in PUERTOS_PARAGUAY)
            if not (es_parana or es_paraguay):
                continue

            registro = {
                "puerto": puerto,
                "altura": limpiar_numero(cols[2]) if len(cols) > 2 else None,
                "variacion": cols[3] if len(cols) > 3 else "-",
                "estado": cols[4] if len(cols) > 4 else "-",
                "fecha": cols[5] if len(cols) > 5 else ahora.strftime("%d/%m %H:%M"),
            }

            if es_parana:
                parana.append(registro)
            if es_paraguay:
                paraguay.append(registro)
    except Exception as e:
        print(f"Error consultando Prefectura: {e}")

    return parana, paraguay


def obtener_smn():
    """Consulta el estado actual del SMN (estación Resistencia)."""
    url = "https://ws.smn.gob.ar/map_items/weather"
    clima = {
        "localidad": "Resistencia, Chaco",
        "temperatura": None,
        "humedad": None,
        "viento": "-",
        "descripcion": "Sin datos recientes",
        "presion": None,
    }
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()
        for item in data:
            nombre = str(item.get("name", "")).lower()
            provincia = str(item.get("province", "")).lower()
            if "resistencia" in nombre or ("chaco" in provincia and "resistencia" in nombre):
                w = item.get("weather", {})
                clima = {
                    "localidad": f"{item.get('name', 'Resistencia')}, {item.get('province', 'Chaco')}",
                    "temperatura": w.get("temp"),
                    "humedad": w.get("humidity"),
                    "viento": f"{w.get('wing_deg', '')} {w.get('wind_speed', '')} km/h".strip(),
                    "descripcion": w.get("description", "Despejado"),
                    "presion": w.get("pressure"),
                }
                break
    except Exception as e:
        print(f"Error consultando SMN: {e}")
    return clima


def main():
    parana, paraguay = obtener_prefectura()
    clima = obtener_smn()

    salida = {
        "actualizado": ahora.strftime("%d/%m/%Y %H:%M hs (Hora Argentina)"),
        "smn": clima,
        "parana": parana,
        "paraguay": paraguay,
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    print("data.json actualizado correctamente.")


if __name__ == "__main__":
    main()
