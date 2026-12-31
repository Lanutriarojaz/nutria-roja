"""Copia a la web la ficha (título, texto, fecha) de los documentales buenos: diario.json → docu-FECHA.json y diario-en.json → docu-en-FECHA.json."""
import json
import os
import sys

origen, destino = sys.argv[1], sys.argv[2]
for nombre, pre in (('diario.json', 'docu-'), ('diario-en.json', 'docu-en-')):
    ruta = os.path.join(origen, nombre)
    if os.path.exists(ruta):
        f = json.load(open(ruta))
        if f.get('ok'):
            campos = {k: f[k] for k in ('ok', 'fecha', 'idioma', 'archivo', 'titulo', 'descripcion', 'ia') if k in f}
            json.dump(campos, open(os.path.join(destino, f"{pre}{f['fecha']}.json"), 'w'), ensure_ascii=False, indent=1)
            print('ficha', pre + f['fecha'])
