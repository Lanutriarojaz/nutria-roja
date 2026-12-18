"""Pruebas de lo que no puede fallar: horarios de YouTube, qué falta por hacer y no duplicar. Uso: python -m pytest -q tests"""
import datetime as dt
import json
import sys

from nutria import horario, plan, publicar

M = horario.MADRID
D = dt.date


def test_youtube_siempre_mas_de_24h():
    ant, seguidos, descansos = None, 0, 0
    for n in range(800):                                       # más de 2 años, con cambios de hora
        m = horario.momento('youtube', D(2026, 12, 21) + dt.timedelta(days=n))
        if m is None:
            descansos += 1; continue
        assert 12 * 60 + 30 <= m.hour * 60 + m.minute <= 17 * 60
        if ant:
            assert (m.astimezone(horario.UTC) - ant.astimezone(horario.UTC)) >= dt.timedelta(hours=24, minutes=5)
        ant = m
    assert descansos <= 800 / 30 + 1


def test_enlace_con_lo_que_ya_esta_en_cola():
    assert f"{horario.momento('youtube', D(2026, 12, 19)):%H:%M}" == '13:45'
    assert f"{horario.momento('youtube', D(2026, 12, 20)):%H:%M}" == '13:30'
    assert f"{horario.momento('youtube', D(2026, 12, 21)):%H:%M}" == '14:10'    # vale aunque el domingo 20 se mueva a mano a las 14:00
    assert f"{horario.momento('tiktok', D(2026, 12, 22)):%H:%M}" == '13:30'


def a(*x): return dt.datetime(*x, tzinfo=M)
SI, NO = (lambda f: True), (lambda f: False)
SEM = [f'2026-12-{d}' for d in range(21, 28)]


def test_plan_efemerides():
    hecha = [{'fecha': f, 'ok': True} for f in SEM]
    assert plan.efemerides(a(2026, 12, 20, 19, 0), [], SI) == []                       # domingo antes del atajo: no se adelanta
    assert plan.efemerides(a(2026, 12, 20, 22, 7), [], SI) == SEM
    assert plan.efemerides(a(2026, 12, 20, 22, 7), [], NO) == SEM[:1]                  # sin guiones: solo asegura el lunes
    assert plan.efemerides(a(2026, 12, 21, 1, 37), hecha[:1], NO) == SEM[1:]           # de madrugada, Gemini hace el resto
    assert plan.efemerides(a(2026, 12, 21, 1, 37), hecha, NO) == []
    roto = [dict(v, ok=v['fecha'] != '2026-12-24') for v in hecha]
    assert plan.efemerides(a(2026, 12, 22, 4, 0), roto, NO) == ['2026-12-24']          # repara solo el día roto
    assert plan.efemerides(a(2026, 12, 24, 15, 0), roto, NO) == []                     # ya pasó


def test_plan_documental_aguanta_20h_de_retraso():
    hechos = set()
    for dia in range(21, 26):                                  # cada turno llega 20 h tarde: aun así se hacen los tres
        for h in (2, 8, 13):
            f = plan.documental(a(2026, 12, dia, h, 23) + dt.timedelta(hours=20) - dt.timedelta(days=1), hechos, NO)
            if f: hechos.add(f)
    assert hechos == {'2026-12-21', '2026-12-23', '2026-12-25'}
    assert plan.documental(a(2026, 12, 20, 13, 23), set(), NO) is None                 # domingo: espera el guion
    assert plan.documental(a(2026, 12, 21, 18, 30), set(), NO) is None                 # ya no llega


def test_llegada():
    falta1 = lambda f: f != '2026-12-27'
    assert plan.llegada('efemeride', a(2026, 12, 20, 20, 2), SI) == (True, '2026-12-21')
    assert plan.llegada('efemeride', a(2026, 12, 20, 20, 2), falta1)[0] is False
    assert plan.llegada('documental', a(2026, 12, 20, 20, 31), falta1) == (True, '2026-12-21')


def test_fusionar_no_pierde_dias_buenos():
    prev = [{'fecha': '2026-12-21', 'ok': True, 't': 1}, {'fecha': '2026-12-22', 'ok': False}]
    r = plan.fusionar(prev, [{'fecha': '2026-12-21', 'ok': False}, {'fecha': '2026-12-22', 'ok': True, 't': 2}])
    assert [(v['fecha'], v['ok']) for v in r] == [('2026-12-21', True), ('2026-12-22', True)]


class Buffer:
    """Imita a Buffer gratis: 1 vídeo de YouTube por día natural al programar."""
    def __init__(s): s.cola = []
    def __call__(s, q, v=None):
        if 'createPost' in q:
            i = v['input']
            if i['channelId'] == 'youtube' and any(c == 'youtube' and d[:10] == i['dueAt'][:10] for c, d in s.cola):
                return {'createPost': {'message': 'maximum number of posts YouTube allows in a day (1)'}}
            s.cola.append((i['channelId'], i['dueAt'])); return {'createPost': {'post': {'id': 'x', 'dueAt': i['dueAt']}}}
        if 'channels' in q:
            return {'channels': [{'id': r, 'name': r, 'service': r, 'isQueuePaused': False} for r in publicar.REDES]}
        if 'posts' in q:
            return {'posts': {'edges': [{'node': {'id': 'x', 'dueAt': d, 'channelId': c}} for c, d in s.cola]}}
        return {'account': {'organizations': [{'id': 'o', 'name': 'o'}]}}


def test_publicar_dos_veces_no_duplica_y_el_documental_respeta_youtube(tmp_path, monkeypatch):
    from docu import encargos, publicar as dp
    b = Buffer(); monkeypatch.setattr(publicar, 'gql', b); monkeypatch.setattr(dp, 'gql', b)
    monkeypatch.setenv('MEDIA_BASE', 'https://x'); monkeypatch.setattr(encargos, 'HISTORIAL', str(tmp_path / 'h.json'))
    lunes = dt.date.today() + dt.timedelta(days=14 - dt.date.today().weekday())
    dias = [(lunes + dt.timedelta(days=n)).isoformat() for n in range(7)]
    b.cola.append(('youtube', dias[1] + 'T12:45:00.000Z'))                              # uno que ya estaba en cola a otra hora
    t = tmp_path / 't.json'; t.write_text(json.dumps([{'ok': True, 'fecha': f, 'titulo': 't', 'descripcion': 'd'} for f in dias]))
    monkeypatch.setattr(sys, 'argv', ['x', str(t)])
    publicar.main(); n = len(b.cola); publicar.main()
    yt = sum(horario.momento('youtube', dt.date.fromisoformat(f)) is not None for f in dias)
    assert len(b.cola) == n and n in (14 + yt, 15 + yt)
    for idioma, redes in (('es', 2), ('en', 3)):
        c = Buffer(); monkeypatch.setattr(publicar, 'gql', c); monkeypatch.setattr(dp, 'gql', c)
        j = tmp_path / f'{idioma}.json'
        j.write_text(json.dumps({'ok': True, 'idioma': idioma, 'fecha': dias[0], 'titulo': 't', 'descripcion': 'd', 'topic_id': 'a', 'tema': 'a'}))
        monkeypatch.setattr(sys, 'argv', ['x', str(j)]); dp.main()
        assert len(c.cola) == redes
