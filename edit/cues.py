"""Time labels for the compositor. Never advance a separate display clock."""
import math

CHAPTERS = {
    -30*86400: '距离碰撞 30 天', -7*86400: '距离碰撞 7 天',
    -86400: '距离碰撞 24 小时', -21600: '距离碰撞 6 小时',
    -3600: '距离碰撞 1 小时', -600: '距离碰撞 10 分钟',
    600: '碰撞后 10 分钟', 3600: '碰撞后 1 小时', 14400: '碰撞后 4 小时',
}


def cues(rows, fps):
    """Yield one optional overlay per output frame, including its source frame."""
    card = None
    until = 0
    for row in rows:
        i, t = row['frame'], row['t_s']
        if -60 <= t <= 0:
            card = None
            seconds = math.ceil(-t)
            text = f'{seconds//60:02}:{seconds%60:02}'
            yield None if t == 0 else dict(kind='countdown', text=text, source=i, slow=t >= -10)
            continue
        title = CHAPTERS.get(t)
        if i == 0 and t < -60:
            title = f'距离碰撞约 {round(-t/86400)} 天'
        if title:
            until = i + round(1.25 * fps)
            card = dict(kind='chapter', text=title, source=i)
            if t < 0:
                card.update(km=round(row['d_m']/1000), km_s=round(row['v_rel_m_s']/1000, 2))
        yield card if i < until else None
