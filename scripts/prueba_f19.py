"""Prueba de conexión al reloj ZKTeco F19 (sin Odoo).

Uso:  python3 prueba_f19.py 192.168.1.201 [puerto] [clave]
Muestra: datos del equipo, usuarios registrados y últimas marcas.
"""
import sys

from zk import ZK

ip = sys.argv[1] if len(sys.argv) > 1 else "192.168.1.201"
puerto = int(sys.argv[2]) if len(sys.argv) > 2 else 4370
clave = int(sys.argv[3]) if len(sys.argv) > 3 else 0

for udp in (False, True):
    print(f"\n== Conectando a {ip}:{puerto} por {'UDP' if udp else 'TCP'} ==")
    conn = None
    try:
        conn = ZK(ip, port=puerto, timeout=8, password=clave,
                  force_udp=udp, ommit_ping=True).connect()
        print("Modelo     :", conn.get_device_name())
        print("Serie      :", conn.get_serialnumber())
        print("Firmware   :", conn.get_firmware_version())
        print("Hora reloj :", conn.get_time())
        usuarios = conn.get_users()
        print(f"\nUsuarios ({len(usuarios)}):")
        for u in usuarios:
            print(f"  ID {u.user_id:>5}  {u.name}")
        conn.disable_device()
        marcas = conn.get_attendance()
        conn.enable_device()
        print(f"\nMarcas totales: {len(marcas)}. Últimas 10:")
        for m in marcas[-10:]:
            print(f"  ID {m.user_id:>5}  {m.timestamp}  punch={m.punch} status={m.status}")
        print("\nRESULTADO: conexión OK" + (" (usar 'Forzar UDP' en Odoo)" if udp else ""))
        break
    except Exception as e:  # noqa: BLE001
        print("  Falló:", e)
    finally:
        if conn:
            conn.disconnect()
