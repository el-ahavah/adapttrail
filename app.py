"""AdaptTrail's first pages. All examples are fictional demonstration data."""
from flask import Flask, abort, render_template, request, redirect, url_for, session, g
from pathlib import Path
import secrets
import os
from storage import connect, IntegrityErrors
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import hmac
import hashlib
import re
import json
from documented_projects import DOCUMENTED_PROJECTS
from assessment import FIELDS, VERSION, assess
from guidance import add_guidance
from weather_notices import snapshot_current, parse_preferences, make_notices, notice_state, VERSION as NOTICE_VERSION
from weather import search_locations, forecast, planning_notes, WeatherUnavailable
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
import click
from werkzeug.security import generate_password_hash, check_password_hash
from account_email import send_account_email

app = Flask(__name__)
production = os.environ.get('APP_ENV') == 'production'
secret = os.environ.get('SECRET_KEY')
database_url = os.environ.get('DATABASE_URL')
if production and (not secret or len(secret) < 32 or not database_url):
    raise RuntimeError('Production requires SECRET_KEY (32+ characters) and DATABASE_URL.')
if not secret:
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    secret_path = Path(app.instance_path) / 'session-key'
    if not secret_path.exists():
        secret_path.write_text(secrets.token_hex(32))
        secret_path.chmod(0o600)
    secret = secret_path.read_text()
app.config.update(SECRET_KEY=secret, DATABASE_URL=database_url,
                  DATABASE=str(Path(app.instance_path) / 'drafts.sqlite3'),
                  MAX_CONTENT_LENGTH=64 * 1024,
                  SESSION_COOKIE_SECURE=production,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')


limiter = Limiter(get_remote_address, app=app, storage_uri='memory://',
                  enabled=production, default_limits=[])


def database():
    return connect(app.config)


@app.context_processor
def form_token():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(32)
    return dict(csrf_token=session['csrf_token'], current_user=g.user,
                low_data=low_data_enabled())

PROJECTS = [
    dict(id='garden-mulch', title='Keeping moisture in a school garden', action='Soil cover', setting='School garden', problem='A school wants to reduce frequent watering during dry periods.', approach='Explore covering exposed soil with suitable mulch and observing moisture before watering.', conditions='Plant type, soil drainage, available mulch, and maintenance capacity need assessment.', lessons='Record watering volumes and weather over the same measurement period. No measured results are available.', icon='01'),
    dict(id='rainwater', title='Making better use of seasonal rain', action='Rainwater collection', setting='Community garden', problem='A garden has an unreliable supply of water for plants.', approach='Document an existing roof collection and storage system and explore improvements with local guidance.', conditions='Roof materials, storage, overflow, maintenance, and intended water use matter.', lessons='Track collected water and maintenance. This example is not a construction design or drinking-water recommendation.', icon='02'),
    dict(id='water-log', title='Understanding where garden water goes', action='Water monitoring', setting='Youth group', problem='A group does not know how much water its garden uses.', approach='Keep a dated record of watering volumes, rainfall observations, and plant condition.', conditions='Use a consistent measurement method and record changes in garden size or plants.', lessons='A baseline helps compare later observations. Missing entries must not be counted as zero.', icon='03'),
]


def low_data_enabled():
    """Explicit browser preference takes priority over the Save-Data hint."""
    preference = request.cookies.get('adapttrail-data-mode')
    if preference in {'low', 'standard'}:
        return preference == 'low'
    return request.headers.get('Save-Data', '').lower() == 'on'


@app.route('/accessibility', methods=['GET', 'POST'])
def accessibility():
    if request.method == 'POST':
        check_csrf()
        mode = request.form.get('data_mode')
        if mode not in {'low', 'standard'}:
            abort(400, description='Choose standard or low-data mode.')
        response = redirect(url_for('accessibility', saved='1'), code=303)
        response.set_cookie('adapttrail-data-mode', mode, max_age=31536000,
                            secure=production, httponly=True, samesite='Lax')
        return response
    return render_template('accessibility.html')


@app.get('/')
def home():
    return render_template('home.html')

@app.get('/discover')
def discover():
    action = request.args.get('action', '')
    projects = [p for p in PROJECTS if not action or p['action'] == action]
    return render_template('discover.html', projects=projects, action=action,
                           actions=sorted({p['action'] for p in PROJECTS + DOCUMENTED_PROJECTS} | {'Community project'}), community=published_stories(action),
                           documented=[p for p in DOCUMENTED_PROJECTS if not action or p['action'] == action])

@app.get('/projects/<project_id>')
def project_detail(project_id):
    project = next((p for p in PROJECTS + DOCUMENTED_PROJECTS if p['id'] == project_id), None)
    if project is None:
        abort(404)
    return render_template('documented_project.html' if project.get('kind') == 'documented' else 'project.html', project=project)

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404


@app.get('/drafts')
def drafts():
    connection = database()
    try:
        records = connection.execute("""SELECT d.*,
            (SELECT COUNT(*) FROM assessments a WHERE a.project_id=d.id AND a.user_id=?) AS assessment_count,
            (SELECT COUNT(*) FROM progress_entries p WHERE p.project_id=d.id) AS progress_count
            FROM drafts d WHERE d.user_id=? ORDER BY d.id DESC""", (g.user['id'], g.user['id'])).fetchall()
        recent_assessments = connection.execute("""SELECT a.*, d.title AS project_title
            FROM assessments a LEFT JOIN drafts d ON d.id=a.project_id AND d.user_id=a.user_id
            WHERE a.user_id=? ORDER BY a.id DESC LIMIT 5""", (g.user['id'],)).fetchall()
        assessment_count = connection.execute('SELECT COUNT(*) AS total FROM assessments WHERE user_id=?', (g.user['id'],)).fetchone()['total']
        recent_progress = connection.execute("""SELECT p.*, d.title AS project_title
            FROM progress_entries p JOIN drafts d ON d.id=p.project_id
            WHERE d.user_id=? ORDER BY p.created_at DESC, p.id DESC LIMIT 5""", (g.user['id'],)).fetchall()
    finally:
        connection.close()
    return render_template('drafts.html', drafts=records,
                           recent_assessments=[dict(record) | {'guidance': json.loads(record['result'])['status']} for record in recent_assessments],
                           recent_progress=recent_progress, assessment_count=assessment_count,
                           progress_count=sum(record['progress_count'] for record in records),
                           ongoing_count=sum(record['status'] == 'ongoing' for record in records))


@app.route('/drafts/new', methods=['GET', 'POST'])
def new_draft():
    values = dict.fromkeys(['title', 'country', 'problem', 'approach', 'conditions', 'source_id'], '')
    errors = []
    if request.method == 'POST':
        check_csrf()
        values, errors = validate_draft(request.form)
        if not errors:
            connection = database()
            try:
                with connection:
                    cursor = connection.execute(
                        'INSERT INTO drafts (title,country,problem,approach,conditions,source_id,user_id) VALUES (?,?,?,?,?,?,?) RETURNING id',
                        tuple(values[key] for key in ['title', 'country', 'problem', 'approach', 'conditions', 'source_id']) + (g.user['id'],))
                    draft_id = cursor.fetchone()['id']
            finally:
                connection.close()
            return redirect(url_for('draft_detail', draft_id=draft_id))
    return render_template('draft_form.html', values=values, errors=errors, projects=PROJECTS), (400 if errors else 200)


@app.get('/drafts/<int:draft_id>')
def draft_detail(draft_id):
    draft = get_draft(draft_id)
    source = next((p for p in PROJECTS if p['id'] == draft['source_id']), None)
    connection = database()
    try:
        latest_assessment = connection.execute('SELECT * FROM assessments WHERE project_id=? AND user_id=? ORDER BY id DESC LIMIT 1', (draft_id, g.user['id'])).fetchone()
        latest_progress = connection.execute('SELECT * FROM progress_entries WHERE project_id=? ORDER BY created_at DESC,id DESC LIMIT 1', (draft_id,)).fetchone()
        publication = connection.execute('SELECT * FROM publications WHERE project_id=?', (draft_id,)).fetchone()
        task_counts = connection.execute('SELECT COUNT(*) AS total, COALESCE(SUM(completed),0) AS completed FROM project_tasks WHERE project_id=? AND archived=0', (draft_id,)).fetchone()
    finally:
        connection.close()
    return render_template('draft_detail.html', draft=draft, source=source, adaptation=get_adaptation(draft_id),
                           latest_assessment=latest_assessment, latest_progress=latest_progress, publication=publication, task_counts=task_counts,
                           guidance=json.loads(latest_assessment['result'])['status'] if latest_assessment else None,
                           weather_status=notice_state(json.loads(draft['weather_watch']), context_values=project_context_values(draft)[0]))


DRAFT_FIELDS = ['title', 'country', 'problem', 'approach', 'conditions', 'source_id']


CONTEXT_TEXT = {'region': 'General region', 'crop': 'Crop or plants', 'resources': 'Available resources'}


def project_context_values(draft):
    saved = json.loads(draft['farm_context'])
    values = {key: saved.get(key, 'unknown') for key in FIELDS}
    values.update({key: saved.get(key, '') for key in CONTEXT_TEXT})
    return values, saved.get('updated_at')


@app.route('/drafts/<int:draft_id>/context', methods=['GET', 'POST'])
def project_context(draft_id):
    draft = get_draft(draft_id)
    values, updated_at = project_context_values(draft)
    errors = []
    if request.method == 'POST':
        check_csrf()
        values = {key: request.form.get(key, 'unknown').strip() for key in FIELDS}
        values.update({key: request.form.get(key, '').strip() for key in CONTEXT_TEXT})
        for key, (label, choices) in FIELDS.items():
            if values[key] not in choices:
                errors.append(f'Choose a valid value for {label.lower()}.')
        for key, label in CONTEXT_TEXT.items():
            if len(values[key]) > 300:
                errors.append(f'{label} must be 300 characters or fewer.')
        if not errors:
            payload = values | {'updated_at': datetime.now(timezone.utc).isoformat(timespec='seconds')}
            connection = database()
            try:
                with connection:
                    connection.execute('UPDATE drafts SET farm_context=? WHERE id=? AND user_id=?',
                                       (json.dumps(payload), draft_id, g.user['id']))
            finally:
                connection.close()
            return redirect(url_for('project_context', draft_id=draft_id, saved='1'))
    return render_template('project_context.html', draft=draft, values=values, fields=FIELDS,
                           text_fields=CONTEXT_TEXT, updated_at=updated_at, errors=errors), (400 if errors else 200)


def save_weather_watch(draft, watch):
    # A slow refresh must not undo a concurrent disable or settings change.
    connection = database()
    try:
        with connection:
            changed = connection.execute('UPDATE drafts SET weather_watch=? WHERE id=? AND user_id=? AND weather_watch=?',
                (json.dumps(watch), draft['id'], g.user['id'], draft['weather_watch']))
            if changed.rowcount != 1:
                abort(409, description='Weather settings changed in another request. Reload this page before trying again.')
    finally:
        connection.close()


@app.route('/drafts/<int:draft_id>/weather', methods=['GET', 'POST'])
@limiter.limit('10 per minute', methods=['POST'])
def project_weather(draft_id):
    draft = get_draft(draft_id)
    watch = json.loads(draft['weather_watch'])
    preferences = watch.get('preferences', dict(rain=True, dry=True, temperature=False, temperature_limit=None))
    values = dict(preferences, query='', location='current' if watch.get('location') else '')
    errors = []
    matches = session.get('notice_locations', {})
    locations = matches.get('locations', []) if matches.get('project_id') == draft_id else []
    if request.method == 'POST':
        check_csrf()
        intent = request.form.get('intent')
        if intent == 'disable':
            save_weather_watch(draft, {})
            if matches.get('project_id') == draft_id:
                session.pop('notice_locations', None)
            return redirect(url_for('project_weather', draft_id=draft_id))
        if intent == 'refresh':
            if not watch.get('enabled'):
                abort(400)
            watch['last_attempt'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
            try:
                snapshot = forecast(watch['location'])
                if not snapshot_current(snapshot):
                    raise WeatherUnavailable('Weather snapshot is outdated.')
                context, context_updated = project_context_values(draft)
                watch.update(snapshot=snapshot, notices=make_notices(snapshot, watch['preferences'], context),
                             context_updated=context_updated, context_values=context, version=NOTICE_VERSION, last_error=None)
            except WeatherUnavailable:
                watch['last_error'] = 'Could not update weather. Any previous snapshot is for reference only; try again later.'
            save_weather_watch(draft, watch)
            return redirect(url_for('project_weather', draft_id=draft_id))
        if intent not in {'search', 'save'}:
            abort(400)
        values = dict(rain=request.form.get('rain') == 'yes', dry=request.form.get('dry') == 'yes',
                      temperature=request.form.get('temperature') == 'yes', temperature_limit=request.form.get('temperature_limit',''),
                      query=request.form.get('query','').strip(), location=request.form.get('location',''))
        if intent == 'search':
            session.pop('notice_locations', None)
            locations = []
            if not 3 <= len(values['query']) <= 120:
                errors.append('Enter a town or city using 3–120 characters.')
            else:
                try:
                    locations = search_locations(values['query'])[:5]
                    session['notice_locations'] = dict(project_id=draft_id, locations=locations)
                    if not locations:
                        errors.append('No matching town found. Try a nearby town.')
                except WeatherUnavailable:
                    errors.append('Town search is unavailable. Try again later; saved settings are unchanged.')
            values['location'] = 'current' if watch.get('location') else ''
        else:
            preferences, errors = parse_preferences(request.form)
            location = watch.get('location') if values['location'] == 'current' else next((place for place in locations if place['id'] == values['location']), None)
            if location is None:
                errors.append('Search for a town and confirm a matching location.')
            if request.form.get('consent') != 'yes':
                errors.append('Confirm that you want to save this town and enable in-app weather checks.')
            if not errors:
                # New location/preferences invalidate the old notice results.
                save_weather_watch(draft, dict(enabled=True, location=location, preferences=preferences,
                                              version=NOTICE_VERSION, updated_at=datetime.now(timezone.utc).isoformat(timespec='seconds')))
                return redirect(url_for('project_weather', draft_id=draft_id, saved='1'))
    context_values = project_context_values(draft)[0]
    current = bool(watch.get('enabled') and not watch.get('last_error') and snapshot_current(watch.get('snapshot'))
                   and watch.get('context_values') == context_values)
    return render_template('project_weather.html', draft=draft, watch=watch, values=values, locations=locations,
                           errors=errors, current=current, weather_status=notice_state(watch, context_values=context_values)), (400 if errors else 200)


@app.get('/drafts/<int:draft_id>/history')
def project_history(draft_id):
    draft = get_draft(draft_id)
    connection = database()
    try:
        progress = connection.execute('SELECT * FROM progress_entries WHERE project_id=? ORDER BY entry_date,id', (draft_id,)).fetchall()
        assessments = connection.execute('SELECT * FROM assessments WHERE project_id=? AND user_id=? ORDER BY id', (draft_id,g.user['id'])).fetchall()
        publication = connection.execute('SELECT * FROM publications WHERE project_id=?', (draft_id,)).fetchone()
    finally:
        connection.close()
    events = [dict(date=str(draft['created_at'])[:10], kind='project', record=draft)]
    events += [dict(date=entry['entry_date'], kind='progress', record=entry) for entry in progress]
    events += [dict(date=str(record['created_at'])[:10], kind='assessment', record=record,
                    result=json.loads(record['result'])) for record in assessments]
    events.sort(key=lambda event: event['date'])
    source = next((p for p in PROJECTS if p['id'] == draft['source_id']), None)
    return render_template('project_history.html', draft=draft, events=events,
                           publication=publication, source=source, adaptation=get_adaptation(draft_id))


def check_csrf():
    token = request.form.get('csrf_token', '')
    if not token or not hmac.compare_digest(token, session.get('csrf_token', '')):
        abort(400)


def validate_draft(form):
    values = {key: form.get(key, '').strip() for key in DRAFT_FIELDS}
    errors = []
    for key in ['title', 'country', 'problem', 'approach']:
        if not values[key]:
            errors.append(f'{key.capitalize()} is required.')
    for key, value in values.items():
        limit = 120 if key in ['title', 'country', 'source_id'] else 3000
        if len(value) > limit:
            errors.append(f'{key.capitalize()} must be {limit} characters or fewer.')
    if values['source_id'] and values['source_id'] not in {p['id'] for p in PROJECTS + DOCUMENTED_PROJECTS}:
        errors.append('Choose an available source project.')
    return values, errors


def get_draft(draft_id):
    connection = database()
    try:
        draft = connection.execute('SELECT * FROM drafts WHERE id = ? AND user_id = ?', (draft_id, g.user['id'])).fetchone()
    finally:
        connection.close()
    if draft is None:
        abort(404)
    return draft


@app.route('/drafts/<int:draft_id>/edit', methods=['GET', 'POST'])
def edit_draft(draft_id):
    draft = get_draft(draft_id)
    values, errors = dict(draft), []
    if request.method == 'POST':
        check_csrf()
        values, errors = validate_draft(dict(request.form) | ({'source_id': draft['source_id']} if get_adaptation(draft_id) else {}))
        if not errors:
            connection = database()
            try:
                with connection:
                    connection.execute(
                        'UPDATE drafts SET title=?,country=?,problem=?,approach=?,conditions=?,source_id=? WHERE id=? AND user_id=?',
                        tuple(values[key] for key in DRAFT_FIELDS) + (draft_id, g.user['id']))
            finally:
                connection.close()
            return redirect(url_for('draft_detail', draft_id=draft_id))
    return render_template('draft_form.html', values=values, errors=errors,
                           projects=PROJECTS, editing=True, draft_id=draft_id), (400 if errors else 200)


@app.route('/drafts/<int:draft_id>/delete', methods=['GET', 'POST'])
def delete_draft(draft_id):
    draft = get_draft(draft_id)
    if request.method == 'POST':
        check_csrf()
        if request.form.get('confirm') != 'delete':
            abort(400)
        connection = database()
        try:
            with connection:
                connection.execute('DELETE FROM drafts WHERE id = ? AND user_id = ?', (draft_id, g.user['id']))
        finally:
            connection.close()
        return redirect(url_for('drafts'))
    return render_template('draft_delete.html', draft=draft)


@app.route('/account/delete', methods=['GET', 'POST'])
@limiter.limit('3 per hour', methods=['POST'])
def delete_account():
    """Permanently delete the signed-in account and all account-owned records."""
    if g.user is None:
        return redirect(url_for('login'))
    if request.method == 'POST':
        check_csrf()
        password = request.form.get('password', '')
        confirmation = request.form.get('confirm_username', '').strip().lower()
        connection = database()
        try:
            user = connection.execute(
                'SELECT password_hash FROM users WHERE id = ?', (g.user['id'],)
            ).fetchone()
            if (user is None or len(password) > 128
                    or not check_password_hash(user['password_hash'], password)):
                return render_template('account_delete.html', error='The password is incorrect.',
                                       username=g.user['username']), 400
            if confirmation != g.user['username']:
                return render_template('account_delete.html',
                    error='Type your username exactly to confirm deletion.',
                    username=g.user['username']), 400
            # Keep removal atomic. Draft deletion cascades to projects, tasks,
            # progress, publications, reports and adaptation records. Standalone
            # assessments must also be removed explicitly by account owner.
            with connection:
                connection.execute('DELETE FROM assessments WHERE user_id = ?', (g.user['id'],))
                connection.execute('DELETE FROM drafts WHERE user_id = ?', (g.user['id'],))
                connection.execute('DELETE FROM users WHERE id = ?', (g.user['id'],))
        finally:
            connection.close()
        session.clear()
        g.user = None
        return render_template('account_delete.html', deleted=True)
    return render_template('account_delete.html', username=g.user['username'])


def valid_email(value):
    return (isinstance(value, str) and len(value) <= 254
            and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value) is not None)


def user_id_for_email(email):
    connection = database()
    try:
        row = connection.execute('SELECT id FROM users WHERE email=?', (email,)).fetchone()
        if row is None:
            raise RuntimeError('New account was not found after registration.')
        return row['id']
    finally:
        connection.close()


def issue_account_token(user_id, purpose, email=None):
    """Create a one-time token, store only its SHA-256 digest, then email it."""
    if purpose not in {'verify_email', 'password_reset'}:
        raise ValueError('Unsupported account token purpose.')
    raw_token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(raw_token.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    expires = (now + (timedelta(hours=24) if purpose == 'verify_email' else timedelta(minutes=30))).isoformat()
    connection = database()
    try:
        with connection:
            connection.execute("UPDATE account_tokens SET used_at=? WHERE user_id=? AND purpose=? AND used_at IS NULL",
                               (now.isoformat(), user_id, purpose))
            connection.execute('INSERT INTO account_tokens (user_id,email,token_hash,purpose,expires_at) VALUES (?,?,?,?,?)',
                               (user_id, email, digest, purpose, expires))
    finally:
        connection.close()
    base_url = os.environ.get('APP_BASE_URL', '').rstrip('/')
    if not base_url.startswith('https://') and not (not production and base_url.startswith('http://127.0.0.1')):
        raise RuntimeError('Set APP_BASE_URL to the canonical HTTPS application URL.')
    endpoint = 'verify_email' if purpose == 'verify_email' else 'reset_password'
    link = base_url + url_for(endpoint, token=raw_token)
    if purpose == 'verify_email':
        subject = 'Verify your AdaptTrail email address'
        body = f'Use this link to verify your AdaptTrail email address. It expires in 24 hours.\n\n{link}\n\nIf you did not create this account, you can ignore this email.'
    else:
        subject = 'Reset your AdaptTrail password'
        body = f'Use this link to reset your AdaptTrail password. It expires in 30 minutes and can be used once.\n\n{link}\n\nIf you did not request this, you can ignore this email.'
    send_account_email(email if purpose == 'verify_email' else account_email_for_user(user_id), subject, body)


def account_email_for_user(user_id):
    connection = database()
    try:
        row = connection.execute('SELECT email FROM users WHERE id=? AND email_verified=?', (user_id, True)).fetchone()
        return row['email'] if row else None
    finally:
        connection.close()


def find_valid_account_token(raw_token, purpose):
    if not raw_token or len(raw_token) > 200:
        return None
    digest = hashlib.sha256(raw_token.encode()).hexdigest()
    connection = database()
    try:
        return connection.execute('''SELECT t.id AS token_id,t.user_id,t.email,t.expires_at,u.email AS current_email
            FROM account_tokens t JOIN users u ON u.id=t.user_id
            WHERE t.token_hash=? AND t.purpose=? AND t.used_at IS NULL''',
            (digest, purpose)).fetchone()
    finally:
        connection.close()


@app.route('/verify-email', methods=['GET', 'POST'])
def verify_email():
    token = request.args.get('token', '') if request.method == 'GET' else request.form.get('token', '')
    record = find_valid_account_token(token, 'verify_email')
    if record is None or record['email'] != record['current_email']:
        return render_template('auth.html', registering=False, error='This verification link is invalid or has already been used.'), 400
    try:
        expires = datetime.fromisoformat(record['expires_at'])
    except (TypeError, ValueError):
        expires = datetime.min.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        return render_template('auth.html', registering=False, error='This verification link has expired. Request another one.'), 400
    if request.method == 'GET':
        return render_template('verify_email.html', token=token)
    check_csrf()
    connection = database()
    try:
        with connection:
            changed = connection.execute('UPDATE account_tokens SET used_at=? WHERE id=? AND used_at IS NULL',
                (datetime.now(timezone.utc).isoformat(), record['token_id']))
            if changed.rowcount != 1:
                return render_template('auth.html', registering=False, error='This verification link has already been used.'), 400
            connection.execute('UPDATE users SET email_verified=? WHERE id=? AND email=?',
                               (True, record['user_id'], record['email']))
    finally:
        connection.close()
    return render_template('auth.html', registering=False, notice='Email verified. You can now sign in.', error=None)


@app.route('/account/email', methods=['GET', 'POST'])
def account_email():
    """Let an authenticated legacy account add and verify its recovery email."""
    error = None
    if request.method == 'POST':
        check_csrf()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        if not valid_email(email):
            error = 'Enter a valid email address.'
        else:
            connection = database()
            try:
                user = connection.execute('SELECT password_hash FROM users WHERE id=?', (g.user['id'],)).fetchone()
                if user is None or len(password) > 128 or not check_password_hash(user['password_hash'], password):
                    error = 'Enter your current password to change your recovery email.'
                else:
                    with connection:
                        connection.execute('UPDATE users SET email=?,email_verified=? WHERE id=?',
                                           (email, False, g.user['id']))
            except IntegrityErrors:
                error = 'That email address is already associated with another account.'
            finally:
                connection.close()
            if error is None:
                try:
                    issue_account_token(g.user['id'], 'verify_email', email)
                    return render_template('account_email.html', email=email,
                                           notice='Verification email sent. Verify the new address before signing out.'), 200
                except Exception:
                    app.logger.exception('Could not send changed-email verification')
                    error = 'The email was saved, but the verification message could not be sent. Ask the site operator to check SMTP settings.'
    connection = database()
    try:
        row = connection.execute('SELECT email,email_verified FROM users WHERE id=?', (g.user['id'],)).fetchone()
    finally:
        connection.close()
    return render_template('account_email.html', email=row['email'] or '', verified=bool(row['email_verified']),
                           error=error)


@app.route('/resend-verification', methods=['GET', 'POST'])
@limiter.limit('3 per hour', methods=['POST'])
def resend_verification():
    if request.method == 'POST':
        check_csrf()
        email = request.form.get('email', '').strip().lower()
        connection = database()
        try:
            user = connection.execute('SELECT id,email_verified FROM users WHERE email=?', (email,)).fetchone()
        finally:
            connection.close()
        if user and not user['email_verified']:
            try:
                issue_account_token(user['id'], 'verify_email', email)
            except Exception:
                app.logger.exception('Could not resend account verification email')
        return render_template('auth.html', registering=False,
                               notice='If that address belongs to an unverified account, a verification email has been sent.',
                               error=None)
    return render_template('account_email_link.html', purpose='verify')


@app.route('/forgot-password', methods=['GET', 'POST'])
@limiter.limit('5 per hour', methods=['POST'])
def forgot_password():
    if request.method == 'POST':
        check_csrf()
        email = request.form.get('email', '').strip().lower()
        connection = database()
        try:
            user = connection.execute('SELECT id FROM users WHERE email=? AND email_verified=?', (email, True)).fetchone()
        finally:
            connection.close()
        if user:
            try:
                issue_account_token(user['id'], 'password_reset')
            except Exception:
                app.logger.exception('Could not send password reset email')
        return render_template('auth.html', registering=False,
                               notice='If that address belongs to a verified account, a password reset email has been sent.',
                               error=None)
    return render_template('account_email_link.html', purpose='reset')


@app.route('/reset-password', methods=['GET', 'POST'])
@limiter.limit('5 per hour', methods=['POST'])
def reset_password():
    token = request.args.get('token', '') if request.method == 'GET' else request.form.get('token', '')
    record = find_valid_account_token(token, 'password_reset')
    if record is None or record['current_email'] is None:
        return render_template('auth.html', registering=False, error='This password reset link is invalid or has already been used.'), 400
    try:
        expires = datetime.fromisoformat(record['expires_at'])
    except (TypeError, ValueError):
        expires = datetime.min.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        return render_template('auth.html', registering=False, error='This password reset link has expired. Request another one.'), 400
    if request.method == 'POST':
        check_csrf()
        password = request.form.get('password', '')
        confirmation = request.form.get('confirmation', '')
        if not 8 <= len(password) <= 128 or password != confirmation:
            return render_template('password_reset.html', token=token, error='Use a matching password of 8–128 characters.'), 400
        connection = database()
        try:
            with connection:
                changed = connection.execute('UPDATE account_tokens SET used_at=? WHERE id=? AND used_at IS NULL',
                    (datetime.now(timezone.utc).isoformat(), record['token_id']))
                if changed.rowcount != 1:
                    return render_template('auth.html', registering=False, error='This password reset link has already been used.'), 400
                connection.execute('UPDATE users SET password_hash=? WHERE id=?',
                    (generate_password_hash(password), record['user_id']))
                connection.execute("UPDATE account_tokens SET used_at=? WHERE user_id=? AND purpose='password_reset' AND used_at IS NULL",
                    (datetime.now(timezone.utc).isoformat(), record['user_id']))
        finally:
            connection.close()
        return render_template('auth.html', registering=False, notice='Your password has been reset. Sign in with your new password.', error=None)
    return render_template('password_reset.html', token=token, error=None)


@app.before_request
def load_user():
    g.user = None
    if session.get('user_id'):
        connection = database()
        try:
            g.user = connection.execute('SELECT id,username FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        finally:
            connection.close()
        if g.user is None:
            session.clear()
    if request.path.startswith(('/drafts', '/assess', '/account')) and g.user is None:
        if request.method == 'GET' and safe_return_path(request.path):
            session['return_after_login'] = request.path
        return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
@limiter.limit('10 per minute')
def register():
    error, username = None, ''
    if request.method == 'POST':
        check_csrf()
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')
        email = request.form.get('email', '').strip().lower()
        if not re.fullmatch(r'[a-z0-9_]{3,30}', username):
            error = 'Use 3–30 letters, numbers, or underscores for your username.'
        elif not valid_email(email):
            error = 'Enter a valid email address.'
        elif not 8 <= len(password) <= 128:
            error = 'Use a password between 8 and 128 characters.'
        elif password != request.form.get('confirmation', ''):
            error = 'The passwords do not match.'
        else:
            password_hash = generate_password_hash(password)
            connection = database()
            try:
                with connection:
                    connection.execute('INSERT INTO users (username,password_hash,email,email_verified) VALUES (?,?,?,?)',
                                       (username, password_hash, email, False))
            except IntegrityErrors:
                error = 'That username or email address is already in use.'
            finally:
                connection.close()
            if error is None:
                try:
                    issue_account_token(user_id_for_email(email), 'verify_email', email)
                    return render_template('auth.html', registering=True, error=None, username=username,
                                           notice='Your account was created. Check your email for a verification link before signing in.',
                                           verification_sent=True), 201
                except Exception:
                    app.logger.exception('Could not send account verification email')
                    return render_template('auth.html', registering=True, error='Your account was created, but the verification email could not be sent. Use Resend verification from the sign-in page or contact the site operator.',
                                           username=username), 503
    return render_template('auth.html', registering=True, error=error, username=username), (400 if error else 200)


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit('10 per minute')
def login():
    error, username = None, ''
    if request.method == 'POST':
        check_csrf()
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')
        connection = database()
        try:
            user = connection.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        finally:
            connection.close()
        if len(password) > 128 or user is None or not check_password_hash(user['password_hash'], password):
            error = 'Incorrect username or password.'
        elif user['email'] and not user['email_verified']:
            error = 'Verify your email address before signing in. You can request a new verification link below.'
        else:
            destination = session.get('return_after_login', '')
            session.clear()
            session['user_id'] = user['id']
            return redirect(destination if safe_return_path(destination) else url_for('drafts'))
    return render_template('auth.html', registering=False, error=error, username=username), (400 if error else 200)


@app.post('/logout')
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for('home'))


@app.cli.command('assign-legacy-drafts')
@click.argument('username')
def assign_legacy_drafts(username):
    """Local owner operation: explicitly assign all unowned pre-account drafts."""
    connection = database()
    try:
        user = connection.execute('SELECT id FROM users WHERE username = ?', (username.lower(),)).fetchone()
        if user is None:
            raise click.ClickException('Create this account first.')
        with connection:
            count = connection.execute('UPDATE drafts SET user_id = ? WHERE user_id IS NULL', (user['id'],)).rowcount
    finally:
        connection.close()
    click.echo(f'Assigned {count} legacy drafts to {username}.')


@app.get('/health')
def health():
    """Readiness probe: confirm the configured application database is reachable."""
    connection = None
    try:
        connection = database()
        connection.execute('SELECT 1 FROM users LIMIT 1').fetchone()
    except Exception:
        # Keep infrastructure details out of the public response; retain them in server logs.
        app.logger.exception('AdaptTrail health check failed')
        return {'status': 'unavailable'}, 503
    finally:
        if connection is not None:
            connection.close()
    return {'status': 'ok'}, 200


@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    if response.mimetype == 'text/html':
        # HTML contains session-specific controls and the browser's display choice.
        response.headers['Cache-Control'] = 'no-store'
        response.vary.add('Cookie')
        response.vary.add('Save-Data')
    if production:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000'
    if request.path.startswith(('/drafts', '/assess')) or request.path in ['/login', '/register']:
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.post('/drafts/<int:draft_id>/status')
def project_status(draft_id):
    get_draft(draft_id)
    check_csrf()
    status = request.form.get('status')
    if status not in {'planned', 'ongoing', 'completed'}:
        abort(400)
    connection = database()
    try:
        with connection:
            connection.execute('UPDATE drafts SET status=? WHERE id=? AND user_id=?', (status, draft_id, g.user['id']))
    finally:
        connection.close()
    return redirect(url_for('draft_detail', draft_id=draft_id))


@app.route('/drafts/<int:draft_id>/tasks', methods=['GET', 'POST'])
def project_tasks(draft_id):
    draft = get_draft(draft_id)
    title, error = '', None
    connection = database()
    try:
        if request.method == 'POST':
            check_csrf()
            title = request.form.get('title', '').strip()
            if not 1 <= len(title) <= 240:
                error = 'Write a task of 1–240 characters.'
            else:
                with connection:
                    connection.execute('INSERT INTO project_tasks (project_id,title) VALUES (?,?)', (draft_id, title))
                return redirect(url_for('project_tasks', draft_id=draft_id))
        tasks = connection.execute('''SELECT t.*, (SELECT COUNT(*) FROM progress_entries p WHERE p.source_task_id=t.id AND p.project_id=t.project_id) AS observation_count, (SELECT MAX(p.id) FROM progress_entries p WHERE p.source_task_id=t.id AND p.project_id=t.project_id) AS latest_observation_id FROM project_tasks t WHERE t.project_id=? ORDER BY t.id''', (draft_id,)).fetchall()
    finally:
        connection.close()
    active = [task for task in tasks if not task['archived']]
    return render_template('project_tasks.html', draft=draft, tasks=active,
                           archived=[task for task in tasks if task['archived']],
                           completed=sum(task['completed'] for task in active), title=title, error=error), (400 if error else 200)


@app.route('/drafts/<int:draft_id>/assessments/<int:assessment_id>/tasks/<int:check_index>', methods=['GET', 'POST'])
def task_from_assessment(draft_id, assessment_id, check_index):
    draft = get_draft(draft_id)
    connection = database()
    try:
        record = connection.execute('SELECT * FROM assessments WHERE id=? AND project_id=? AND user_id=?',
                                    (assessment_id, draft_id, g.user['id'])).fetchone()
        if record is None:
            abort(404)
        checks = json.loads(record['result']).get('checks', [])
        if check_index >= len(checks) or not isinstance(checks[check_index], str):
            abort(404)
        suggestion = checks[check_index]
        existing = connection.execute('SELECT * FROM project_tasks WHERE project_id=? AND source_assessment_id=? AND source_check_index=?',
                                      (draft_id, assessment_id, check_index)).fetchone()
        title, error = suggestion, None
        if request.method == 'POST':
            check_csrf()
            if existing is not None:
                return redirect(url_for('project_tasks', draft_id=draft_id, archived=existing['archived'], _anchor='task-' + str(existing['id'])))
            title = request.form.get('title', '').strip()
            if not 1 <= len(title) <= 240:
                error = 'Write a task of 1–240 characters. The original assessment check is shown below for reference.'
            else:
                with connection:
                    connection.execute("""INSERT INTO project_tasks (project_id,title,source_assessment_id,source_check_index)
                        VALUES (?,?,?,?) ON CONFLICT(project_id,source_assessment_id,source_check_index) DO NOTHING""",
                        (draft_id,title,assessment_id,check_index))
                saved = connection.execute('SELECT id,archived FROM project_tasks WHERE project_id=? AND source_assessment_id=? AND source_check_index=?',
                                           (draft_id,assessment_id,check_index)).fetchone()
                return redirect(url_for('project_tasks', draft_id=draft_id, archived=saved['archived'], _anchor='task-' + str(saved['id'])))
    finally:
        connection.close()
    return render_template('task_from_assessment.html', draft=draft, record=record, suggestion=suggestion,
                           check_index=check_index, title=title, error=error, existing=existing), (400 if error else 200)


@app.post('/drafts/<int:draft_id>/tasks/<int:task_id>')
def update_project_task(draft_id, task_id):
    get_draft(draft_id)
    check_csrf()
    intent = request.form.get('intent', '')
    if intent not in {'complete', 'reopen', 'archive', 'restore', 'edit'}:
        abort(400)
    connection = database()
    try:
        task = connection.execute('SELECT * FROM project_tasks WHERE id=? AND project_id=?', (task_id, draft_id)).fetchone()
        if task is None:
            abort(404)
        with connection:
            if intent == 'edit':
                title = request.form.get('title', '').strip()
                if not 1 <= len(title) <= 240:
                    return render_template('task_edit_error.html', draft_id=draft_id, task=task, title=title), 400
                connection.execute('UPDATE project_tasks SET title=? WHERE id=? AND project_id=?', (title, task_id, draft_id))
            elif intent in {'complete', 'reopen'}:
                connection.execute('UPDATE project_tasks SET completed=? WHERE id=? AND project_id=?', (int(intent == 'complete'), task_id, draft_id))
            else:
                connection.execute('UPDATE project_tasks SET archived=? WHERE id=? AND project_id=?', (int(intent == 'archive'), task_id, draft_id))
    finally:
        connection.close()
    return redirect(url_for('project_tasks', draft_id=draft_id))


@app.route('/drafts/<int:draft_id>/progress', methods=['GET', 'POST'])
def project_progress(draft_id):
    draft = get_draft(draft_id)
    source_task = None
    source_id = request.form.get('source_task_id', '') if request.method == 'POST' else request.args.get('task_id', '')
    if source_id:
        if not re.fullmatch(r'[0-9]{1,18}', source_id):
            abort(400)
        connection = database()
        try:
            source_task = connection.execute('SELECT * FROM project_tasks WHERE id=? AND project_id=? AND completed=1', (int(source_id),draft_id)).fetchone()
        finally:
            connection.close()
        if source_task is None:
            abort(404)
    values = dict(entry_date=date.today().isoformat(), observation='', measurement='', unit='', metric='', period='', entry_type='observation')
    errors = []
    if request.method == 'POST':
        check_csrf()
        values = {key: request.form.get(key, '').strip() for key in values}
        try:
            recorded = date.fromisoformat(values['entry_date'])
            if recorded > date.today():
                errors.append('Observation date cannot be in the future.')
        except ValueError:
            errors.append('Enter a valid observation date.')
        if not values['observation'] or len(values['observation']) > 3000:
            errors.append('Write an observation of 1–3000 characters.')
        if values['entry_type'] not in {'observation', 'baseline', 'follow-up'}:
            errors.append('Choose a valid entry type.')
        for key in ['unit', 'metric', 'period']:
            if len(values[key]) > 120:
                errors.append(f'{key.capitalize()} must be 120 characters or fewer.')
        if values['measurement']:
            try:
                amount = Decimal(values['measurement'])
                if not amount.is_finite() or amount < 0 or amount > Decimal('1000000000000'):
                    raise InvalidOperation
                values['measurement'] = str(amount)
            except (InvalidOperation, ValueError):
                errors.append('Measurement must be a finite non-negative number up to one trillion.')
            if not all(values[key] for key in ['unit', 'metric', 'period']):
                errors.append('For a measurement, provide its metric, unit, and measurement period.')
        elif any(values[key] for key in ['unit', 'metric', 'period']) or values['entry_type'] != 'observation':
            errors.append('Provide a measurement, or use an observation without measurement fields.')
        if not errors:
            connection = database()
            try:
                with connection:
                    connection.execute('INSERT INTO progress_entries (project_id,entry_date,observation,measurement,unit,metric,period,entry_type,source_task_id,source_task_title) VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (draft_id, values['entry_date'], values['observation'], values['measurement'] or None, values['unit'], values['metric'], values['period'], values['entry_type'], source_task['id'] if source_task else None, source_task['title'] if source_task else ''))
            finally:
                connection.close()
            return redirect(url_for('project_progress', draft_id=draft_id))
    connection = database()
    try:
        entries = connection.execute('SELECT * FROM progress_entries WHERE project_id=? ORDER BY entry_date,id', (draft_id,)).fetchall()
    finally:
        connection.close()
    return render_template('progress.html', draft=draft, values=values, errors=errors, entries=entries, source_task=source_task), (400 if errors else 200)


@app.route('/assess/<approach>', methods=['GET', 'POST'])
@app.route('/drafts/<int:draft_id>/assess', methods=['GET', 'POST'])
@limiter.limit('10 per minute', methods=['POST'])
def assess_approach(approach=None, draft_id=None):
    draft = get_draft(draft_id) if draft_id is not None else None
    if draft is not None:
        approach = request.form.get('approach', draft['source_id'] if draft['source_id'] in {p['id'] for p in PROJECTS} else '')
    if approach not in {p['id'] for p in PROJECTS} and not (draft is not None and request.method == 'GET' and approach == ''):
        abort(400 if request.method == 'POST' else 404)
    values = {key: 'unknown' for key in FIELDS}
    values.update(country=draft['country'] if draft else '', region='', crop='', resources='', weather_query='', weather_location='')
    if draft is not None and request.method == 'GET':
        values.update(project_context_values(draft)[0])
    errors = []
    if request.method == 'POST':
        check_csrf()
        values = {key: request.form.get(key, '').strip() for key in values}
        for key, (label, choices) in FIELDS.items():
            if values[key] not in choices:
                errors.append(f'Choose a valid value for {label.lower()}.')
        for key in ['country','region','crop','resources']:
            if len(values[key]) > 300:
                errors.append(f'{key.capitalize()} must be 300 characters or fewer.')
        if len(values['weather_query']) > 120:
            errors.append('Town search must be 120 characters or fewer.')
        if request.form.get('intent') == 'search_weather':
            session.pop('weather_locations', None)
            if len(values['weather_query']) < 3:
                errors.append('Enter at least three characters to search for a town.')
            if not errors:
                try:
                    session['weather_locations'] = search_locations(values['weather_query'])
                    if not session['weather_locations']:
                        errors.append('No matching towns. Try a nearby town, or save without weather.')
                except WeatherUnavailable as error:
                    errors.append(str(error))
            return render_template('assess.html', draft=draft, approach=approach, projects=PROJECTS,
                                   fields=FIELDS, values=values, errors=errors,
                                   locations=session.get('weather_locations', [])), (400 if errors else 200)
        location = next((item for item in session.get('weather_locations', [])
                         if item['id'] == values['weather_location']), None)
        if values['weather_location'] and location is None:
            errors.append('Search again and select a matching town, or choose no weather.')
        if not errors:
            result = assess(approach, values)
            if location:
                try:
                    result['weather'] = forecast(location)
                    result['weather_notes'] = planning_notes(approach, values, result['weather'])
                    result['limitation'] = result['limitation'].replace('No weather data was fetched.', 'Optional weather context is included separately below.')
                except WeatherUnavailable as error:
                    result['weather_error'] = str(error)

            add_guidance(approach, values, result)
            connection = database()
            try:
                with connection:
                    cursor = connection.execute('INSERT INTO assessments (user_id,project_id,approach,inputs,result,rule_version) VALUES (?,?,?,?,?,?) RETURNING id',
                        (g.user['id'], draft_id, approach, json.dumps(values), json.dumps(result), VERSION))
                    assessment_id = cursor.fetchone()['id']
            finally:
                connection.close()
            return redirect(url_for('assessment_result', assessment_id=assessment_id))
    return render_template('assess.html', draft=draft, approach=approach, projects=PROJECTS, fields=FIELDS, values=values, errors=errors, locations=session.get('weather_locations', [])), (400 if errors else 200)


@app.get('/assessments')
def assessment_history():
    connection = database()
    try:
        records = connection.execute('SELECT * FROM assessments WHERE user_id=? ORDER BY id DESC', (g.user['id'],)).fetchall()
    finally:
        connection.close()
    return render_template('assessments.html', records=records)


@app.get('/assessments/<int:assessment_id>')
def assessment_result(assessment_id):
    connection = database()
    try:
        record = connection.execute('SELECT * FROM assessments WHERE id=? AND user_id=?', (assessment_id,g.user['id'])).fetchone()
        linked_tasks = {}
        if record is not None and record['project_id']:
            linked_tasks = {task['source_check_index']: task for task in connection.execute('SELECT * FROM project_tasks WHERE source_assessment_id=? AND project_id=?', (assessment_id,record['project_id'])).fetchall()}
    finally:
        connection.close()
    if record is None:
        abort(404)
    return render_template('assessment_result.html', record=record, result=json.loads(record['result']), inputs=json.loads(record['inputs']), fields=FIELDS, linked_tasks=linked_tasks)


PUBLIC_FIELDS = ['title','country','problem','action','outcome','lessons']


def published_stories(action):
    if action and action != 'Community project':
        return []
    connection = database()
    try:
        return connection.execute('SELECT * FROM publications WHERE published=1 AND hidden=0 ORDER BY id DESC').fetchall()
    finally:
        connection.close()


@app.route('/drafts/<int:draft_id>/publish', methods=['GET','POST'])
def publish_project(draft_id):
    draft = get_draft(draft_id)
    connection = database()
    try:
        previous = connection.execute('SELECT * FROM publications WHERE project_id=?', (draft_id,)).fetchone()
    finally:
        connection.close()
    if previous and previous['hidden']:
        return render_template('publication_blocked.html'), 403
    values = dict(previous) if previous else dict(title=draft['title'],country=draft['country'],problem=draft['problem'],action=draft['approach'],outcome='',lessons='')
    errors, preview = [], False
    if request.method == 'POST':
        check_csrf()
        values = {key: request.form.get(key,'').strip() for key in PUBLIC_FIELDS}
        for key in PUBLIC_FIELDS:
            maximum = 120 if key in ['title','country'] else 3000
            if len(values[key]) > maximum or (key in ['title','problem','action','lessons'] and not values[key]):
                errors.append(f'Check {key}: required fields must be filled and text must stay within {maximum} characters.')
        intent = request.form.get('intent')
        if intent not in ['preview','publish']:
            errors.append('Choose preview or publish.')
        if intent == 'publish' and request.form.get('consent') != 'yes':
            errors.append('Confirm permission to share this story publicly.')
        if not errors and intent == 'publish':
            connection = database()
            try:
                with connection:
                    cursor = connection.execute("""INSERT INTO publications (project_id,title,country,problem,action,outcome,lessons)
                        VALUES (?,?,?,?,?,?,?) ON CONFLICT(project_id) DO UPDATE SET
                        title=excluded.title,country=excluded.country,problem=excluded.problem,
                        action=excluded.action,outcome=excluded.outcome,lessons=excluded.lessons,
                        published=1,updated_at=CURRENT_TIMESTAMP RETURNING id""",
                        (draft_id,) + tuple(values[key] for key in PUBLIC_FIELDS))
                    publication_id = cursor.fetchone()['id']
            finally:
                connection.close()
            return redirect(url_for('community_story', publication_id=publication_id))
        preview = not errors
    return render_template('publish.html', draft=draft, values=values, errors=errors, preview=preview, fields=PUBLIC_FIELDS), (400 if errors else 200)


@app.post('/drafts/<int:draft_id>/unpublish')
def unpublish_project(draft_id):
    get_draft(draft_id)
    check_csrf()
    connection = database()
    try:
        with connection:
            connection.execute('UPDATE publications SET published=0 WHERE project_id=?', (draft_id,))
    finally:
        connection.close()
    return redirect(url_for('draft_detail', draft_id=draft_id))


@app.route('/community/<int:publication_id>', methods=['GET','POST'])
@limiter.limit('10 per minute', methods=['POST'])
def community_story(publication_id):
    connection = database()
    try:
        story = connection.execute('SELECT * FROM publications WHERE id=? AND published=1 AND hidden=0', (publication_id,)).fetchone()
    finally:
        connection.close()
    if story is None:
        abort(404)
    reported, error = False, None
    if request.method == 'POST':
        check_csrf()
        reason = request.form.get('reason','').strip()
        if not 10 <= len(reason) <= 1000:
            error = 'Explain the issue in 10–1000 characters.'
        else:
            connection = database()
            try:
                with connection:
                    connection.execute('INSERT INTO story_reports (publication_id,reason) VALUES (?,?)', (publication_id,reason))
            finally:
                connection.close()
            reported = True
    return render_template('community_story.html', story=story, reported=reported, error=error, adaptation=get_adaptation(story['project_id'])), (400 if error else 200)


@app.cli.command('moderate-story')
@click.argument('publication_id', type=int)
@click.option('--restore', is_flag=True, help='Restore a previously hidden story after review.')
def moderate_story(publication_id, restore):
    connection = database()
    try:
        with connection:
            cursor = connection.execute('UPDATE publications SET hidden=? WHERE id=?', (0 if restore else 1,publication_id))
            if cursor.rowcount == 0:
                raise click.ClickException('Story not found.')
            connection.execute('UPDATE story_reports SET resolved=1 WHERE publication_id=?', (publication_id,))
    finally:
        connection.close()
    click.echo('Story restored.' if restore else 'Story hidden pending moderation.')


@app.cli.command('review-reports')
def review_reports():
    connection = database()
    try:
        reports = connection.execute('SELECT id,publication_id,reason,created_at FROM story_reports WHERE resolved=0 ORDER BY id').fetchall()
    finally:
        connection.close()
    for report in reports:
        click.echo(f"Report {report['id']} | Story {report['publication_id']} | {report['created_at']} | {report['reason']}")



def get_adaptation(draft_id):
    """Call after ownership check, or for a currently public story's ancestry."""
    connection = database()
    try:
        record = connection.execute("""SELECT a.*,d.source_id AS documented_source_id,p.id AS available_source_id
            FROM adaptations a JOIN drafts d ON d.id=a.project_id LEFT JOIN publications p
            ON p.id=a.publication_id AND p.published=1 AND p.hidden=0
            WHERE a.project_id=?""", (draft_id,)).fetchone()
        if record is None:
            return None
        values = dict(record)
        values['documented_source'] = next((p for p in DOCUMENTED_PROJECTS if p['id'] == record['documented_source_id']), None)
        return values
    finally:
        connection.close()


def adaptation_notes(form):
    values = {key: form.get(key, '').strip() for key in ['changes','reason']}
    errors = []
    for key, value in values.items():
        if not value or len(value) > 3000:
            errors.append(f'{key.capitalize()} must contain 1–3000 characters.')
    return values, errors


@app.route('/drafts/from-community/<int:publication_id>', methods=['GET','POST'])
def adapt_community(publication_id):
    connection = database()
    try:
        story = connection.execute('SELECT * FROM publications WHERE id=? AND published=1 AND hidden=0', (publication_id,)).fetchone()
    finally:
        connection.close()
    if story is None:
        abort(404)
    values = dict(title=('Adaptation: ' + story['title'])[:120], country='',
                  problem=story['problem'], approach=story['action'], conditions='',
                  source_id='', changes='', reason='')
    errors = []
    if request.method == 'POST':
        check_csrf()
        values, errors = validate_draft(request.form)
        notes, note_errors = adaptation_notes(request.form)
        values.update(notes)
        errors += note_errors
        # Community ancestry is set by this route, never by an editable form ID.
        values['source_id'] = ''
        if not errors:
            connection = database()
            try:
                with connection:
                    cursor = connection.execute('INSERT INTO drafts (title,country,problem,approach,conditions,source_id,user_id) VALUES (?,?,?,?,?,?,?) RETURNING id',
                        tuple(values[key] for key in DRAFT_FIELDS) + (g.user['id'],))
                    draft_id = cursor.fetchone()['id']
                    cursor = connection.execute("""INSERT INTO adaptations (project_id,publication_id,source_title,changes,reason)
                        SELECT ?,id,title,?,? FROM publications WHERE id=? AND published=1 AND hidden=0""",
                        (draft_id, values['changes'], values['reason'], publication_id))
                    if cursor.rowcount != 1:
                        abort(404)
            finally:
                connection.close()
            return redirect(url_for('draft_detail', draft_id=draft_id))
    return render_template('adapt_community.html', story=story, values=values, errors=errors), (400 if errors else 200)


@app.route('/drafts/<int:draft_id>/adaptation', methods=['GET','POST'])
def edit_adaptation(draft_id):
    draft = get_draft(draft_id)
    adaptation = get_adaptation(draft_id)
    if adaptation is None:
        abort(404)
    values = dict(changes=adaptation['changes'], reason=adaptation['reason'])
    errors = []
    if request.method == 'POST':
        check_csrf()
        values, errors = adaptation_notes(request.form)
        if not errors:
            connection = database()
            try:
                with connection:
                    connection.execute('UPDATE adaptations SET changes=?,reason=? WHERE project_id=?',
                                       (values['changes'],values['reason'],draft_id))
            finally:
                connection.close()
            return redirect(url_for('draft_detail', draft_id=draft_id))
    return render_template('adaptation_notes.html', draft=draft, values=values, errors=errors), (400 if errors else 200)



@app.route('/drafts/from-documented/<project_id>', methods=['GET','POST'])
def adapt_documented(project_id):
    project = next((p for p in DOCUMENTED_PROJECTS if p['id'] == project_id), None)
    if project is None:
        abort(404)
    values = dict(title=('Adaptation: ' + project['title'])[:120],country='',problem=project['problem'],
                  approach=project['approach'],conditions='',source_id=project_id,changes='',reason='')
    errors = []
    if request.method == 'POST':
        check_csrf()
        values, errors = validate_draft(dict(request.form) | {'source_id':project_id})
        notes, note_errors = adaptation_notes(request.form)
        values.update(notes)
        errors += note_errors
        if not errors:
            connection = database()
            try:
                with connection:
                    cursor = connection.execute('INSERT INTO drafts (title,country,problem,approach,conditions,source_id,user_id) VALUES (?,?,?,?,?,?,?) RETURNING id',
                        tuple(values[key] for key in DRAFT_FIELDS) + (g.user['id'],))
                    draft_id = cursor.fetchone()['id']
                    connection.execute('INSERT INTO adaptations (project_id,publication_id,source_title,changes,reason) VALUES (?,NULL,?,?,?)',
                                       (draft_id,project['title'],values['changes'],values['reason']))
            finally:
                connection.close()
            return redirect(url_for('draft_detail',draft_id=draft_id))
    return render_template('adapt_community.html',story=project,source_url=url_for('project_detail',project_id=project_id),
                           documented_source=True,values=values,errors=errors), (400 if errors else 200)



def safe_return_path(path):
    return isinstance(path,str) and re.fullmatch(
        r'/drafts/[0-9]+/assessments/[0-9]+/tasks/[0-9]+|/drafts(?:/new|/from-community/[0-9]+|/from-documented/[a-z0-9-]+|/[0-9]+(?:/(?:edit|delete|history|progress|tasks|assess|adaptation|publish|context|weather))?)?|/assess/(?:rainwater|garden-mulch|water-log)', path) is not None


@app.get('/how-to-use')
def how_to_use():
    return render_template('how_to_use.html')
