"""A qué hora sale cada efeméride.
TikTok e Instagram: siempre a las 13:30 de Madrid.
YouTube: Buffer (plan gratis) solo deja publicar 1 vídeo cada 24 h EN VENTANA MÓVIL desde mediados de dic. 2026 (antes eran 2). A la misma hora
exacta cada día, un minuto de retraso de Buffer basta para que rechace el siguiente. Por eso cada día sale 5 minutos más tarde que el anterior
(13:30 → 15:55) y, cada 30 días, YouTube descansa un día y se vuelve a empezar. La hora sale solo de la fecha: no hay nada que guardar."""
import datetime as dt
from zoneinfo import ZoneInfo

MADRID, UTC = ZoneInfo('Europe/Madrid'), ZoneInfo('UTC')
INICIO = dt.date(2026, 12, 13)      # día de descanso nº 0; elegido para que el 21-dic caiga a las 14:10
ESTRENO = dt.date(2026, 12, 21)
CICLO, PASO = 30, 5                 # días por vuelta y minutos que se retrasa cada día


def momento(servicio, dia, hh=13, mm=30):
    """Cuándo sale la efeméride de `dia` en esa red (con zona horaria), o None si ese día YouTube descansa."""
    if servicio != 'youtube' or (hh, mm) != (13, 30):        # con otra hora pedida a mano (--hora) se respeta tal cual
        return dt.datetime(dia.year, dia.month, dia.day, hh, mm, tzinfo=MADRID)
    if dia < ESTRENO:                                        # lo que ya estaba en cola con el horario antiguo
        return dt.datetime(dia.year, dia.month, dia.day, 13, 45 if dia.weekday() in (1, 3, 5) else 30, tzinfo=MADRID)
    n = (dia - INICIO).days % CICLO
    if n == 0:
        return None
    d0 = dia - dt.timedelta(days=n)
    base = dt.datetime(d0.year, d0.month, d0.day, 13, 30, tzinfo=MADRID).astimezone(UTC)
    # se suma en UTC: en el cambio de hora siguen pasando más de 24 h reales entre un vídeo y el siguiente
    return (base + dt.timedelta(days=n, minutes=PASO * n)).astimezone(MADRID)


def es_efemeride(hora):
    """¿Un post en cola a esta hora local (HH:MM) es la efeméride? El documental sale a las 19:00 y Tele-Dimensional a las 13:00."""
    return '13:15' <= hora < '17:30' or '12:30' <= hora < '12:59'
