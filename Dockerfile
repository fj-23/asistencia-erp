# Imagen de Odoo 17 Community + librería pyzk (protocolo de relojes ZKTeco)
FROM odoo:17.0
USER root
RUN pip3 install --no-cache-dir pyzk==0.9 || pip3 install --no-cache-dir --break-system-packages pyzk==0.9
USER odoo
