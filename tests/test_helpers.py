
import os
import re
from unittest.mock import patch


def register_and_login(test_case, client, username, password, email=None):
    """Register, verify, and log in a test account without sending real email."""

    email = email or f'{username}@example.com'

    client.get('/register')

    with client.session_transaction() as session:
        token = session['csrf_token']

    with patch('app.send_account_email') as mailer, patch.dict(
        os.environ,
        {'APP_BASE_URL': 'https://adapttrail.example'}
    ):
        registration = client.post('/register', data=dict(
            csrf_token=token,
            username=username,
            email=email,
            password=password,
            confirmation=password
        ))

        test_case.assertEqual(
            registration.status_code,
            201,
            'Test account registration failed.'
        )

        test_case.assertEqual(
            mailer.call_count,
            1,
            'The verification email was not generated.'
        )

        email_body = mailer.call_args.args[2]
        match = re.search(r'token=([^\s&]+)', email_body)

        test_case.assertIsNotNone(
            match,
            'No verification token was found in the email.'
        )

        verification = client.post('/verify-email', data=dict(
            csrf_token=token,
            token=match.group(1)
        ))

        test_case.assertEqual(
            verification.status_code,
            200,
            'Test account email verification failed.'
        )

    login = client.post('/login', data=dict(
        csrf_token=token,
        username=username,
        password=password
    ))

    test_case.assertEqual(
        login.status_code,
        302,
        'Test account login failed.'
    )

    return token
