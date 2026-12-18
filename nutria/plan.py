"""Decide QUÉ falta por fabricar. Así los flujos se pueden lanzar muchas veces (por el atajo, por reloj o a mano) sin repetir trabajo:
si un arranque de GitHub llega horas tarde o falla, el siguiente hace solo lo que falte; si no falta nada, acaba en segundos.
  python -m nutria.plan efemerides --previa tirada.json   → hacer=si|no y fechas=AAAA-MM-DD,… en $GITHUB_OUTPUT
  python -m nutria.plan documental                        → hacer=si|no y fecha=AAAA-MM-DD
  python -m nutria.plan llegada efemeride|documental      → tras guardar un guion: ¿ya están todos los de la semana? (hacer, lunes)"""
import argparse
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

MADRID = ZoneInfo('Europe/Madrid')
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DIAS_DOCU = (0, 2, 4)                       # lunes, miércoles y viernes
CORTE_DOMINGO = dt.time(21, 45)             # el atajo manda los guiones el domingo a las 20:00 y 20:30: antes de esto no se toca la semana siguiente


def leer(ruta):
    try:
        t = json.load(open(ruta))
        return t if isinstance(t, list) else []
    except (OSError, ValueError, TypeError):
        return []


def fusionar(previa, nueva):
    """Lista única para publicar y vigilar: lo ya hecho en los últimos 8 días más lo nuevo. Un día nuevo fallido nunca borra uno bueno."""
    d = {v['fecha']: v for v in previa}
    for v in nueva:
        if v.get('ok') or not d.get(v['fecha'], {}).get('ok'):
            d[v['fecha']] = v
    if not nueva:
        return [d[f] for f in sorted(d)]
    limite = (dt.date.fromisoformat(min(v['fecha'] for v in nueva)) - dt.timedelta(days=6)).isoformat()
    return [d[f] for f in sorted(d) if f >= limite]


def hay_guion(carpeta, fecha):
    return os.path.exists(os.path.join(RAIZ, carpeta, 'guiones', f'{fecha}.json'))


def efemerides(ahora, previa, guion=lambda f: hay_guion('nutria', f)):
    """Días que hay que fabricar ahora."""
    hoy = ahora.date()
    hechas = {v['fecha'] for v in previa if v.get('ok')}
    noche_domingo = hoy.weekday() == 6 and ahora.time() >= CORTE_DOMINGO
    if noche_domingo:
        dias = [hoy + dt.timedelta(days=n) for n in range(1, 8)]
    else:
        primero = hoy if ahora.time() < dt.time(11, 30) else hoy + dt.timedelta(days=1)      # fabricar lleva ~10 min por vídeo: margen hasta las 13:30
        domingo = hoy + dt.timedelta(days=6 - hoy.weekday())
        dias = [primero + dt.timedelta(days=n) for n in range((domingo - primero).days + 1)]
    faltan = [f for f in dias if f.isoformat() not in hechas]
    if noche_domingo:      # el domingo solo se hace lo que tenga guion de ChatGPT (y el lunes, pase lo que pase); lo demás espera por si llega esta noche
        faltan = [f for f in faltan if f == dias[0] or guion(f.isoformat())]
    return [f.isoformat() for f in faltan]


def documental(ahora, hechos, guion=lambda f: hay_guion('docu', f)):
    """Fecha del próximo documental sin hacer (hoy o mañana), o None. Se fabrica la víspera: aunque GitHub llegue 20 h tarde, da tiempo."""
    hoy = ahora.date()
    for n in (0, 1):
        f = hoy + dt.timedelta(days=n)
        if f.weekday() not in DIAS_DOCU or f.isoformat() in hechos:
            continue
        if n == 0 and ahora.time() > dt.time(18, 0):                        # ya no llega a las 19:00
            continue
        if n == 1 and hoy.weekday() == 6 and not guion(f.isoformat()):      # domingo: el guion del lunes llega por la noche; si no llega, Gemini el lunes de madrugada
            continue
        return f.isoformat()
    return None


def llegada(tipo, ahora, guion=None):
    """(¿están ya todos los guiones de la semana?, lunes)"""
    hoy = ahora.date()
    lunes = hoy - dt.timedelta(days=hoy.weekday()) if hoy.weekday() < 5 else hoy + dt.timedelta(days=7 - hoy.weekday())
    guion = guion or (lambda f: hay_guion('docu' if tipo == 'documental' else 'nutria', f))
    dias = DIAS_DOCU if tipo == 'documental' else range(7)
    return all(guion((lunes + dt.timedelta(days=n)).isoformat()) for n in dias), lunes.isoformat()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('que', choices=['efemerides', 'documental', 'llegada'])
    ap.add_argument('tipo', nargs='?')
    ap.add_argument('--previa')
    ap.add_argument('--desde'); ap.add_argument('--dias', type=int, default=7)
    ap.add_argument('--fecha')
    ap.add_argument('--todo', action='store_true', help='prueba sin publicar: fabrica lo pedido aunque ya exista')
    a = ap.parse_args()
    ahora = dt.datetime.now(MADRID)
    if a.que == 'efemerides':
        previa = leer(a.previa)
        if a.desde or a.todo:
            d0 = dt.date.fromisoformat(a.desde) if a.desde else ahora.date()
            hechas = {v['fecha'] for v in previa if v.get('ok')}
            fechas = [(d0 + dt.timedelta(days=n)).isoformat() for n in range(a.dias)]
            if not a.todo:
                fechas = [f for f in fechas if f not in hechas and f >= ahora.date().isoformat()]
        else:
            fechas = efemerides(ahora, previa)
        out = {'hacer': 'si' if fechas else 'no', 'fechas': ','.join(fechas)}
    elif a.que == 'documental':
        h = leer(os.path.join(RAIZ, 'docu', 'historial.json'))
        hechos = {x['fecha'] for x in h}
        if a.todo:
            fecha = a.fecha or ahora.date().isoformat()
        elif a.fecha:
            fecha = a.fecha if a.fecha not in hechos and f'{a.fecha} 18:00' > f'{ahora:%F %H:%M}' else None
        else:
            fecha = documental(ahora, hechos)
        out = {'hacer': 'si' if fecha else 'no', 'fecha': fecha or ''}
    else:
        todos, lunes = llegada(a.tipo, ahora)
        out = {'hacer': 'si' if todos else 'no', 'lunes': lunes}
    print(f'{ahora:%F %H:%M} {a.que}:', out)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.writelines(f'{k}={v}\n' for k, v in out.items())


if __name__ == '__main__':
    main()
