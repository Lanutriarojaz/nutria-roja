"""Medición (solo lectura) del límite de YouTube en Buffer, para las dos cuentas.
Enseña: los campos de límite que expone la API, los vídeos de YouTube enviados y rechazados de las últimas 2 semanas
(hora prevista, hora real y horas desde el anterior) y lo que queda en cola. No cambia nada.
Uso: BUFFER_API_KEY=... [BUFFER_API_KEY_EN=...] python -m nutria.limites"""
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

from nutria.panel_datos import gql

MADRID = ZoneInfo('Europe/Madrid')
CUENTAS = [('La Nutria Roja', 'BUFFER_API_KEY'), ('The Red Otter', 'BUFFER_API_KEY_EN')]


def campos(clave, tipo):
    t = gql(clave, 'query($n: String!) { __type(name: $n) { fields { name type { name kind ofType { name } } } } }', {'n': tipo})['__type']
    return [f['name'] for f in (t or {}).get('fields') or []]


def hora(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')) if s else None


def main():
    desde = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)
    for cuenta, var in CUENTAS:
        clave = os.environ.get(var)
        if not clave:
            print(f'== {cuenta}: sin clave'); continue
        print(f'\n======== {cuenta} ========')
        cc = campos(clave, 'Channel')
        limite = [c for c in cc if 'limit' in c.lower() or 'quota' in c.lower()]
        print('Campos de Channel con límite/cuota:', limite or 'ninguno')
        for o in gql(clave, 'query { account { organizations { id } } }')['account']['organizations']:
            extra = ' '.join(limite)
            try:
                chs = gql(clave, 'query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service ' + extra + ' } }', {'o': o['id']})['channels']
            except Exception as e:                                   # si el campo pide subcampos, se enseña su tipo y se sigue
                print('  (no pude leer los límites tal cual:', str(e)[:200], ')')
                for c in limite:
                    print('  tipo de', c, '→ campos', campos(clave, [f for f in gql(clave, 'query { __type(name: "Channel") { fields { name type { name ofType { name } } } } }')['__type']['fields'] if f['name'] == c][0]['type'].get('name') or ''))
                chs = gql(clave, 'query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service } }', {'o': o['id']})['channels']
            yt = {c['id']: c for c in chs if c['service'] == 'youtube'}
            for c in yt.values():
                print('Canal YouTube:', json.dumps(c, ensure_ascii=False))
            for estado in ('sent', 'error', 'scheduled'):
                d = gql(clave, 'query($o: OrganizationId!) { posts(input: {organizationId: $o, filter: {status: [' + estado + ']}}, first: 100) '
                               '{ edges { node { id dueAt sentAt channelId text error { message } } } } }', {'o': o['id']})['posts']['edges']
                filas = sorted((e['node'] for e in d if e['node']['channelId'] in yt and (hora(e['node']['dueAt']) or desde) >= desde),
                               key=lambda n: n.get('sentAt') or n.get('dueAt') or '')
                print(f'\n-- YouTube {estado}: {len(filas)}')
                anterior = None
                for n in filas:
                    prevista, real = hora(n.get('dueAt')), hora(n.get('sentAt'))
                    gap = f'{(real - anterior).total_seconds() / 3600:6.2f} h desde el anterior' if real and anterior else ''
                    retraso = f'retraso {(real - prevista).total_seconds() / 60:5.1f} min' if real and prevista else ''
                    print(f"  prevista {prevista.astimezone(MADRID):%d/%m %H:%M}" if prevista else '  prevista ?',
                          f"| real {real.astimezone(MADRID):%d/%m %H:%M:%S}" if real else '| real -', '|', retraso, '|', gap, '|',
                          (n.get('text') or '')[:45].replace('\n', ' '), '|', ((n.get('error') or {}).get('message') or '')[:90])
                    anterior = real or anterior


if __name__ == '__main__':
    main()
