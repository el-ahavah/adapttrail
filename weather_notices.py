"""User-requested weather reminders; never official hazard or crop alerts."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import math

VERSION = 'weather-notices-1'
_UNSET = object()


def snapshot_current(snapshot, now=None):
    """A six-hour UI freshness limit, also invalidated at local midnight."""
    if not snapshot:
        return False
    now = now or datetime.now(timezone.utc)
    try:
        retrieved = datetime.fromisoformat(snapshot['retrieved_at'])
        if retrieved.tzinfo is None or not timedelta(0) <= now - retrieved < timedelta(hours=6):
            return False
        today = now.astimezone(ZoneInfo(snapshot['timezone'])).date()
        return [d['date'] for d in snapshot['days'][1:]] == [(today + timedelta(days=i)).isoformat() for i in range(3)]
    except (KeyError, ValueError, TypeError):
        return False


def parse_preferences(form):
    preferences = {key: form.get(key) == 'yes' for key in ['rain', 'dry', 'temperature']}
    preferences['temperature_limit'] = None
    errors = []
    if preferences['temperature']:
        try:
            limit = float(form.get('temperature_limit', ''))
            if not math.isfinite(limit) or not -60 <= limit <= 60:
                raise ValueError
            preferences['temperature_limit'] = limit
        except (TypeError, ValueError):
            errors.append('Enter your temperature reminder limit between -60 and 60 °C.')
    if not any(preferences[key] for key in ['rain', 'dry', 'temperature']):
        errors.append('Choose at least one reminder, or turn off weather notices.')
    return preferences, errors


def make_notices(snapshot, preferences, context):
    context = context or {}
    approach = context.get('approach', '')
    days = snapshot['days'][1:]
    notices = []
    rain_days = [day for day in days if day['precipitation'] > 0]
    if preferences['rain'] and rain_days:
        if context.get('drainage') == 'poor':
            action = 'You reported poor drainage. Check for standing water and seek local drainage advice before adding water or soil cover.'
        elif approach == 'rainwater':
            action = 'Check collection surfaces, available storage capacity and overflow paths before forecast rain. Forecast precipitation is not the amount your system will collect.'
        elif approach == 'water-log':
            action = 'Record the forecast dates and amounts separately from any rain you actually observe or measure at the project site.'
        else:
            action = 'Check actual soil moisture before changing watering. If the project has seedlings, check their condition and local crop guidance rather than relying on the forecast alone.'
        notices.append(dict(kind='rain',priority='Review before forecast rain' if context.get('drainage') == 'poor' else 'Planning prompt',title='Precipitation in the forecast',dates=[day['date'] for day in rain_days],
                            forecast_values=[dict(date=day['date'], precipitation_mm=day['precipitation']) for day in rain_days],
                            reason='At least one forecast day has more than 0 mm precipitation. This includes rain, showers or snow; it is not a heavy-rain or flood warning.',action=action))
    if preferences['dry'] and all(day['precipitation'] == 0 for day in days):
        if approach == 'rainwater':
            action = 'Check the water already stored and the reliability of other available sources. Do not assume the collection system will refill during these forecast days.'
        elif approach == 'water-log':
            action = 'Record that the forecast shows no precipitation, then keep actual rainfall observations and water-use measurements separate in your log.'
        elif context.get('water') == 'low':
            action = 'You reported low water availability. Check actual soil moisture, list the water sources available and discuss crop-stage priorities with a local agricultural adviser.'
        elif context.get('growth') == 'seedling':
            action = 'Check actual soil moisture and seedling condition, and use local crop guidance to decide what attention is needed. This forecast does not establish drought.'
        else:
            action = 'Check actual soil moisture, crop condition and available water before planning your next action. This short forecast does not establish drought.'
        notices.append(dict(kind='dry',priority='Planning prompt',title='No precipitation in this three-day forecast',dates=[day['date'] for day in days],
                            forecast_values=[dict(date=day['date'], precipitation_mm=day['precipitation']) for day in days],
                            reason='All three forecast days show 0 mm. This does not establish drought or soil dryness.',
                            action=action))
    if preferences['temperature']:
        limit = preferences['temperature_limit']
        warm_days = [day for day in days if day['high'] >= limit]
        if warm_days:
            stage = context.get('growth')
            if approach == 'water-log':
                action = 'Record the forecast maximum separately from any temperature you actually measure at the project site; this reminder is not a crop or health threshold.'
            elif stage in {'flowering', 'grain filling'}:
                action = f'Your project records the crop as being at {stage}. Review local advice for this crop stage and check actual site conditions before changing your plan.'
            else:
                action = 'Compare the forecast with local guidance for your reported crop and growth stage, and check actual site conditions before changing your plan.'
            notices.append(dict(kind='temperature',priority='Planning prompt',title='Your temperature reminder limit is reached',dates=[day['date'] for day in warm_days],
                                forecast_values=[dict(date=day['date'], maximum_c=day['high']) for day in warm_days],
                                reason=f'Forecast daily maximum temperature reaches your chosen {limit:g} °C limit. This is not a crop-damage or health threshold.',
                                action=action))
    return notices

def notice_state(watch, now=None, context_values=_UNSET):
    if not watch.get('enabled'):
        return 'Off'
    if watch.get('last_error'):
        return 'Last check failed — refresh needed'
    if not watch.get('snapshot'):
        return 'Ready for your first check'
    if context_values is not _UNSET and watch.get('context_values') != context_values:
        return 'Project information changed — refresh needed'
    if not snapshot_current(watch['snapshot'], now):
        return 'Outdated — refresh needed'
    count = len(watch.get('notices', []))
    return f'{count} reminder' + ('' if count == 1 else 's') + ' from the last check'
